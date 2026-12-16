"""Driver Sungrow SG15KTL-M (2 MPPT, 4 strings, TypeCode 0x0142)."""

from backend.drivers.inverters.sungrow_sg20ktl_m import Sungrowsg20ktlm


class Sungrowsg15ktlm(Sungrowsg20ktlm):
    """Driver Inverter Sungrow SG15KTL-M kế thừa trực tiếp Sungrowsg20ktlm (2 MPPT, 4 strings)."""

    default_model = "SG15KTL-M"
    default_kw = 16.5
    default_mppt = 2
    default_strings = 4


SungrowSG15KTLM = Sungrowsg15ktlm
