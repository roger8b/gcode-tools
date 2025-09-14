#!/usr/bin/env python3
import re
from pathlib import Path


def convert_points_md_to_csv(md_path: str | Path, csv_path: str | Path, first_layer_only: bool = False) -> int:
    p = Path(md_path); out = Path(csv_path)
    content = p.read_text(encoding='utf-8')
    pattern = r'^\d+\.\s*\{([^}]+)\}'
    matches = re.findall(pattern, content, re.MULTILINE)
    rows: list[str] = []
    for m in matches:
        coords = [c.strip() for c in m.split(',')]
        if len(coords) != 3: continue
        if first_layer_only:
            try:
                if float(coords[2]) != 0.0:
                    continue
            except Exception:
                continue
        rows.append(','.join(coords))
    out.write_text('\n'.join(rows) + ('\n' if rows else ''), encoding='utf-8')
    return len(rows)


def convert_segments_md_to_csv(
    md_path: str | Path,
    csv_path: str | Path,
    first_layer_only: bool = False,
    count_limit: int | None = None,
) -> int:
    p = Path(md_path); out = Path(csv_path)
    lines = p.read_text(encoding='utf-8').splitlines()
    rows: list[str] = []
    count = 0
    for line in lines:
        m = re.match(r'^\d+\.\s+([0-9.]+)', line.strip())
        if not m: continue
        if first_layer_only and count_limit is not None and count >= count_limit:
            break
        rows.append(m.group(1)); count += 1
    out.write_text('\n'.join(rows) + ('\n' if rows else ''), encoding='utf-8')
    return len(rows)
