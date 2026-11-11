"""Driver Huawei SUN2000-115KTL-M2 dùng chung logic với Huaweisun2000110ktl."""

from backend.drivers.inverters.huawei_sun2000_110ktl import Huaweisun2000110ktl


class Huaweisun2000115ktlm2(Huaweisun2000110ktl):
    """Driver Inverter Huawei SUN2000-115KTL-M2 (115 kW, 10 MPPT, 20 strings)."""

    default_model = "SUN2000-115KTL-M2"
    default_kw = 115.0
    default_mppt = 10
    default_strings = 20
    default_strings_per_mppt = 2
