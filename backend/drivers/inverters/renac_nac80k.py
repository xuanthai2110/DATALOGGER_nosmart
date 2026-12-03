"""
backend/drivers/inverters/renac_nac80k.py — Driver cho inverter Renac NAC80K (On-Grid 80kW 3 Pha).
Giao thức: JXNT MODBUS Interface Definition Description (RenacPower-On-Grid-Inverter-Modbus-Protocol-V0-02).
Quy ước địa chỉ: Địa chỉ trong tài liệu là địa chỉ wire 0-based dùng trực tiếp trên khung Modbus.
"""

import logging
import math
from datetime import datetime
from typing import Any, Dict, List, Optional

from backend.drivers.inverters.base import BaseDriver

logger = logging.getLogger(__name__)

RATED_POWER_KW = 80.0
RATED_DC_KWP = 88.0
MPPT_COUNT = 4


class Renacnac80k(BaseDriver):
    """Driver Modbus RTU/TCP cho inverter 3 pha Renac NAC80K."""

    def __init__(self, transport, slave_id: int = 1):
        self.transport = transport
        self.slave_id = slave_id
        self.model = "NAC80K"

    # =========================================================
    # ================= REGISTER MAP ==========================
    # =========================================================

    def register_map(self) -> Dict[str, Any]:
        dc_regs = [
            {"name": "dc_connection_count", "address": 10800, "length": 1, "type": "sint16", "scale": None},
        ]
        for i in range(1, MPPT_COUNT + 1):
            base = 10801 + (i - 1) * 4
            dc_regs.extend([
                {"name": f"mppt_{i}_voltage", "address": base,     "length": 1, "type": "sint16", "scale": 0.1},
                {"name": f"mppt_{i}_current", "address": base + 1, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": f"mppt_{i}_power",   "address": base + 2, "length": 2, "type": "sint32", "scale": 1},
            ])

        return {
            "info": [
                {"name": "type_code",        "address": 10000, "length": 1,  "type": "uint16", "scale": None},
                {"name": "model_name",       "address": 10004, "length": 16, "type": "string", "scale": None},
                {"name": "manufacturer",     "address": 10020, "length": 16, "type": "string", "scale": None},
                {"name": "serial_number",    "address": 10036, "length": 16, "type": "string", "scale": None},
                {"name": "protocol_version", "address": 10052, "length": 1,  "type": "uint16", "scale": None},
                {"name": "main_cpu_version", "address": 10053, "length": 3,  "type": "string", "scale": None},
                {"name": "slave_cpu_version","address": 10056, "length": 3,  "type": "string", "scale": None},
                {"name": "hmi_version",      "address": 10059, "length": 3,  "type": "string", "scale": None},
            ],
            "ac": [
                {"name": "p_inv_w",   "address": 10513, "length": 2, "type": "sint32", "scale": 1},
                {"name": "q_inv_var", "address": 10515, "length": 2, "type": "sint32", "scale": 1},
                {"name": "v_a",       "address": 10518, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "i_a",       "address": 10519, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "grid_hz",   "address": 10520, "length": 1, "type": "uint16", "scale": 0.01},
                # Tài liệu Renac mục 2.1 (trang 26) đặt T phase tại 10521-10523 và S phase tại 10524-10526.
                {"name": "v_c",       "address": 10521, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "i_c",       "address": 10522, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "v_b",       "address": 10524, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "i_b",       "address": 10525, "length": 1, "type": "sint16", "scale": 0.1},
            ],
            "dc": dc_regs,
            "string": [
                {"name": f"string_{i}_current", "address": 10802 + (i - 1) * 4, "length": 1, "type": "sint16", "scale": 0.1}
                for i in range(1, MPPT_COUNT + 1)
            ],
            "stat": [
                {"name": "e_daily",            "address": 10507, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "daily_running_time", "address": 10508, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "e_total",            "address": 10509, "length": 2, "type": "uint32", "scale": 0.1},
                {"name": "total_running_time", "address": 10511, "length": 2, "type": "uint32", "scale": 1},
                {"name": "ir",                 "address": 10517, "length": 1, "type": "uint16", "scale": 1},
                {"name": "temp_c",             "address": 12000, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "ambient_temp_c",     "address": 12001, "length": 1, "type": "sint16", "scale": 0.1},
            ],
            "control": [
                {"name": "remote_on_off",          "address": 30005, "length": 1, "type": "uint16", "scale": None},
                {"name": "power_limit_enable",     "address": 40600, "length": 1, "type": "uint16", "scale": None},
                {"name": "power_limit_percent",    "address": 40601, "length": 1, "type": "uint16", "scale": 1},
                {"name": "reactive_mode",          "address": 40800, "length": 1, "type": "uint16", "scale": None},
                {"name": "power_factor",           "address": 40801, "length": 1, "type": "sint16", "scale": 0.01},
                {"name": "reactive_power_percent", "address": 40802, "length": 1, "type": "sint16", "scale": 0.01},
                {"name": "rtc",                    "address": 50058, "length": 7, "type": "string", "scale": None},
            ],
        }

    # =========================================================
    # ================= MODBUS HELPERS ========================
    # =========================================================

    def _read_holding_block(self, start: int, length: int) -> List[int]:
        response = self.transport.read_holding_registers(
            address=start,
            count=length,
            slave=self.slave_id,
        )
        if response is None or (hasattr(response, "isError") and response.isError()):
            raise Exception(f"Modbus read holding error at {start} (len={length}): {response}")
        return list(response.registers)

    @staticmethod
    def _ensure_write_ok(response, action: str) -> bool:
        if response is None:
            raise Exception(f"{action} returned no response")
        if hasattr(response, "isError") and response.isError():
            raise Exception(f"{action} failed: {response}")
        return True

    def _write_single(self, address: int, value: int, action: str) -> bool:
        response = self.transport.write_register(
            address=address,
            value=value & 0xFFFF,
            slave=self.slave_id,
        )
        return self._ensure_write_ok(response, action)

    def _write_multiple(self, address: int, values: List[int], action: str) -> bool:
        if hasattr(self.transport, "write_multiple_registers"):
            response = self.transport.write_multiple_registers(
                address=address,
                values=[v & 0xFFFF for v in values],
                slave=self.slave_id,
            )
        else:
            response = self.transport.write_registers(
                address=address,
                values=[v & 0xFFFF for v in values],
                slave=self.slave_id,
            )
        return self._ensure_write_ok(response, action)

    @staticmethod
    def _group_contiguous(regs: List[Dict[str, Any]], max_gap: int = 4) -> List[List[Dict[str, Any]]]:
        """Gom nhóm thanh ghi gần nhau (đọc gộp qua các thanh ghi NA nhỏ, tách ở vùng TBD lớn)."""
        if not regs:
            return []
        ordered = sorted(regs, key=lambda r: r["address"])
        groups = [[ordered[0]]]
        for reg in ordered[1:]:
            prev = groups[-1][-1]
            prev_end = prev["address"] + prev["length"]
            span_from_start = (reg["address"] + reg["length"]) - groups[-1][0]["address"]
            if reg["address"] - prev_end <= max_gap and span_from_start <= 125:
                groups[-1].append(reg)
            else:
                groups.append([reg])
        return groups

    def _read_group(self, regs: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not regs:
            return {}
        result: Dict[str, Any] = {}
        for group in self._group_contiguous(regs):
            start = group[0]["address"]
            end = max(r["address"] + r["length"] - 1 for r in group)
            raw = self._read_holding_block(start, end - start + 1)

            ordered_raw: List[int] = []
            for reg in group:
                idx = reg["address"] - start
                ordered_raw.extend(raw[idx: idx + reg["length"]])

            result.update(self.parse(ordered_raw, group))
        return result

    # =========================================================
    # ================= PARSER ================================
    # =========================================================

    @staticmethod
    def _decode_ascii(registers: List[int]) -> str:
        raw_bytes = b"".join((r & 0xFFFF).to_bytes(2, "big") for r in registers)
        return raw_bytes.decode("ascii", errors="ignore").replace("\x00", "").strip()

    @staticmethod
    def _encode_ascii(text: str, num_registers: int) -> List[int]:
        raw = text.encode("ascii", errors="ignore")[: num_registers * 2]
        raw = raw.ljust(num_registers * 2, b"\x00")
        return [int.from_bytes(raw[i: i + 2], "big") for i in range(0, len(raw), 2)]

    def _convert(self, registers: List[int], data_type: str):
        if not registers:
            return None
        if data_type == "uint16":
            return registers[0] & 0xFFFF
        if data_type == "sint16":
            v = registers[0] & 0xFFFF
            return v - 0x10000 if (v & 0x8000) else v
        if data_type == "uint32":
            return ((registers[0] & 0xFFFF) << 16) | (registers[1] & 0xFFFF)
        if data_type == "sint32":
            v = ((registers[0] & 0xFFFF) << 16) | (registers[1] & 0xFFFF)
            return v - 0x100000000 if (v & 0x80000000) else v
        if data_type == "string":
            return self._decode_ascii(registers)
        return None

    def parse(self, raw_data: Any, reg_list: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        if reg_list is None:
            return {}
        result: Dict[str, Any] = {}
        offset = 0
        for reg in reg_list:
            length = reg["length"]
            chunk = raw_data[offset: offset + length]
            value = self._convert(chunk, reg["type"])
            if value is not None and reg.get("scale") is not None and isinstance(value, (int, float)):
                value = value * reg["scale"]
            result[reg["name"]] = value
            offset += length
        return result

    # =========================================================
    # ================= READ METHODS ==========================
    # =========================================================

    def read_info(self) -> Dict[str, Any]:
        try:
            parsed = self._read_group(self.register_map()["info"])
            model_name = (parsed.get("model_name") or "").strip() or self.model
            fw_ver = (parsed.get("main_cpu_version") or "").strip() or "1.0"
            return {
                "brand": "Renac",
                "model": model_name,
                "type_code": parsed.get("type_code", 0x32),
                "serial_number": parsed.get("serial_number", ""),
                "manufacturer": parsed.get("manufacturer", "Renac Power"),
                "protocol_version": parsed.get("protocol_version"),
                "firmware_version": fw_ver,
                "slave_cpu_version": parsed.get("slave_cpu_version", ""),
                "hmi_version": parsed.get("hmi_version", ""),
                "capacity_kw": RATED_POWER_KW,
                "mppt_count": MPPT_COUNT,
                "phase_count": 3,
                "strings_per_mppt": 1,
                "string_count": MPPT_COUNT,
                "rate_dc_kwp": RATED_DC_KWP,
                "rate_ac_kw": RATED_POWER_KW,
                "is_active": True,
                "slave_id": self.slave_id,
                "usage_start_at": datetime.now().isoformat(),
                "usage_end_at": None,
                "replaced_by_id": None,
            }
        except Exception as e:
            logger.warning(f"[RenacNAC80K] read_info failed for slave {self.slave_id}: {e}")
            return {
                "brand": "Renac",
                "model": self.model,
                "serial_number": "",
                "capacity_kw": RATED_POWER_KW,
                "mppt_count": MPPT_COUNT,
                "firmware_version": "1.0",
                "phase_count": 3,
                "strings_per_mppt": 1,
                "string_count": MPPT_COUNT,
                "rate_dc_kwp": RATED_DC_KWP,
                "rate_ac_kw": RATED_POWER_KW,
                "is_active": False,
                "slave_id": self.slave_id,
                "usage_start_at": datetime.now().isoformat(),
                "usage_end_at": None,
                "replaced_by_id": None,
            }

    def read_ac(self) -> Dict[str, Any]:
        ac = self._read_group(self.register_map()["ac"])
        p_w = ac.get("p_inv_w") or 0.0
        q_var = ac.get("q_inv_var") or 0.0
        s_va = math.hypot(p_w, q_var)
        ac["pf"] = round(max(-1.0, min(1.0, p_w / s_va)), 3) if s_va > 0 else 0.0
        return ac

    def read_dc(self) -> Dict[str, Any]:
        dc = self._read_group(self.register_map()["dc"])
        total_p_dc = 0.0
        for i in range(1, MPPT_COUNT + 1):
            p_i = dc.get(f"mppt_{i}_power")
            if p_i is None:
                v_i = dc.get(f"mppt_{i}_voltage") or 0.0
                c_i = dc.get(f"mppt_{i}_current") or 0.0
                p_i = v_i * c_i
            total_p_dc += float(p_i)
        dc["p_dc_w"] = total_p_dc
        return dc

    def read_string(self) -> Dict[str, Any]:
        return self._read_group(self.register_map()["string"])

    def read_stat(self) -> Dict[str, Any]:
        stat = self._read_group(self.register_map()["stat"])
        # Tài liệu quy định nhiệt độ <= -100°C nghĩa là cảm biến không hiển thị
        temp_c = stat.get("temp_c")
        if temp_c is not None and temp_c <= -100.0:
            amb = stat.get("ambient_temp_c")
            stat["temp_c"] = amb if (amb is not None and amb > -100.0) else None
        return stat

    def read_states_and_faults(self) -> Dict[str, Any]:
        state_regs = self._read_holding_block(10500, 1)
        state_id = state_regs[0] & 0xFFFF

        fault_regs = self._read_holding_block(10700, 16)
        fault_tables: Dict[str, int] = {}
        first_nonzero = 0
        for idx in range(8):
            val = ((fault_regs[idx * 2] & 0xFFFF) << 16) | (fault_regs[idx * 2 + 1] & 0xFFFF)
            fault_tables[f"fault_table_{idx + 1}"] = val
            if val != 0 and first_nonzero == 0:
                first_nonzero = val

        return {
            "state_id": state_id,
            "fault_code": first_nonzero,
            **fault_tables,
        }

    def read_all(self) -> Dict[str, Any]:
        data: Dict[str, Any] = {}
        data.update(self.read_info())
        data.update(self.read_ac())
        data.update(self.read_dc())
        data.update(self.read_string())

        for reader in (self.read_stat, self.read_states_and_faults):
            try:
                data.update(reader())
            except Exception as e:
                logger.debug(f"[RenacNAC80K] Optional read failed: {e}")

        return data

    # =========================================================
    # ================= CONTROL & SETTINGS ====================
    # =========================================================

    def enable_power_limit(self, enable: bool) -> bool:
        val = 1 if enable else 0
        return self._write_single(40600, val, f"Enable power limit {enable}")

    def write_power_limit_percent(self, percent: float) -> bool:
        pct_clamped = int(round(max(1.0, min(100.0, float(percent)))))
        self.enable_power_limit(True)
        return self._write_single(40601, pct_clamped, f"Write power limit {pct_clamped}%")

    def write_power_limit_kw(self, kw: float) -> bool:
        percent = (float(kw) / RATED_POWER_KW) * 100.0
        return self.write_power_limit_percent(percent)

    def startup(self) -> bool:
        """Khởi động biến tần từ xa (ghi 1 vào thanh ghi 30005)."""
        return self._write_single(30005, 1, "Startup Renac NAC80K")

    def shutdown(self) -> bool:
        """Tắt biến tần từ xa (ghi 2 vào thanh ghi 30005)."""
        return self._write_single(30005, 2, "Shutdown Renac NAC80K")

    def sync_rtc(self, dt: Optional[datetime] = None) -> bool:
        """Đồng bộ đồng hồ RTC theo định dạng 'YYYYMMDDHHMMSS' tại 50058 (7 thanh ghi)."""
        target = dt or datetime.now()
        rtc_str = target.strftime("%Y%m%d%H%M%S")
        regs = self._encode_ascii(rtc_str, 7)
        return self._write_multiple(50058, regs, f"Sync RTC {rtc_str}")

    def read_rtc(self) -> Optional[datetime]:
        try:
            regs = self._read_holding_block(50058, 7)
            rtc_str = self._decode_ascii(regs)
            return datetime.strptime(rtc_str[:14], "%Y%m%d%H%M%S")
        except Exception as e:
            logger.warning(f"[RenacNAC80K] read_rtc failed: {e}")
            return None

    def set_power_factor(self, pf: float) -> bool:
        """Cài đặt hệ số công suất cosphi Mode 1 (40800=1, 40801=pf*100, dải -0.8..0.8)."""
        pf_clamped = max(-0.8, min(0.8, float(pf)))
        raw_val = int(round(pf_clamped * 100))
        if raw_val < 0:
            raw_val = (1 << 16) + raw_val
        self._write_single(40800, 1, "Set reactive mode 1 (cosphi)")
        return self._write_single(40801, raw_val, f"Set power factor {pf_clamped}")

    def read_power_factor(self) -> Optional[float]:
        try:
            regs = self._read_holding_block(40801, 1)
            return round(self._convert(regs, "sint16") * 0.01, 3)
        except Exception:
            return None

    def set_reactive_power_percent(self, percent: float) -> bool:
        """Cài đặt công suất phản kháng Mode 2 theo %Pn (40800=2, 40802=percent*100, dải -50..50%)."""
        pct_clamped = max(-50.0, min(50.0, float(percent)))
        raw_val = int(round(pct_clamped * 100))
        if raw_val < 0:
            raw_val = (1 << 16) + raw_val
        self._write_single(40800, 2, "Set reactive mode 2 (Q %Pn)")
        return self._write_single(40802, raw_val, f"Set reactive power {pct_clamped}%")

    def set_reactive_power_kvar(self, kvar: float) -> bool:
        percent = (float(kvar) / RATED_POWER_KW) * 100.0
        return self.set_reactive_power_percent(percent)

    def read_power_limit(self) -> Dict[str, Any]:
        try:
            regs = self._read_holding_block(40600, 2)
            enabled = (regs[0] & 0xFFFF) == 1
            percent = float(regs[1] & 0xFFFF)
            return {
                "enabled": enabled,
                "percent": percent,
                "kw": round((percent / 100.0) * RATED_POWER_KW, 2),
            }
        except Exception:
            return {}

    def read_reactive_power(self) -> Dict[str, Any]:
        try:
            regs = self._read_holding_block(40800, 3)
            mode = regs[0] & 0xFFFF
            cosphi = round(self._convert([regs[1]], "sint16") * 0.01, 3)
            q_pct = round(self._convert([regs[2]], "sint16") * 0.01, 2)
            return {
                "mode": mode,
                "power_factor": cosphi,
                "reactive_power_percent": q_pct,
                "reactive_power_kvar": round((q_pct / 100.0) * RATED_POWER_KW, 2),
            }
        except Exception:
            return {}

    def read_operation_state(self) -> Dict[str, Any]:
        try:
            regs = self._read_holding_block(10500, 1)
            return {"state_id": regs[0] & 0xFFFF}
        except Exception:
            return {}

    def get_supported_settings(self) -> List[str]:
        return [
            "power_limit_kw",
            "power_limit_percent",
            "startup",
            "shutdown",
            "sync_rtc",
            "power_factor",
            "reactive_power_kvar",
            "reactive_power_percent",
        ]


RenacNAC80K = Renacnac80k
