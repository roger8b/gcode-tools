from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Tuple


@dataclass
class Segment:
    x0: float
    y0: float
    z0: float
    x1: float
    y1: float
    z1: float
    extrude: bool
    f: float | None = None  # feed rate (mm/min)


class GCodeState:
    def __init__(self) -> None:
        self.x = 0.0
        self.y = 0.0
        self.z = 0.0
        self.e = 0.0
        self.f = 0.0
        self.absolute_xyz = True  # G90 / G91
        self.absolute_e = True  # M82 / M83


def _parse_float(tokens: dict, key: str, default: float | None = None) -> float | None:
    v = tokens.get(key)
    if v is None:
        return default
    try:
        return float(v)
    except ValueError:
        return default


def _tokenize(line: str) -> Tuple[str | None, dict]:
    # Strip comments in parentheses and after semicolon
    s = []
    in_paren = False
    for ch in line:
        if ch == '(':
            in_paren = True
            continue
        if ch == ')':
            in_paren = False
            continue
        if not in_paren:
            s.append(ch)
    line = ''.join(s)
    line = line.split(';', 1)[0].strip()
    if not line:
        return None, {}

    parts = line.split()
    cmd = parts[0].upper()
    args: dict[str, str] = {}
    for p in parts[1:]:
        if len(p) >= 2:
            k = p[0].upper()
            v = p[1:]
            args[k] = v
    return cmd, args


def parse_gcode(path: str | Path) -> List[Segment]:
    """Parse a G-code file into toolpath segments.

    Handles basic moves: G0/G1 with X/Y/Z/E. Considers absolute/relative (G90/G91, M82/M83).
    Marks segments with extrude=True when E increases (for absolute) or E > 0 (for relative E).
    """
    p = Path(path)
    segments: List[Segment] = []
    state = GCodeState()

    if not p.exists():
        return segments

    with p.open('r', encoding='utf-8', errors='ignore') as fh:
        for raw in fh:
            cmd, args = _tokenize(raw)
            if not cmd:
                continue

            # Modes
            if cmd == 'G90':
                state.absolute_xyz = True
                continue
            if cmd == 'G91':
                state.absolute_xyz = False
                continue
            if cmd == 'M82':
                state.absolute_e = True
                continue
            if cmd == 'M83':
                state.absolute_e = False
                continue

            if cmd in ('G0', 'G00', 'G1', 'G01'):
                x = _parse_float(args, 'X')
                y = _parse_float(args, 'Y')
                z = _parse_float(args, 'Z')
                e = _parse_float(args, 'E')
                f = _parse_float(args, 'F')

                x1 = state.x if x is None else (x if state.absolute_xyz else state.x + x)
                y1 = state.y if y is None else (y if state.absolute_xyz else state.y + y)
                z1 = state.z if z is None else (z if state.absolute_xyz else state.z + z)

                # Extrusion check
                if e is None:
                    extrude = False
                    e1 = state.e
                else:
                    if state.absolute_e:
                        extrude = (e > state.e)
                        e1 = e
                    else:
                        extrude = (e > 0)
                        e1 = state.e + e

                # Only add segment if there is movement
                if (x1 != state.x) or (y1 != state.y) or (z1 != state.z):
                    f_curr = f if f is not None else (state.f if state.f else None)
                    segments.append(
                        Segment(state.x, state.y, state.z, x1, y1, z1, extrude, f=f_curr)
                    )

                # Update state
                state.x, state.y, state.z, state.e = x1, y1, z1, e1
                if f is not None:
                    state.f = f
                continue

            # Ignore other commands for MVP
            continue

    return segments


def segments_to_polyline(series: Iterable[Segment], extrude_only: bool | None = None) -> Tuple[list, list, list]:
    """Flatten segments to x/y/z arrays with None separators for Plotly.

    extrude_only: True -> include only extrusion, False -> only travel, None -> all
    """
    xs: list[float | None] = []
    ys: list[float | None] = []
    zs: list[float | None] = []
    for s in series:
        if extrude_only is True and not s.extrude:
            continue
        if extrude_only is False and s.extrude:
            continue
        xs.extend([s.x0, s.x1, None])
        ys.extend([s.y0, s.y1, None])
        zs.extend([s.z0, s.z1, None])
    return xs, ys, zs
