from __future__ import annotations

from pathlib import Path
from typing import Optional

import requests


class MoonrakerError(Exception):
    pass


def _normalize_base(url: str) -> str:
    url = url.strip()
    if url.endswith('/'):
        url = url[:-1]
    return url


def _headers(api_key: Optional[str]) -> dict:
    h = {"Accept": "application/json"}
    if api_key:
        h["X-Api-Key"] = api_key
    return h


def upload_gcode(base_url: str, file_path: Path, api_key: Optional[str] = None) -> dict:
    base = _normalize_base(base_url)
    url = f"{base}/server/files/upload"
    if not file_path.exists() or not file_path.is_file():
        raise MoonrakerError("Arquivo não encontrado para upload.")
    with file_path.open('rb') as fh:
        files = {"file": (file_path.name, fh, "application/octet-stream")}
        data = {"root": "gcodes"}
        resp = requests.post(url, headers=_headers(api_key), files=files, data=data, timeout=30)
    if resp.status_code >= 400:
        raise MoonrakerError(f"Falha no upload: {resp.status_code} {resp.text}")
    try:
        return resp.json()
    except Exception:
        return {"status": "ok"}


def start_print(base_url: str, filename: str, api_key: Optional[str] = None) -> dict:
    """Inicia a impressão para um arquivo no root 'gcodes'.

    filename: nome do arquivo (ex: 'peça.gcode') ou caminho relativo dentro de 'gcodes'.
    """
    base = _normalize_base(base_url)
    url = f"{base}/printer/print/start"
    # Moonraker aceita JSON com 'filename'
    payload = {"filename": filename}
    resp = requests.post(url, headers={**_headers(api_key), "Content-Type": "application/json"}, json=payload, timeout=15)
    if resp.status_code >= 400:
        raise MoonrakerError(f"Falha ao iniciar impressão: {resp.status_code} {resp.text}")
    try:
        return resp.json()
    except Exception:
        return {"status": "ok"}


def send_gcode_script(base_url: str, script: str, api_key: Optional[str] = None) -> dict:
    """Envia um ou mais comandos G-code para o Klipper via Moonraker.

    Use para presets de aquecimento, por exemplo:
      M104 S220\nM140 S60
    Se quiser aguardar temperaturas, utilize M109 (bico) e M190 (mesa).
    """
    base = _normalize_base(base_url)
    url = f"{base}/printer/gcode/script"
    payload = {"script": script}
    resp = requests.post(
        url,
        headers={**_headers(api_key), "Content-Type": "application/json"},
        json=payload,
        timeout=15,
    )
    if resp.status_code >= 400:
        raise MoonrakerError(f"Falha ao enviar script: {resp.status_code} {resp.text}")
    try:
        return resp.json()
    except Exception:
        return {"status": "ok"}


def cancel_print(base_url: str, api_key: Optional[str] = None) -> dict:
    base = _normalize_base(base_url)
    url = f"{base}/printer/print/cancel"
    resp = requests.post(url, headers=_headers(api_key), timeout=10)
    if resp.status_code >= 400:
        raise MoonrakerError(f"Falha ao cancelar impressão: {resp.status_code} {resp.text}")
    try:
        return resp.json()
    except Exception:
        return {"status": "ok"}


def pause_print(base_url: str, api_key: Optional[str] = None) -> dict:
    base = _normalize_base(base_url)
    url = f"{base}/printer/print/pause"
    resp = requests.post(url, headers=_headers(api_key), timeout=10)
    if resp.status_code >= 400:
        raise MoonrakerError(f"Falha ao pausar impressão: {resp.status_code} {resp.text}")
    try:
        return resp.json()
    except Exception:
        return {"status": "ok"}


def resume_print(base_url: str, api_key: Optional[str] = None) -> dict:
    base = _normalize_base(base_url)
    url = f"{base}/printer/print/resume"
    resp = requests.post(url, headers=_headers(api_key), timeout=10)
    if resp.status_code >= 400:
        raise MoonrakerError(f"Falha ao retomar impressão: {resp.status_code} {resp.text}")
    try:
        return resp.json()
    except Exception:
        return {"status": "ok"}


def query_printer_objects(base_url: str, api_key: Optional[str] = None) -> dict:
    """Consulta objetos essenciais para status de impressão e alvos de temperatura.

    Retorna um dicionário com chaves 'print_stats', 'extruder', 'heater_bed' (se disponíveis).
    """
    base = _normalize_base(base_url)
    # Include display_status for 'progress'
    url = f"{base}/printer/objects/query?print_stats&extruder&heater_bed&display_status"
    resp = requests.get(url, headers=_headers(api_key), timeout=10)
    if resp.status_code >= 400:
        raise MoonrakerError(f"Falha ao consultar status: {resp.status_code} {resp.text}")
    try:
        j = resp.json()
    except Exception as e:
        raise MoonrakerError(f"Resposta inválida do Moonraker: {e}")
    return j.get('result', {}).get('status', {})
