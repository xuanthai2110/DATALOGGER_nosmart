"""
backend/drivers/meters/solis_s6_eh3p.py — Alias file cho dòng Solis S6 Hybrid 3P.
Chuyển tiếp tới backend.drivers.meters.solis_s6_meter.
"""
from backend.drivers.meters.solis_s6_meter import (
    MeterSoliss6meter,
    MeterSoliss6eh3p,
    MeterSoliss6eh3p10k,
    MeterSoliss6eh3p999k10nvydh,
)

__all__ = ["MeterSoliss6meter", "MeterSoliss6eh3p", "MeterSoliss6eh3p10k", "MeterSoliss6eh3p999k10nvydh"]
