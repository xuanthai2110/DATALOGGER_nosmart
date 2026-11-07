"""
backend/drivers/batteries/solis_s6_eh3p99_9k10_nv_yd_h.py — Alias file.
Chuyển tiếp tới backend.drivers.batteries.solis_s6_battery.
"""
from backend.drivers.batteries.solis_s6_battery import (
    BatterySoliss6battery,
    BatterySoliss6eh3p999k10nvydh,
    BatterySoliss6eh3p10k,
)

__all__ = ["BatterySoliss6battery", "BatterySoliss6eh3p999k10nvydh", "BatterySoliss6eh3p10k"]
