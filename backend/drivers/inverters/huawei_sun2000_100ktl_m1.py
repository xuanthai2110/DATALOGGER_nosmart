"""Driver Huawei SUN2000-100KTL-M1 dùng chung logic với Huaweisun2000110ktl."""

from backend.drivers.inverters.huawei_sun2000_110ktl import Huaweisun2000110ktl


class Huaweisun2000100ktlm1(Huaweisun2000110ktl):
    """Driver Inverter Huawei SUN2000-100KTL-M1 (100 kW, 10 MPPT, 20 strings)."""

    default_model = "SUN2000-100KTL-M1"
    default_kw = 100.0
    default_mppt = 10
    default_strings = 20
    default_strings_per_mppt = 2
