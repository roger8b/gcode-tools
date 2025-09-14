#!/usr/bin/env python3
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from .converter import convert_points_md_to_csv, convert_segments_md_to_csv
from .basic_generator import BasicGCodeGenerator


def run_generator_pipeline(
    points_md: str | Path,
    segments_md: str | Path,
    output_gcode: str | Path,
    first_layer_only: bool = False,
    clean_temp: bool = True,
    config_file: Optional[str] = None,
    enable_advanced_flow: bool = True,
) -> bool:
    tmp_points = Path(output_gcode).with_suffix('.points.tmp.csv')
    tmp_segments = Path(output_gcode).with_suffix('.segments.tmp.csv')
    try:
        n_points = convert_points_md_to_csv(points_md, tmp_points, first_layer_only)
        # When filtering first layer only, ensure segments count matches points count
        n_segs = convert_segments_md_to_csv(segments_md, tmp_segments, first_layer_only, count_limit=(n_points if first_layer_only else None))
        if n_points == 0 or n_segs == 0:
            return False
        gen = BasicGCodeGenerator(enable_advanced_flow_control=enable_advanced_flow, config_file=config_file)
        if not gen.load_data(tmp_points, tmp_segments):
            return False
        return gen.generate_gcode(output_gcode)
    finally:
        if clean_temp:
            for p in (tmp_points, tmp_segments):
                try:
                    if p.exists(): os.remove(p)
                except OSError:
                    pass
