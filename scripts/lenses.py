#!/usr/bin/env python3
"""Lens arithmetic for a camera language: angle of view, framing distance and depth of field.

Standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import sys


def angle_of_view(focal_mm: float, sensor_mm: float = 36.0) -> float:
    """Angle of view in degrees across the given sensor dimension, rectilinear lens focused far away."""
    return math.degrees(2 * math.atan(sensor_mm / (2 * focal_mm)))


def distance_for_width(width_m: float, focal_mm: float, sensor_mm: float = 36.0) -> float:
    """Camera-to-subject distance at which the frame spans width_m (thin lens, distance much larger than focal length)."""
    return width_m * focal_mm / sensor_mm


def depth_of_field(focal_mm: float, f_stop: float, focus_m: float, coc_mm: float = 0.030) -> tuple[float, float]:
    """Near and far limits of acceptable sharpness in metres; far is infinity at or beyond the hyperfocal distance."""
    s = focus_m * 1000.0
    hyperfocal = focal_mm * focal_mm / (f_stop * coc_mm) + focal_mm
    near = s * (hyperfocal - focal_mm) / (hyperfocal + s - 2 * focal_mm)
    far = math.inf if s >= hyperfocal else s * (hyperfocal - focal_mm) / (hyperfocal - s)
    return near / 1000.0, far / 1000.0


def table(focals, sensor_mm: float, width_m: float, f_stop: float, coc_mm: float) -> list[dict]:
    rows = []
    for focal in focals:
        distance = distance_for_width(width_m, focal, sensor_mm)
        near, far = depth_of_field(focal, f_stop, distance, coc_mm)
        rows.append({"focal_mm": focal, "angle_deg": round(angle_of_view(focal, sensor_mm), 1),
                     "distance_m": round(distance, 3), "near_m": round(near, 3),
                     "far_m": None if math.isinf(far) else round(far, 3)})
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Compare lenses at matched framing: distance, angle and depth of field.")
    parser.add_argument("focal", nargs="+", type=float, help="focal lengths in mm")
    parser.add_argument("--width", type=float, default=0.6, help="frame width at the subject in metres (default 0.6)")
    parser.add_argument("--sensor", type=float, default=36.0, help="sensor width in mm (default 36)")
    parser.add_argument("--f-stop", type=float, default=4.0)
    parser.add_argument("--coc", type=float, default=0.030, help="circle of confusion in mm (default 0.030 for 36 mm wide)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if min(args.focal + [args.width, args.sensor, args.f_stop, args.coc]) <= 0:
        parser.error("all values must be positive")
    rows = table(args.focal, args.sensor, args.width, args.f_stop, args.coc)
    if args.json:
        print(json.dumps(rows, indent=2))
        return 0
    print(f"frame width {args.width} m, sensor {args.sensor} mm, f/{args.f_stop}")
    print("focal  angle  distance  sharp from  to")
    for r in rows:
        far = "infinity" if r["far_m"] is None else f"{r['far_m']:.3f} m"
        print(f"{r['focal_mm']:5.0f}  {r['angle_deg']:5.1f}  {r['distance_m']:6.2f} m  {r['near_m']:7.3f} m  {far}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
