"""Driver Huawei SUN2000-150K-MG0 dùng chung logic với Huaweisun2000110ktl."""

from backend.drivers.inverters.huawei_sun2000_110ktl import Huaweisun2000110ktl


class Huaweisun2000150kmg0(Huaweisun2000110ktl):
    """Driver Inverter Huawei SUN2000-150K-MG0 (150 kW, 7 MPPT, 21 strings)."""

    default_model = "SUN2000-150K-MG0"
    default_kw = 150.0
    default_mppt = 7
    default_strings = 21
    default_strings_per_mppt = 3
