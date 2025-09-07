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

