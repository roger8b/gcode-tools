from __future__ import annotations

import json
from pathlib import Path
from typing import List, Tuple

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader, select_autoescape

from .gcode_parser import Segment, parse_gcode
from .config import load_config, save_config
from .moonraker_client import (
    upload_gcode,
    start_print,
    send_gcode_script,
    query_printer_objects,
    cancel_print as mr_cancel_print,
    pause_print as mr_pause_print,
    resume_print as mr_resume_print,
    MoonrakerError,
)
from .generator.pipeline import run_generator_pipeline
import asyncio
import json as _json
from typing import Optional, Set
import logging

logger = logging.getLogger("gcode_tools.wsrelay")


BASE_DIR = Path(__file__).resolve().parents[2]
TEMPLATE_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

env = Environment(
    loader=FileSystemLoader(str(TEMPLATE_DIR)),
    autoescape=select_autoescape(["html", "xml"]),
)

app = FastAPI(title="GCode Tools Web")


def find_gcode_files(folder: Path) -> List[Path]:
    patterns = ("*.gcode", "*.gco", "*.nc")
    files: List[Path] = []
    if folder.exists() and folder.is_dir():
        for pat in patterns:
            files.extend(folder.glob(pat))
    return sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)


def _stats_from_segments(segments: List[Segment]):
    import math

    def seg_len(s: Segment) -> float:
        return math.dist((s.x0, s.y0, s.z0), (s.x1, s.y1, s.z1))

    ex_len = sum(seg_len(s) for s in segments if s.extrude)
    tr_len = sum(seg_len(s) for s in segments if not s.extrude)
    zs = [s.z0 for s in segments] + [s.z1 for s in segments]
    layers = len(sorted(set(round(z, 3) for z in zs))) if segments else 0
    speeds = [(s.f / 60.0) for s in segments if s.extrude and s.f and s.f > 0]
    vmin = min(speeds) if speeds else None
    vmax = max(speeds) if speeds else None
    return {
        "extrusion_m": ex_len / 1000.0,
        "travel_m": tr_len / 1000.0,
        "layers": layers,
        "vmin": vmin,
        "vmax": vmax,
    }


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    tpl = env.get_template("main.html")
    return tpl.render()


@app.get("/config_popup", response_class=HTMLResponse)
def config_popup(request: Request):
    tpl = env.get_template("config_popup.html")
    return tpl.render()


# (webgl_poc removed — production viewer is integrated in main UI)


# (generator_popup removed — generation now handled via sidebar UI only)


@app.get("/api/config")
def api_get_config():
    cfg = load_config()
    return {
        "folders": cfg.folders,
        "enabled_folders": cfg.enabled_folders,
        "klipper_url": cfg.klipper_url,
        "klipper_api_key": bool(cfg.klipper_api_key),
        "home_macro": cfg.home_macro,
        "presets": cfg.presets or [],
        "renderer": (cfg.renderer or "webgl"),
        "generator_defaults": cfg.generator_defaults or {},
    }


@app.post("/api/config")
async def api_set_config(request: Request):
    payload = await request.json()
    cfg = load_config()
    if "klipper_url" in payload:
        cfg.klipper_url = payload.get("klipper_url")
    if "klipper_api_key" in payload:
        cfg.klipper_api_key = payload.get("klipper_api_key")
    if "home_macro" in payload:
        v = payload.get("home_macro")
        cfg.home_macro = str(v) if v else None
    if "presets" in payload:
        ps = payload.get("presets") or []
        cleaned = []
        for p in ps:
            if not isinstance(p, dict):
                continue
            label = str(p.get("label") or "").strip()
            if not label:
                continue
            tool = p.get("tool")
            bed = p.get("bed")
            wait = bool(p.get("wait", False))
            # normalize to ints when present
            try:
                tool = int(tool) if tool is not None else None
            except Exception:
                tool = None
            try:
                bed = int(bed) if bed is not None else None
            except Exception:
                bed = None
            if tool is None and bed is None:
                continue
            cleaned.append({"label": label, "tool": tool, "bed": bed, "wait": wait})
        cfg.presets = cleaned
    if "renderer" in payload:
        r = str(payload.get("renderer") or "webgl").lower()
        if r not in ("webgl", "plotly"):
            r = "webgl"
        cfg.renderer = r
    if "generator_defaults" in payload:
        gd = payload.get("generator_defaults") or {}
        if not isinstance(gd, dict):
            gd = {}
        cfg.generator_defaults = {
            "points_md": gd.get("points_md") or (cfg.generator_defaults or {}).get("points_md"),
            "segments_md": gd.get("segments_md") or (cfg.generator_defaults or {}).get("segments_md"),
            "printer_config": gd.get("printer_config") or (cfg.generator_defaults or {}).get("printer_config"),
            "output_name": gd.get("output_name") or (cfg.generator_defaults or {}).get("output_name") or "sample_output.gcode",
            "first_layer_only": bool(gd.get("first_layer_only", (cfg.generator_defaults or {}).get("first_layer_only", False))),
            "advanced_flow": bool(gd.get("advanced_flow", (cfg.generator_defaults or {}).get("advanced_flow", True))),
        }
    save_config(cfg)
    return {"ok": True}


@app.get("/api/folders")
def api_get_folders():
    cfg = load_config()
    return {"folders": [{"path": p, "enabled": (p in cfg.enabled_folders)} for p in cfg.folders]}


@app.post("/api/folders")
async def api_add_folder(request: Request):
    data = await request.json()
    path = data.get("path")
    if not path:
        raise HTTPException(400, "path requerido")
    p = Path(path).expanduser().resolve()
    if not p.exists() or not p.is_dir():
        raise HTTPException(400, "caminho inválido")
    cfg = load_config()
    if str(p) not in cfg.folders:
        cfg.folders.append(str(p))
        cfg.enabled_folders.append(str(p))
        save_config(cfg)
    return {"ok": True}


@app.post("/api/folders/toggle")
async def api_toggle_folder(request: Request):
    data = await request.json()
    path = data.get("path")
    enabled = bool(data.get("enabled"))
    cfg = load_config()
    if path not in cfg.folders:
        raise HTTPException(404, "pasta não cadastrada")
    if enabled and path not in cfg.enabled_folders:
        cfg.enabled_folders.append(path)
    if not enabled and path in cfg.enabled_folders:
        cfg.enabled_folders.remove(path)
    save_config(cfg)
    return {"ok": True}


@app.delete("/api/folders")
async def api_delete_folder(request: Request):
    data = await request.json()
    path = data.get("path")
    cfg = load_config()
    if path in cfg.enabled_folders:
        cfg.enabled_folders.remove(path)
    if path in cfg.folders:
        cfg.folders.remove(path)
    save_config(cfg)
    return {"ok": True}


@app.get("/api/files")
def api_files():
    cfg = load_config()
    files: List[Path] = []
    for folder in cfg.enabled_folders:
        files.extend(find_gcode_files(Path(folder)))
    files = sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)
    out = [
        {
            "path": str(p),
            "label": f"{p.parent.name}/{p.name}",
            "mtime": p.stat().st_mtime,
        }
        for p in files
    ]
    return {"files": out}


_SEG_CACHE: dict = {}


@app.get("/api/segments")
def api_segments(path: str, decimate: int = 1, travel: int = 1, max_layers: int | None = None):
    p = Path(path)
    if not p.exists():
        raise HTTPException(404, "arquivo não encontrado")
    st = p.stat()
    key = (str(p), st.st_mtime, int(decimate), int(travel), int(max_layers) if max_layers is not None else None)
    if key in _SEG_CACHE:
        return _SEG_CACHE[key]

    segments = parse_gcode(p)
    # Build travel and binned extrusion traces
    travel = {"x": [], "y": [], "z": []}
    bins = {}
    import math
    # Optional layer limiting
    if max_layers is not None and max_layers > 0:
        zs_sorted = sorted(set(round(v, 3) for s in segments for v in (s.z0, s.z1)))
        if len(zs_sorted) > max_layers:
            z_threshold = zs_sorted[max_layers - 1]
            segments = [s for s in segments if max(s.z0, s.z1) <= z_threshold]

    speeds = [((s.f or 0) / 60.0) for s in segments if s.extrude and s.f]
    vmin = min(speeds) if speeds else 0.0
    vmax = max(speeds) if speeds else 1.0
    nb = 10
    # bin edges for legend labeling
    edges = []
    for i in range(nb):
        a = vmin + (vmax - vmin) * (i / nb)
        b = vmin + (vmax - vmin) * ((i + 1) / nb)
        edges.append((a, b))
    def idx(v: float) -> int:
        t = 0.0 if vmax == vmin else (v - vmin) / (vmax - vmin)
        k = int(t * nb)
        return nb - 1 if k == nb else max(0, min(nb - 1, k))

    step = max(1, int(decimate))
    i_seg = 0
    for s in segments:
        i_seg += 1
        if step > 1 and (i_seg % step):
            continue
        if s.extrude and s.f and s.f > 0:
            mm_s = s.f / 60.0
            i = idx(mm_s)
            if i not in bins:
                bins[i] = {"x": [], "y": [], "z": []}
            bins[i]["x"].extend([s.x0, s.x1, None])
            bins[i]["y"].extend([s.y0, s.y1, None])
            bins[i]["z"].extend([s.z0, s.z1, None])
        elif s.extrude:
            # will be rendered as a single color trace on frontend if desired
            bins.setdefault(-1, {"x": [], "y": [], "z": []})
            bins[-1]["x"].extend([s.x0, s.x1, None])
            bins[-1]["y"].extend([s.y0, s.y1, None])
            bins[-1]["z"].extend([s.z0, s.z1, None])
        else:
            if not travel:
                continue
            travel["x"].extend([s.x0, s.x1, None])
            travel["y"].extend([s.y0, s.y1, None])
            travel["z"].extend([s.z0, s.z1, None])

    stats = _stats_from_segments(segments)
    resp = {
        "travel": travel,
        "bins": bins,
        "bin_edges": edges,
        "vmin": stats["vmin"],
        "vmax": stats["vmax"],
        "stats": {**stats, "segments": len(segments)},
        "file": {
            "path": str(p),
            "name": p.name,
            "label": f"{p.parent.name}/{p.name}",
            "size": st.st_size,
            "mtime": st.st_mtime,
        },
    }
    _SEG_CACHE[key] = resp
    return resp


@app.post("/api/send")
async def api_send(request: Request):
    data = await request.json()
    path = data.get("path")
    start = bool(data.get("start"))
    if not path:
        raise HTTPException(400, "path requerido")
    cfg = load_config()
    if not cfg.klipper_url:
        raise HTTPException(400, "Klipper URL não configurado")
    p = Path(path)
    if not p.exists():
        raise HTTPException(404, "arquivo não encontrado")
    try:
        upload_gcode(cfg.klipper_url, p, api_key=cfg.klipper_api_key)
        if start:
            try:
                start_print(cfg.klipper_url, p.name, api_key=cfg.klipper_api_key)
            except MoonrakerError:
                start_print(cfg.klipper_url, f"gcodes/{p.name}", api_key=cfg.klipper_api_key)
        return {"ok": True}
    except MoonrakerError as e:
        raise HTTPException(502, str(e))


@app.post("/api/heat")
async def api_heat(request: Request):
    """Ajusta temperaturas de bico e mesa (preset de aquecimento).

    Body JSON:
      {"tool": 220, "bed": 60, "wait": false}
    - tool: temperatura do bico em °C (opcional)
    - bed: temperatura da mesa em °C (opcional)
    - wait: se true, usa M109/M190 para aguardar atingir as temperaturas
    """
    data = await request.json()
    tool = data.get("tool")
    bed = data.get("bed")
    wait = bool(data.get("wait", False))
    if tool is None and bed is None:
        raise HTTPException(400, "Informe pelo menos 'tool' ou 'bed'.")
    cfg = load_config()
    if not cfg.klipper_url:
        raise HTTPException(400, "Klipper URL não configurado")

    cmds = []
    try:
        if tool is not None:
            t = int(tool)
            cmds.append(("M109" if wait else "M104") + f" S{t}")
        if bed is not None:
            b = int(bed)
            cmds.append(("M190" if wait else "M140") + f" S{b}")
    except ValueError:
        raise HTTPException(400, "Valores de temperatura inválidos.")

    try:
        send_gcode_script(cfg.klipper_url, "\n".join(cmds), api_key=cfg.klipper_api_key)
        return {"ok": True}
    except MoonrakerError as e:
        raise HTTPException(502, str(e))


@app.post("/api/home")
async def api_home():
    """Executa macro HOME no Klipper (homing conforme macro do usuário)."""
    cfg = load_config()
    if not cfg.klipper_url:
        raise HTTPException(400, "Klipper URL não configurado")
    try:
        # Executa a macro HOME definida no Klipper
        macro = cfg.home_macro or "HOME"
        send_gcode_script(cfg.klipper_url, macro, api_key=cfg.klipper_api_key)
        return {"ok": True}
    except MoonrakerError as e:
        raise HTTPException(502, str(e))


def main():
    import uvicorn

    uvicorn.run("gcode_tools.web_app:app", host="0.0.0.0", port=8000, reload=True)


# -------------------- Keep Warm Manager --------------------
import threading
import time


class KeepWarmManager:
    def __init__(self):
        self._lock = threading.Lock()
        self.active: bool = False
        self.until_ts: float = 0.0
        self.tool: int | None = None
        self.bed: int | None = None
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._evt = threading.Event()
        self._started = False

    def start(self, tool: int | None, bed: int | None, minutes: int, cfg):
        mins = max(1, int(minutes))
        now = time.time()
        with self._lock:
            self.active = True
            self.tool = tool
            self.bed = bed
            self.until_ts = now + mins * 60
            self._evt.set()
        if not self._started:
            self._thread.start()
            self._started = True

    def stop(self):
        with self._lock:
            self.active = False
            self.tool = None
            self.bed = None
            self.until_ts = 0.0
            self._evt.set()

    def status(self) -> dict:
        with self._lock:
            left = max(0, int(self.until_ts - time.time())) if self.active else 0
            return {
                "active": self.active,
                "tool": self.tool,
                "bed": self.bed,
                "until": int(self.until_ts),
                "seconds_left": left,
            }

    def _run(self):
        while True:
            self._evt.wait(timeout=5)
            self._evt.clear()
            # inner loop
            while True:
                with self._lock:
                    active = self.active
                    tool = self.tool
                    bed = self.bed
                    until_ts = self.until_ts
                if not active:
                    break
                now = time.time()
                if now >= until_ts:
                    # Expirou: tenta desligar se não estiver imprimindo
                    try:
                        cfg = load_config()
                        if cfg.klipper_url:
                            st = query_printer_objects(cfg.klipper_url, api_key=cfg.klipper_api_key)
                            ps = (st.get('print_stats') or {}).get('state')
                            if ps not in ('printing', 'paused'):
                                off_cmds = []
                                if tool is not None:
                                    off_cmds.append('M104 S0')
                                if bed is not None:
                                    off_cmds.append('M140 S0')
                                if off_cmds:
                                    send_gcode_script(cfg.klipper_url, "\n".join(off_cmds), api_key=cfg.klipper_api_key)
                    except Exception:
                        pass
                    finally:
                        self.stop()
                        break
                # Ainda ativo: reforça setpoints se não estiver imprimindo
                try:
                    cfg = load_config()
                    if cfg.klipper_url:
                        st = query_printer_objects(cfg.klipper_url, api_key=cfg.klipper_api_key)
                        ps = (st.get('print_stats') or {}).get('state')
                        if ps not in ('printing', 'paused'):
                            cmds = []
                            if tool is not None:
                                cmds.append(f'M104 S{int(tool)}')
                            if bed is not None:
                                cmds.append(f'M140 S{int(bed)}')
                            if cmds:
                                send_gcode_script(cfg.klipper_url, "\n".join(cmds), api_key=cfg.klipper_api_key)
                except Exception:
                    pass
                # Intervalo entre reforços
                time.sleep(30)


_keepwarm = KeepWarmManager()


@app.get("/api/keepwarm")
def api_keepwarm_status():
    return _keepwarm.status()


@app.post("/api/keepwarm")
async def api_keepwarm(request: Request):
    data = await request.json()
    enable = bool(data.get('enable', True))
    minutes = int(data.get('minutes', 30))
    cfg = load_config()
    if not cfg.klipper_url:
        raise HTTPException(400, "Klipper URL não configurado")
    if enable:
        tool = data.get('tool')
        bed = data.get('bed')
        try:
            tool = int(tool) if tool is not None else None
            bed = int(bed) if bed is not None else None
        except Exception:
            raise HTTPException(400, "Temperaturas inválidas")
        if tool is None and bed is None:
            raise HTTPException(400, "Informe tool e/ou bed")
        _keepwarm.start(tool, bed, minutes, cfg)
        # Dispara set inicial imediato
        cmds = []
        if tool is not None:
            cmds.append(f'M104 S{tool}')
        if bed is not None:
            cmds.append(f'M140 S{bed}')
        try:
            send_gcode_script(cfg.klipper_url, "\n".join(cmds), api_key=cfg.klipper_api_key)
        except MoonrakerError as e:
            raise HTTPException(502, str(e))
        return {"ok": True, **_keepwarm.status()}
    else:
        _keepwarm.stop()
        return {"ok": True, **_keepwarm.status()}


@app.get("/api/status")
def api_status():
    # Prefer cached status from relay if available
    try:
        if _relay.last_status is not None:
            return _relay.last_status
    except Exception:
        pass
    return _build_status_payload()


def _build_status_payload() -> dict:
    cfg = load_config()
    if not cfg.klipper_url:
        return {"configured": False, "online": False}
    try:
        st = query_printer_objects(cfg.klipper_url, api_key=cfg.klipper_api_key)
        ps = (st.get('print_stats') or {}).get('state') or 'unknown'
        extr = st.get('extruder') or {}
        bed = st.get('heater_bed') or {}
        disp = st.get('display_status') or {}
        filename = (st.get('print_stats') or {}).get('filename')
        progress = disp.get('progress')
        try:
            progress = float(progress) if progress is not None else None
        except Exception:
            progress = None
        pr_dur = (st.get('print_stats') or {}).get('print_duration')
        try:
            pr_dur = float(pr_dur) if pr_dur is not None else None
        except Exception:
            pr_dur = None
        eta = None
        if ps == 'printing' and progress is not None and progress > 0 and pr_dur is not None and pr_dur > 2:
            try:
                eta = int(max(0, pr_dur * (1.0 / progress - 1.0)))
            except Exception:
                eta = None
        def _num(v):
            try:
                return float(v)
            except Exception:
                return None
        return {
            "configured": True,
            "online": True,
            "state": ps,
            "filename": filename,
            "progress": progress,
            "duration_seconds": int(pr_dur) if isinstance(pr_dur, float) else None,
            "eta_seconds": eta,
            "tool": {"actual": _num(extr.get('temperature')), "target": _num(extr.get('target'))},
            "bed": {"actual": _num(bed.get('temperature')), "target": _num(bed.get('target'))},
            "keepwarm": _keepwarm.status(),
        }
    except MoonrakerError:
        return {"configured": True, "online": False, "keepwarm": _keepwarm.status()}


class MoonrakerRelay:
    def __init__(self):
        self.clients: Set[WebSocket] = set()
        self.last_status: Optional[dict] = None
        self._task: Optional[asyncio.Task] = None
        self._lock = asyncio.Lock()
        self._raw_status: dict = {}

    def start(self):
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._run())

    async def register(self, ws: WebSocket):
        async with self._lock:
            self.clients.add(ws)
            # Send last snapshot if available
            if self.last_status is not None:
                try:
                    await ws.send_text(_json.dumps(self.last_status))
                except Exception:
                    pass

    async def unregister(self, ws: WebSocket):
        async with self._lock:
            if ws in self.clients:
                self.clients.remove(ws)

    async def _broadcast(self, payload: dict):
        stale = []
        for c in list(self.clients):
            try:
                await c.send_text(_json.dumps(payload))
            except Exception:
                stale.append(c)
        if stale:
            async with self._lock:
                for c in stale:
                    if c in self.clients:
                        self.clients.remove(c)

    async def _run(self):
        # Lazy import to avoid hard dependency if unused
        import websockets
        import ssl
        while True:
            cfg = load_config()
            if not cfg.klipper_url:
                # No config; broadcast offline
                payload = {"configured": False, "online": False}
                self.last_status = payload
                await self._broadcast(payload)
                await asyncio.sleep(2.0)
                continue
            # Build WS URI
            url = str(cfg.klipper_url)
            if url.startswith("http://"):
                ws_uri = url.replace("http://", "ws://") + "/websocket"
                ws_ssl = None
            elif url.startswith("https://"):
                ws_uri = url.replace("https://", "wss://") + "/websocket"
                # POC: aceitar certificados self-signed sem verificação para ambientes LAN
                # Para produção, troque por um contexto com CA válida.
                ws_ssl = ssl._create_unverified_context()
            else:
                # Assume ws:// provided
                ws_uri = url + "/websocket"
                ws_ssl = None
            # Note: some environments report TypeError for 'extra_headers' on websockets.connect.
            # To maximize compatibility, we omit headers here. If your Moonraker requires an API key
            # for WS, consider allowing LAN access or we can switch to a client lib that supports headers.
            needs_auth = bool(cfg.klipper_api_key)
            try:
                logger.info(f"[relay] Connecting to Moonraker WS: {ws_uri}")
                async with websockets.connect(ws_uri, ssl=ws_ssl, ping_interval=20, ping_timeout=20) as mws:
                    # Subscribe to objects
                    sub = {
                        "jsonrpc": "2.0",
                        "method": "printer.objects.subscribe",
                        "params": {
                            "objects": {
                                "print_stats": None,
                                "display_status": None,
                                "extruder": None,
                                "heater_bed": None,
                            }
                        },
                        "id": 1,
                    }
                    await mws.send(_json.dumps(sub))
                    logger.info("[relay] Subscribed to objects (print_stats, display_status, extruder, heater_bed)")
                    while True:
                        msg = await mws.recv()
                        data = _json.loads(msg)
                        payload = self._map_and_merge_status(data)
                        if payload is not None:
                            self.last_status = payload
                            await self._broadcast(payload)
            except Exception as e:
                # On error, mark offline and retry
                logger.warning(f"[relay] Moonraker WS error: {e}")
                payload = {"configured": True, "online": False, "keepwarm": _keepwarm.status()}
                self.last_status = payload
                await self._broadcast(payload)
                await asyncio.sleep(3.0)

    def _merge_status(self, base: dict, delta: dict) -> dict:
        for k, v in delta.items():
            if isinstance(v, dict):
                base[k] = self._merge_status(base.get(k, {}) if isinstance(base.get(k), dict) else {}, v)
            else:
                base[k] = v
        return base

    def _map_and_merge_status(self, data: dict) -> Optional[dict]:
        # Handle initial result from subscribe and subsequent notify updates, merging deltas
        try:
            status = None
            if data.get("result") and isinstance(data["result"], dict):
                status = data["result"].get("status")
            elif data.get("method") == "notify_status_update":
                params = data.get("params") or []
                if params:
                    status = params[0]
            if not status:
                return None
            # Merge with accumulated raw status to avoid nulls on partial updates
            self._raw_status = self._merge_status(self._raw_status, status)
            snap = self._raw_status
            ps = (snap.get("print_stats") or {}).get("state") or "unknown"
            disp = snap.get("display_status") or {}
            extr = snap.get("extruder") or {}
            bed = snap.get("heater_bed") or {}
            fn = (snap.get("print_stats") or {}).get("filename")
            pr_dur = (snap.get("print_stats") or {}).get("print_duration")
            try:
                pr_dur = float(pr_dur) if pr_dur is not None else None
            except Exception:
                pr_dur = None
            progress = disp.get("progress")
            try:
                progress = float(progress) if progress is not None else None
            except Exception:
                progress = None
            eta = None
            if ps == "printing" and progress is not None and progress > 0 and pr_dur is not None and pr_dur > 2:
                try:
                    eta = int(max(0, pr_dur * (1.0 / progress - 1.0)))
                except Exception:
                    eta = None
            def _num(v):
                try:
                    return float(v)
                except Exception:
                    return None
            return {
                "configured": True,
                "online": True,
                "state": ps,
                "filename": fn,
                "progress": progress,
                "duration_seconds": int(pr_dur) if isinstance(pr_dur, float) else None,
                "eta_seconds": eta,
                "tool": {"actual": _num(extr.get("temperature")), "target": _num(extr.get("target"))},
                "bed": {"actual": _num(bed.get("temperature")), "target": _num(bed.get("target"))},
                "keepwarm": _keepwarm.status(),
            }
        except Exception:
            return None


_relay = MoonrakerRelay()


@app.websocket("/ws/status")
async def ws_status(ws: WebSocket):
    await ws.accept()
    _relay.start()
    try:
        # Send snapshot immediately (relay cache or direct fetch)
        snap = _relay.last_status or _build_status_payload()
        try:
            await ws.send_text(_json.dumps(snap))
        except Exception:
            pass
        await _relay.register(ws)
        # Keep the connection alive; primary updates arrive via relay broadcast
        while True:
            await asyncio.sleep(3600)
    except WebSocketDisconnect:
        await _relay.unregister(ws)
    except Exception:
        try:
            await _relay.unregister(ws)
            await ws.close()
        except Exception:
            pass


@app.on_event("startup")
def _on_startup():
    try:
        _relay.start()
    except Exception:
        pass


@app.post("/api/print/cancel")
def api_print_cancel():
    cfg = load_config()
    if not cfg.klipper_url:
        raise HTTPException(400, "Klipper URL não configurado")
    try:
        mr_cancel_print(cfg.klipper_url, api_key=cfg.klipper_api_key)
        return {"ok": True}
    except MoonrakerError as e:
        raise HTTPException(502, str(e))


@app.post("/api/print/pause")
def api_print_pause():
    cfg = load_config()
    if not cfg.klipper_url:
        raise HTTPException(400, "Klipper URL não configurado")
    try:
        mr_pause_print(cfg.klipper_url, api_key=cfg.klipper_api_key)
        return {"ok": True}
    except MoonrakerError as e:
        raise HTTPException(502, str(e))


@app.post("/api/print/resume")
def api_print_resume():
    cfg = load_config()
    if not cfg.klipper_url:
        raise HTTPException(400, "Klipper URL não configurado")
    try:
        mr_resume_print(cfg.klipper_url, api_key=cfg.klipper_api_key)
        return {"ok": True}
    except MoonrakerError as e:
        raise HTTPException(502, str(e))
@app.post("/api/generator")
async def api_generate(request: Request):
    payload = await request.json()
    points_md = payload.get('points_md')
    segments_md = payload.get('segments_md')
    output_name = (payload.get('output_name') or 'output.gcode').strip()
    target_folder = payload.get('target_folder')
    first_layer_only = bool(payload.get('first_layer_only', False))
    advanced_flow = bool(payload.get('advanced_flow', True))
    config_yaml = payload.get('printer_config')
    if not points_md or not segments_md or not target_folder:
        raise HTTPException(400, "points_md, segments_md e target_folder são obrigatórios")
    # sanitize output name
    import re
    if not re.match(r'^[A-Za-z0-9_.-]+$', output_name):
        raise HTTPException(400, "Nome de arquivo inválido")
    cfg = load_config()
    if target_folder not in cfg.enabled_folders:
        raise HTTPException(403, "Pasta de destino não está habilitada")
    out_dir = Path(target_folder)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / output_name
    # Accept only filesystem paths for points and segments; printer_config may be inline or path
    def _resolve(pstr: str) -> Path:
        p = Path(pstr)
        if not p.is_absolute():
            p = BASE_DIR / p
        return p
    p_points = _resolve(str(points_md))
    p_segs = _resolve(str(segments_md))
    if not p_points.exists() or not p_points.is_file():
        raise HTTPException(400, "points_md deve ser um caminho de arquivo existente")
    if not p_segs.exists() or not p_segs.is_file():
        raise HTTPException(400, "segments_md deve ser um caminho de arquivo existente")
    p_cfg = None
    if config_yaml:
        cpath = _resolve(str(config_yaml))
        if cpath.exists():
            p_cfg = cpath
        else:
            tmpc = out_dir / ".gen_printer.yaml"
            tmpc.write_text(str(config_yaml), encoding='utf-8')
            p_cfg = tmpc
    ok = False
    try:
        ok = run_generator_pipeline(p_points, p_segs, out_path, first_layer_only=first_layer_only, clean_temp=True, config_file=str(p_cfg) if p_cfg else None, enable_advanced_flow=advanced_flow)
    finally:
        # clean inline temp printer_config if created
        if p_cfg and p_cfg.name.startswith('.gen_'):
            try:
                if p_cfg.exists(): p_cfg.unlink()
            except Exception:
                pass
    if not ok:
        raise HTTPException(500, "Falha na geração do G-code")
    st = out_path.stat()
    return {"ok": True, "file": {"path": str(out_path), "name": out_path.name, "size": st.st_size, "mtime": st.st_mtime}}
