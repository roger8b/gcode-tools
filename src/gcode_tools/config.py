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
    # Placeholder for future fields
    extra: Dict[str, Any] = None  # type: ignore

    def __post_init__(self):
        if self.folders is None:
            self.folders = []
        if self.enabled_folders is None:
            self.enabled_folders = []
        if self.extra is None:
            self.extra = {}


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
    # keep unknown keys for future compatibility
    known = {"version", "folders", "enabled_folders", "klipper_url", "klipper_api_key"}
    extra = {k: v for k, v in data.items() if k not in known}
    return Config(
        version=version,
        folders=folders,
        enabled_folders=enabled,
        klipper_url=klipper_url,
        klipper_api_key=klipper_api_key,
        extra=extra,
    )


def save_config(cfg: Config, path: Path | None = None) -> None:
    p = path or get_config_path()
    # Merge dataclass fields and extra into a single dict
    base = asdict(cfg)
    extra = base.pop("extra", {}) or {}
    base.update(extra)
    p.write_text(json.dumps(base, indent=2, ensure_ascii=False), encoding="utf-8")
