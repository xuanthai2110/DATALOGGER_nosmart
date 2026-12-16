"""Driver Sungrow SG20KTL-M (2 MPPT, 4 strings, TypeCode 0x0143)."""

from typing import Any, Dict

from backend.drivers.inverters.sungrow_sg110cx import Sungrowsg110cx


class Sungrowsg20ktlm(Sungrowsg110cx):
    """Driver Inverter Sungrow SG20KTL-M kế thừa giao thức Sungrow, giới hạn 2 MPPT / 4 strings."""

    default_model = "SG20KTL-M"
    default_kw = 22.0
    default_mppt = 2
    default_strings = 4

    def register_map(self) -> Dict[str, Any]:
        base_map = super().register_map()
        base_map["dc"] = [
            reg for reg in base_map["dc"]
            if reg["name"] == "p_dc_w"
            or reg["name"].startswith("mppt_1_")
            or reg["name"].startswith("mppt_2_")
        ]
        base_map["string"] = [
            {
                "name": f"string_{i}_current",
                "address": 7011 + i,
                "length": 1,
                "type": "uint16",
                "scale": 0.01,
            }
            for i in range(1, 5)
        ]
        return base_map

    def read_info(self) -> Dict[str, Any]:
        from backend.services.detect_service import build_sungrow_info_from_parsed

        try:
            parsed = self._read_group(self.register_map()["info"])
            return build_sungrow_info_from_parsed(
                parsed,
                slave_id=self.slave_id,
                default_model=self.default_model,
                default_kw=self.default_kw,
                default_mppt=self.default_mppt,
                default_strings=self.default_strings,
            )
        except Exception:
            info = super().read_info()
            info["model"] = self.default_model
            info["capacity_kw"] = self.default_kw
            info["mppt_count"] = self.default_mppt
            info["string_count"] = self.default_strings
            info["rate_ac_kw"] = self.default_kw
            info["rate_dc_kwp"] = self.default_kw
            return info


SungrowSG20KTLM = Sungrowsg20ktlm
