"""
backend/drivers/batteries/solis_s6_eh3p.py — Alias file cho dòng Solis S6 Hybrid 3P.
Chuyển tiếp tới backend.drivers.batteries.solis_s6_battery.
"""
from backend.drivers.batteries.solis_s6_battery import (
    BatterySoliss6battery,
    BatterySoliss6eh3p,
    BatterySoliss6eh3p10k,
    BatterySoliss6eh3p999k10nvydh,
)

__all__ = ["BatterySoliss6battery", "BatterySoliss6eh3p", "BatterySoliss6eh3p10k", "BatterySoliss6eh3p999k10nvydh"]
