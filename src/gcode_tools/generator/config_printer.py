#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional, List
import yaml


class ConfigManager:
    def __init__(self, config_file: Optional[str] = None):
        if config_file is None:
            # default to project root printer_config.yaml
            project_root = Path(__file__).resolve().parents[3]
            config_file = project_root / "printer_config.yaml"
        self.config_file = Path(config_file)
        self.config = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        try:
            if not self.config_file.exists():
                return self._defaults()
            with self.config_file.open('r', encoding='utf-8') as fh:
                data = yaml.safe_load(fh)
                if not isinstance(data, dict):
                    return self._defaults()
                return data
        except Exception:
            return self._defaults()

    def _defaults(self) -> Dict[str, Any]:
        return {
            'printer': { 'name': 'FLSUN QQ Delta', 'type': 'delta' },
            'print_settings': {
                'layer_height': 0.2,
                'line_width': 0.4,
                'nozzle_diameter': 0.4,
                'filament_diameter': 1.75,
                'print_speed': 1800,
            },
            'material': {
                'type': 'PLA', 'density': 1.24, 'optimal_temp': 210, 'bed_temp': 60, 'nozzle_temp': 200,
            },
            'extrusion': {
                'flow_rate_multiplier': 0.95,
                'pressure_advance_compensation': 0.95,
                'temp_coefficient': 0.002,
                'optimal_speed': 30,
                'speed_compensation_enabled': True,
            },
            'advanced_flow_control': {
                'enabled': True,
                'smoothing': { 'max_flow_change_per_mm': 1.2, 'smoothing_window': 8, 'exponential_alpha': 0.25 },
                'speed_control': { 'base_speed': 40.0, 'high_flow_threshold': 6.5, 'low_flow_threshold': 1.0, 'speed_reduction_factor': 0.65, 'speed_increase_factor': 1.3 },
                'geometry': { 'corner_flow_reduction': 0.75, 'sharp_corner_threshold': 30.0, 'gentle_corner_threshold': 12.0 },
                'motion': { 'max_acceleration': 2200.0, 'junction_deviation': 0.035, 'look_ahead_segments': 5 },
                'look_ahead': { 'prediction_distance': 18.0, 'transition_smoothness': 0.15, 'min_transition_length': 2.5 },
            },
            'klipper': {
                'pressure_advance': 0.055,
                'velocity_limit': 50,
                'acceleration_limit': 3000,
                'start_macro': 'START_PRINT',
                'end_macro': 'END_PRINT',
                'relative_extrusion': True,
                'periodic_extruder_reset': True,
            },
            'debug': { 'verbose_gcode': True, 'include_analysis_report': True, 'show_speed_changes': True, 'show_corner_types': True },
            'validation': { 'check_build_volume': True, 'max_extrusion_per_move': 5.0, 'warn_sharp_direction_changes': True },
        }

    def get(self, key_path: str, default=None):
        cur: Any = self.config
        for k in key_path.split('.'):
            if isinstance(cur, dict) and k in cur:
                cur = cur[k]
            else:
                return default
        return cur

    def get_print_settings(self) -> Dict[str, Any]: return self.config.get('print_settings', {})
    def get_material_settings(self) -> Dict[str, Any]: return self.config.get('material', {})
    def get_extrusion_settings(self) -> Dict[str, Any]: return self.config.get('extrusion', {})
    def get_advanced_flow_config(self) -> Dict[str, Any]:
        afc = self.config.get('advanced_flow_control', {})
        return {
            'max_flow_change_per_mm': afc.get('smoothing', {}).get('max_flow_change_per_mm', 1.2),
            'smoothing_window': afc.get('smoothing', {}).get('smoothing_window', 8),
            'exponential_alpha': afc.get('smoothing', {}).get('exponential_alpha', 0.25),
            'base_speed': afc.get('speed_control', {}).get('base_speed', 40.0),
            'high_flow_threshold': afc.get('speed_control', {}).get('high_flow_threshold', 6.5),
            'low_flow_threshold': afc.get('speed_control', {}).get('low_flow_threshold', 1.0),
            'speed_reduction_factor': afc.get('speed_control', {}).get('speed_reduction_factor', 0.65),
            'speed_increase_factor': afc.get('speed_control', {}).get('speed_increase_factor', 1.3),
            'corner_flow_reduction': afc.get('geometry', {}).get('corner_flow_reduction', 0.75),
            'sharp_corner_threshold': afc.get('geometry', {}).get('sharp_corner_threshold', 30.0),
            'gentle_corner_threshold': afc.get('geometry', {}).get('gentle_corner_threshold', 12.0),
            'max_acceleration': afc.get('motion', {}).get('max_acceleration', 2200.0),
            'junction_deviation': afc.get('motion', {}).get('junction_deviation', 0.035),
            'look_ahead_segments': afc.get('motion', {}).get('look_ahead_segments', 5),
            'prediction_distance': afc.get('look_ahead', {}).get('prediction_distance', 18.0),
            'transition_smoothness': afc.get('look_ahead', {}).get('transition_smoothness', 0.15),
            'min_transition_length': afc.get('look_ahead', {}).get('min_transition_length', 2.5),
        }
    def get_klipper_settings(self) -> Dict[str, Any]: return self.config.get('klipper', {})
    def is_advanced_flow_enabled(self) -> bool: return bool(self.get('advanced_flow_control.enabled', True))
