"""
backend/drivers/inverters/solis_s6_eh3p10k.py — Alias file cho model S6_EH3P10K.
Chuyển tiếp tới backend.drivers.inverters.solis_s6_eh3p.
"""
from backend.drivers.inverters.solis_s6_eh3p import (
    Soliss6eh3p,
    Soliss6eh3p10k,
    Soliss6eh3p999k10nvydh,
)

__all__ = ["Soliss6eh3p", "Soliss6eh3p10k", "Soliss6eh3p999k10nvydh"]
