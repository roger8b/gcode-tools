from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import json
from typing import Any, Dict, List


def _project_root() -> Path:
    # src/gcode_tools/config.py -> src -> project root
    return Path(__file__).resolve().parents[2]


def get_config_path() -> Path:
    return _project_root() / ".gcode-tools.json"


@dataclass
class Config:
    version: int = 1
    folders: List[str] = None  # type: ignore
    enabled_folders: List[str] = None  # type: ignore
    # Klipper / Moonraker settings
    klipper_url: str | None = None
    klipper_api_key: str | None = None
    # Printer adjustments
    home_macro: str | None = None
    presets: List[dict] | None = None  # each: {label, tool?, bed?, wait?}
    # Visualization
    renderer: str | None = "webgl"  # 'webgl' or 'plotly'
    # Generator defaults (for Rhino pipeline)
    generator_defaults: Dict[str, Any] | None = None
    # Placeholder for future fields
    extra: Dict[str, Any] = None  # type: ignore

    def __post_init__(self):
        if self.folders is None:
            self.folders = []
        if self.enabled_folders is None:
            self.enabled_folders = []
        if self.extra is None:
            self.extra = {}
        if self.presets is None:
            # default: PLA 220/60 without wait
            self.presets = [
                {"label": "PLA 220/60", "tool": 220, "bed": 60, "wait": False}
            ]
        if self.home_macro is None:
            self.home_macro = "HOME"
        if self.generator_defaults is None:
            self.generator_defaults = {
                "points_md": "../rhino_gcode_processor/data/samples/pontos_amostra.md",
                "segments_md": "../rhino_gcode_processor/data/samples/segmentos_amostra.md",
                "printer_config": "../rhino_gcode_processor/printer_config.yaml",
                "output_name": "sample_output.gcode",
                "first_layer_only": False,
                "advanced_flow": True,
            }


def load_config(path: Path | None = None) -> Config:
    p = path or get_config_path()
    if not p.exists():
        return Config()
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return Config()
    version = int(data.get("version", 1))
    folders = list(map(str, data.get("folders", [])))
    enabled = list(map(str, data.get("enabled_folders", [])))
    klipper_url = data.get("klipper_url")
    klipper_api_key = data.get("klipper_api_key")
    home_macro = data.get("home_macro")
    presets = data.get("presets")
    renderer = data.get("renderer") or "webgl"
    if str(renderer).lower() not in ("webgl", "plotly"):
        renderer = "webgl"
    generator_defaults = data.get("generator_defaults")
    # keep unknown keys for future compatibility
    known = {"version", "folders", "enabled_folders", "klipper_url", "klipper_api_key", "home_macro", "presets", "renderer", "generator_defaults"}
    extra = {k: v for k, v in data.items() if k not in known}
    return Config(
        version=version,
        folders=folders,
        enabled_folders=enabled,
        klipper_url=klipper_url,
        klipper_api_key=klipper_api_key,
        home_macro=home_macro,
        presets=presets,
        renderer=renderer,
        generator_defaults=generator_defaults,
        extra=extra,
    )


def save_config(cfg: Config, path: Path | None = None) -> None:
    p = path or get_config_path()
    # Merge dataclass fields and extra into a single dict
    base = asdict(cfg)
    extra = base.pop("extra", {}) or {}
    base.update(extra)
    p.write_text(json.dumps(base, indent=2, ensure_ascii=False), encoding="utf-8")
