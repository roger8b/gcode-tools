#!/usr/bin/env python3
import numpy as np
import math
from collections import deque
from dataclasses import dataclass
from typing import List


@dataclass
class FlowSegment:
    index: int
    length: float
    x: float
    y: float
    z: float
    original_flow_rate: float
    smoothed_flow_rate: float | None = None
    dynamic_speed: float | None = None
    direction_change: float = 0.0
    corner_type: str = 'straight'
    acceleration_factor: float = 1.0


class AdvancedFlowSmoother:
    def __init__(self, config: dict | None = None):
        default_config = {
            'max_flow_change_per_mm': 1.5,
            'smoothing_window': 7,
            'exponential_alpha': 0.3,
            'base_speed': 45.0,
            'high_flow_threshold': 7.0,
            'low_flow_threshold': 1.2,
            'speed_reduction_factor': 0.6,
            'speed_increase_factor': 1.4,
            'corner_flow_reduction': 0.8,
            'sharp_corner_threshold': 35.0,
            'gentle_corner_threshold': 15.0,
            'max_acceleration': 2500.0,
            'junction_deviation': 0.04,
            'look_ahead_segments': 4,
        }
        self.config = {**default_config, **(config or {})}
        self.flow_history = deque(maxlen=self.config['smoothing_window'] * 2)

    def process_segments(self, points: np.ndarray, segments: np.ndarray) -> List[FlowSegment]:
        if len(points) != len(segments):
            raise ValueError("Points and segments arrays must have the same length")
        flow_segments: List[FlowSegment] = []
        for i, (point, seg_len) in enumerate(zip(points, segments)):
            x, y, z = point
            original_flow = seg_len * 0.029417
            flow_segments.append(FlowSegment(i, float(seg_len), float(x), float(y), float(z), float(original_flow)))
        self._analyze_geometry(flow_segments)
        self._apply_exponential_smoothing(flow_segments)
        self._apply_gradient_limiting(flow_segments)
        self._apply_junction_compensation(flow_segments)
        self._calculate_dynamic_speeds(flow_segments)
        self._apply_acceleration_smoothing(flow_segments)
        return flow_segments

    def _analyze_geometry(self, segments: List[FlowSegment]):
        for i in range(1, len(segments) - 1):
            cur = segments[i]; prev = segments[i-1]; nxt = segments[i+1]
            v1 = np.array([cur.x - prev.x, cur.y - prev.y]); v2 = np.array([nxt.x - cur.x, nxt.y - cur.y])
            n1 = np.linalg.norm(v1); n2 = np.linalg.norm(v2)
            if n1 > 0 and n2 > 0:
                u1 = v1 / n1; u2 = v2 / n2
                dotp = np.clip(np.dot(u1, u2), -1.0, 1.0)
                ang = math.degrees(math.acos(dotp))
                cur.direction_change = ang
                if ang < self.config['gentle_corner_threshold']:
                    cur.corner_type = 'straight'
                elif ang < self.config['sharp_corner_threshold']:
                    cur.corner_type = 'gentle'
                else:
                    cur.corner_type = 'sharp'

    def _apply_exponential_smoothing(self, segments: List[FlowSegment]):
        alpha = self.config['exponential_alpha']
        segments[0].smoothed_flow_rate = segments[0].original_flow_rate
        self.flow_history.append(segments[0].smoothed_flow_rate)
        for i in range(1, len(segments)):
            prev = segments[i-1].smoothed_flow_rate or segments[i-1].original_flow_rate
            cur = segments[i].original_flow_rate
            sm = alpha * cur + (1 - alpha) * prev
            segments[i].smoothed_flow_rate = sm
            self.flow_history.append(sm)

    def _apply_gradient_limiting(self, segments: List[FlowSegment]):
        m = self.config['max_flow_change_per_mm']
        for i in range(1, len(segments)):
            c = segments[i]; p = segments[i-1]
            diff = (c.smoothed_flow_rate or c.original_flow_rate) - (p.smoothed_flow_rate or p.original_flow_rate)
            limit = m * max(1e-6, c.length)
            if abs(diff) > limit:
                c.smoothed_flow_rate = (p.smoothed_flow_rate or p.original_flow_rate) + (limit if diff > 0 else -limit)

    def _apply_junction_compensation(self, segments: List[FlowSegment]):
        for s in segments:
            if s.corner_type == 'sharp':
                s.smoothed_flow_rate = (s.smoothed_flow_rate or s.original_flow_rate) * self.config['corner_flow_reduction']
            elif s.corner_type == 'gentle':
                red = 1.0 - (s.direction_change / 90.0) * (1.0 - self.config['corner_flow_reduction'])
                s.smoothed_flow_rate = (s.smoothed_flow_rate or s.original_flow_rate) * red

    def _calculate_dynamic_speeds(self, segments: List[FlowSegment]):
        base = self.config['base_speed']; hi = self.config['high_flow_threshold']; lo = self.config['low_flow_threshold']
        for s in segments:
            f = s.smoothed_flow_rate or s.original_flow_rate
            sp = base
            if f > hi:
                sp *= self.config['speed_reduction_factor'] * (hi / f)
            elif f < lo and f > 0:
                sp *= min(self.config['speed_increase_factor'], lo / f)
            if s.corner_type == 'sharp': sp *= 0.7
            elif s.corner_type == 'gentle': sp *= 0.85
            s.dynamic_speed = float(max(10.0, min(sp, 80.0)))

    def _apply_acceleration_smoothing(self, segments: List[FlowSegment]):
        max_accel = self.config['max_acceleration']
        for i in range(1, len(segments)):
            c = segments[i]; p = segments[i-1]
            dv = abs((c.dynamic_speed or 0) - (p.dynamic_speed or 0))
            t = c.length / max(1e-6, ((c.dynamic_speed or 0) + (p.dynamic_speed or 0)) / 2)
            if t > 0:
                req = dv / t
                if req > max_accel:
                    max_dv = max_accel * t
                    if (c.dynamic_speed or 0) > (p.dynamic_speed or 0):
                        c.dynamic_speed = (p.dynamic_speed or 0) + max_dv
                    else:
                        c.dynamic_speed = (p.dynamic_speed or 0) - max_dv


class LookAheadFlowPlanner:
    def __init__(self, config: dict | None = None):
        default = {'prediction_distance': 15.0, 'transition_smoothness': 0.2, 'min_transition_length': 3.0}
        self.config = {**default, **(config or {})}

    def apply_look_ahead_planning(self, segments: List[FlowSegment]) -> List[FlowSegment]:
        pred = self.config['prediction_distance']; tf = self.config['transition_smoothness']
        for i, s in enumerate(segments):
            if i >= len(segments) - 1: continue
            ups = []; dsum = 0.0
            for j in range(i+1, len(segments)):
                dsum += segments[j].length
                if dsum > pred: break
                ups.append(segments[j].smoothed_flow_rate or segments[j].original_flow_rate)
            if ups:
                avg = float(np.mean(ups)); cur = s.smoothed_flow_rate or s.original_flow_rate
                if s.length > self.config['min_transition_length']:
                    s.smoothed_flow_rate = cur + (avg - cur) * tf * 0.5
        return segments


class FlowQualityAnalyzer:
    @staticmethod
    def analyze_flow_improvements(original_segments: List[FlowSegment], smoothed_segments: List[FlowSegment]) -> dict:
        of = [s.original_flow_rate for s in original_segments]
        sf = [s.smoothed_flow_rate for s in smoothed_segments]
        sp = [s.dynamic_speed for s in smoothed_segments]
        ov = float(np.var(of)); sv = float(np.var(sf))
        var_red = ((ov - sv) / ov * 100) if ov > 0 else 0.0
        orng = max(of) - min(of) if of else 0.0
        srng = max(sf) - min(sf) if sf else 0.0
        rng_red = ((orng - srng) / orng * 100) if orng > 0 else 0.0
        sharp = sum(1 for s in smoothed_segments if s.corner_type == 'sharp')
        gentle = sum(1 for s in smoothed_segments if s.corner_type == 'gentle')
        return {
            'flow_statistics': {
                'original_variance': ov,
                'smoothed_variance': sv,
                'variance_reduction_percent': var_red,
                'original_range': orng,
                'smoothed_range': srng,
                'range_reduction_percent': rng_red,
                'original_flow_range': (min(of) if of else 0.0, max(of) if of else 0.0),
                'smoothed_flow_range': (min(sf) if sf else 0.0, max(sf) if sf else 0.0),
            },
            'speed_statistics': {
                'average_speed': float(np.mean(sp)) if sp else 0.0,
                'speed_variance': float(np.var(sp)) if sp else 0.0,
                'speed_range': (min(sp) if sp else 0.0, max(sp) if sp else 0.0),
            },
            'geometry_analysis': {
                'total_segments': len(smoothed_segments),
                'sharp_corners': sharp,
                'gentle_corners': gentle,
                'straight_segments': len(smoothed_segments) - sharp - gentle,
            },
        }

    @staticmethod
    def generate_quality_report(analysis: dict) -> str:
        fs = analysis['flow_statistics']; ss = analysis['speed_statistics']; gs = analysis['geometry_analysis']
        return (
            "Advanced Flow Control Analysis\n" +
            f"Variance reduction: {fs['variance_reduction_percent']:.1f}%\n" +
            f"Range reduction: {fs['range_reduction_percent']:.1f}%\n" +
            f"Avg speed: {ss['average_speed']:.1f} mm/s\n" +
            f"Segments: {gs['total_segments']} (sharp: {gs['sharp_corners']}, gentle: {gs['gentle_corners']})"
        )


def create_flsun_qq_config() -> dict:
    return {
        'max_flow_change_per_mm': 1.2,
        'smoothing_window': 8,
        'exponential_alpha': 0.25,
        'base_speed': 40.0,
        'high_flow_threshold': 6.5,
        'low_flow_threshold': 1.0,
        'speed_reduction_factor': 0.65,
        'speed_increase_factor': 1.3,
        'corner_flow_reduction': 0.75,
        'sharp_corner_threshold': 30.0,
        'gentle_corner_threshold': 12.0,
        'max_acceleration': 2200.0,
        'junction_deviation': 0.035,
        'look_ahead_segments': 5,
        'prediction_distance': 18.0,
        'transition_smoothness': 0.15,
        'min_transition_length': 2.5,
    }

