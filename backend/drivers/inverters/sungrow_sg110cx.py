from typing import Dict, Any, Optional, List
from datetime import datetime

from backend.drivers.inverters.base import BaseDriver


class Sungrowsg110cx(BaseDriver):
    def __init__(self, transport, slave_id: int):
        self.transport = transport
        self.slave_id = slave_id

    # =========================================================
    # ================= REGISTER MAP ==========================
    # =========================================================

    def register_map(self) -> Dict[str, Any]:
        return {
            "info": [
                {"name": "serial_number", "address": 4989, "length": 10, "type": "string", "scale": None},
                {"name": "type_code", "address": 4999, "length": 1, "type": "uint16", "scale": None},
                {"name": "rated_power", "address": 5000, "length": 1, "type": "uint16", "scale": 0.1},
            ],
            "ac": [
                {"name": "v_a", "address": 5018, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "v_b", "address": 5019, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "v_c", "address": 5020, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "i_a", "address": 5021, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "i_b", "address": 5022, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "i_c", "address": 5023, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "p_inv_w", "address": 5030, "length": 2, "type": "uint32", "scale": 1},
                {"name": "q_inv_var", "address": 5032, "length": 2, "type": "sint32", "scale": 1},
                {"name": "pf", "address": 5034, "length": 1, "type": "sint16", "scale": 0.001},
                {"name": "grid_hz", "address": 5147, "length": 1, "type": "uint16", "scale": 0.01},
            ],
            "dc": [
                {"name": "p_dc_w", "address": 5016, "length": 2, "type": "uint32", "scale": 1},
                {"name": "mppt_1_voltage", "address": 5010, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_1_current", "address": 5011, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_2_voltage", "address": 5012, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_2_current", "address": 5013, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_3_voltage", "address": 5014, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_3_current", "address": 5015, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_4_voltage", "address": 5114, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_4_current", "address": 5115, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_5_voltage", "address": 5116, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_5_current", "address": 5117, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_6_voltage", "address": 5118, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_6_current", "address": 5119, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_7_voltage", "address": 5120, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_7_current", "address": 5121, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_8_voltage", "address": 5122, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_8_current", "address": 5123, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_9_voltage", "address": 5129, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_9_current", "address": 5130, "length": 1, "type": "uint16", "scale": 0.1},
            ],
            "string": [
                {
                    "name": f"string_{i}_current",
                    "address": 7011 + i,
                    "length": 1,
                    "type": "uint16",
                    "scale": 0.01,
                }
                for i in range(1, 19)
            ],
            "stat": [
                {"name": "temp_c", "address": 5007, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "e_daily", "address": 5002, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "e_total", "address": 5143, "length": 2, "type": "uint32", "scale": 0.1},
                {"name": "ir", "address": 5070, "length": 1, "type": "uint16", "scale": 1.0},
            ],
            "control": [
                {"name": "enable_power_limit", "address": 5006, "length": 1, "type": "uint16", "scale": None},
                {"name": "power_limit_percent", "address": 5007, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "power_limit_kw", "address": 5038, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "start_stop_reset", "address": 5005, "length": 1, "type": "uint16", "scale": None},
                {"name": "rtc_year", "address": 4999, "length": 1, "type": "uint16", "scale": None},
                {"name": "rtc_month", "address": 5000, "length": 1, "type": "uint16", "scale": None},
                {"name": "rtc_day", "address": 5001, "length": 1, "type": "uint16", "scale": None},
                {"name": "rtc_hour", "address": 5002, "length": 1, "type": "uint16", "scale": None},
                {"name": "rtc_minute", "address": 5003, "length": 1, "type": "uint16", "scale": None},
                {"name": "rtc_second", "address": 5004, "length": 1, "type": "uint16", "scale": None},
                {"name": "export_limit_switch", "address": 5009, "length": 1, "type": "uint16", "scale": None},
                {"name": "export_limit_value", "address": 5010, "length": 1, "type": "uint16", "scale": 1.0},
                {"name": "power_factor_setting", "address": 5018, "length": 1, "type": "sint16", "scale": 0.001},
                {"name": "reactive_mode_switch", "address": 5035, "length": 1, "type": "uint16", "scale": None},
                {"name": "reactive_power_percent", "address": 5036, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "pid_recovery_switch", "address": 5040, "length": 1, "type": "uint16", "scale": None},
            ],
        }

    # =========================================================
    # ================= LOW LEVEL READ ========================
    # =========================================================

    def _read_input(self, start: int, length: int):
        response = self.transport.read_input_registers(
            address=start,
            count=length,
            slave=self.slave_id,
        )
        if response.isError():
            raise Exception(f"Modbus read_input_registers error at {start}")
        return response.registers

    def _read_holding(self, start: int, length: int):
        response = self.transport.read_holding_registers(
            address=start,
            count=length,
            slave=self.slave_id,
        )
        if response.isError():
            raise Exception(f"Modbus read_holding_registers error at {start}")
        return response.registers

    def _read_block(self, start: int, length: int):
        return self._read_input(start, length)

    def _group_contiguous(self, regs: list[dict]) -> list[list[dict]]:
        if not regs:
            return []

        ordered_regs = sorted(regs, key=lambda reg: reg["address"])
        groups = [[ordered_regs[0]]]

        for reg in ordered_regs[1:]:
            previous = groups[-1][-1]
            previous_end = previous["address"] + previous["length"]
            if reg["address"] == previous_end:
                groups[-1].append(reg)
            else:
                groups.append([reg])

        return groups

    def _read_group(self, regs: list[dict], read_kind: str = "input") -> Dict[str, Any]:
        if not regs:
            return {}

        result = {}
        reader = self._read_input if read_kind == "input" else self._read_holding

        for group in self._group_contiguous(regs):
            start = group[0]["address"]
            end = max(reg["address"] + reg["length"] - 1 for reg in group)
            raw = reader(start, end - start + 1)

            ordered = []
            for reg in group:
                idx = reg["address"] - start
                ordered.extend(raw[idx: idx + reg["length"]])

            result.update(self.parse(ordered, group))

        return result

    # =========================================================
    # ================= PARSER ================================
    # =========================================================

    def _convert(self, registers, data_type):
        if not registers:
            return None

        if data_type == "uint16":
            return registers[0] & 0xFFFF

        if data_type == "sint16":
            v = registers[0] & 0xFFFF
            if v & 0x8000:
                v -= 0x10000
            return v

        # Sungrow word order: low word first
        if data_type == "uint32":
            if len(registers) < 2:
                return None
            low = registers[0]
            high = registers[1]
            return ((high & 0xFFFF) << 16) | (low & 0xFFFF)

        if data_type == "sint32":
            if len(registers) < 2:
                return None
            low = registers[0]
            high = registers[1]
            v = ((high & 0xFFFF) << 16) | (low & 0xFFFF)
            if v & 0x80000000:
                v -= 0x100000000
            return v

        if data_type == "string":
            raw_bytes = bytearray()
            for reg in registers:
                high = (reg >> 8) & 0xFF
                low = reg & 0xFF
                raw_bytes.append(high)
                raw_bytes.append(low)
            return raw_bytes.decode("utf-8", errors="ignore").rstrip("\x00").strip()

        return None

    def parse(self, raw_block: Dict[str, Any], reg_list: list = None) -> Dict[str, Any]:
        if reg_list is None:
            return {}

        result = {}
        offset = 0

        for reg in reg_list:
            length = reg["length"]
            raw = raw_block[offset: offset + length]
            value = self._convert(raw, reg["type"])

            if value is not None and reg["scale"] is not None:
                value *= reg["scale"]

            result[reg["name"]] = value
            offset += length

        return result

    # =========================================================
    # ================= READ GROUPS ===========================
    # =========================================================

    def read_info(self) -> Dict[str, Any]:
        from datetime import datetime

        try:
            parsed = self._read_group(self.register_map()["info"])
            rated_kw = parsed.get("rated_power", 110.0) or 110.0

            return {
                "brand": "Sungrow",
                "model": "SG110CX",
                "serial_number": parsed.get("serial_number", ""),
                "type_code": parsed.get("type_code"),
                "capacity_kw": rated_kw,
                "mppt_count": 9,
                "firmware_version": "1.0",
                "phase_count": 3,
                "strings_per_mppt": 2,
                "string_count": 18,
                "rate_dc_kwp": rated_kw,
                "rate_ac_kw": rated_kw,
                "is_active": True,
                "slave_id": self.slave_id,
                "usage_start_at": datetime.now().isoformat(),
                "usage_end_at": None,
                "replaced_by_id": None,
            }
        except Exception:
            return {
                "brand": "Sungrow",
                "model": "SG110CX",
                "serial_number": "",
                "capacity_kw": 110.0,
                "mppt_count": 9,
                "firmware_version": "1.0",
                "phase_count": 3,
                "strings_per_mppt": 2,
                "string_count": 18,
                "rate_dc_kwp": 110.0,
                "rate_ac_kw": 110.0,
                "is_active": False,
                "slave_id": self.slave_id,
                "usage_start_at": datetime.now().isoformat(),
                "usage_end_at": None,
                "replaced_by_id": None,
            }

    def read_ac(self) -> Dict[str, Any]:
        return self._read_group(self.register_map()["ac"])

    def read_dc(self) -> Dict[str, Any]:
        return self._read_group(self.register_map()["dc"])

    def read_string(self) -> Dict[str, Any]:
        return self._read_group(self.register_map()["string"])

    def read_stat(self) -> Dict[str, Any]:
        regs = self.register_map().get("stat", [])
        return self._read_group(regs) if regs else {}

    def read_power(self) -> int:
        """AC inverter power in watts (input `p_inv_w`, address 5030; same as register_map ac)."""
        regs = self._read_input(5030, 2)
        value = self._convert(regs, "uint32")
        if value is None:
            raise Exception("read_power: invalid register data")
        return int(value)

    # =========================================================
    # ================= FAULTS & STATES =======================
    # =========================================================

    def read_states_and_faults(self) -> Dict[str, Any]:
        state_id = 0
        fault_code = 0

        res_state = self.transport.read_input_registers(
            address=5037,
            count=1,
            slave=self.slave_id,
        )
        if not res_state.isError():
            state_id = res_state.registers[0]

        res_fault = self.transport.read_input_registers(
            address=5044,
            count=1,
            slave=self.slave_id,
        )
        if not res_fault.isError():
            fault_code = res_fault.registers[0]

        # Tắt thông báo lỗi PV bất thường của Sungrow, báo là bình thường
        try:
            from backend.services.fault_mappings import is_sungrow_pv_abnormal_fault
            if is_sungrow_pv_abnormal_fault(fault_code):
                fault_code = 0
                if state_id in (0x9100, 0x5500):
                    state_id = 0
        except Exception:
            pass

        return {
            "state_id": state_id,
            "fault_code": fault_code,
        }

    # =========================================================
    # ================= READ ALL ==============================
    # =========================================================

    def read_all(self) -> Dict[str, Any]:
        data = {}

        data.update(self.read_info())
        data.update(self.read_ac())

        dc = self.read_dc()
        strings = self.read_string()

        data.update(dc)
        data.update(strings)

        try:
            data.update(self.read_stat())
        except Exception:
            pass

        try:
            data.update(self.read_states_and_faults())
        except Exception:
            pass

        return data

    # =========================================================
    # ================= CONTROL & SETTINGS ====================
    # =========================================================
    # GHI CHÚ QUY TẮC ĐỊA CHỈ SUNGROW (ĐÃ XÁC THỰC TRÊN BIẾN TẦN THỰC TẾ):
    # Tài liệu gốc Sungrow quy định: "Visit all registers by subtracting 1 from the register address"
    # Wire Address (địa chỉ gửi qua pymodbus) = Doc Address (địa chỉ in trong tài liệu) - 1.

    @staticmethod
    def _ensure_write_ok(response, action: str) -> bool:
        if response is None:
            raise Exception(f"{action} returned no response")
        if hasattr(response, "isError") and response.isError():
            raise Exception(f"{action} failed: {response}")
        return True

    # 1. Giới hạn công suất P (Bảo toàn 100% logic cũ)
    def enable_power_limit(self, enable: bool) -> bool:
        """Bật/tắt giới hạn công suất. Wire 5006 = Doc 5007 (0xAA: On, 0x55: Off)."""
        response = self.transport.write_register(
            address=5006,
            value=0xAA if enable else 0x55,
            slave=self.slave_id,
        )
        return self._ensure_write_ok(response, f"Enable power limit={enable}")

    def write_power_limit_kw(self, kw: float) -> bool:
        """Cài đặt công suất giới hạn theo kW. Wire 5038 = Doc 5039 (scale 10 = 0.1 kW)."""
        response = self.transport.write_register(
            address=5038,
            value=int(round(kw * 10)),
            slave=self.slave_id,
        )
        return self._ensure_write_ok(response, f"Write kW limit {kw}")

    def write_power_limit_percent(self, percent: float) -> bool:
        """Cài đặt % công suất giới hạn. Wire 5007 = Doc 5008 (scale 10 = 0.1%)."""
        response = self.transport.write_register(
            address=5007,
            value=int(round(percent * 10)),
            slave=self.slave_id,
        )
        return self._ensure_write_ok(response, f"Write percent limit {percent}")

    def set_power_kw(self, kw: float) -> bool:
        """Alias tương thích ControlService."""
        return self.write_power_limit_kw(kw)

    def set_power_percent(self, percent: float) -> bool:
        """Alias tương thích ControlService."""
        return self.write_power_limit_percent(percent)

    # 2. Vận hành On/Off/Reset
    def startup(self) -> bool:
        """Khởi động biến tần Sungrow. Wire 5005 = Doc 5006 (0xCF: Start)."""
        response = self.transport.write_register(
            address=5005,
            value=0x00CF,
            slave=self.slave_id,
        )
        return self._ensure_write_ok(response, "Startup Sungrow inverter")

    def shutdown(self) -> bool:
        """Tắt biến tần Sungrow. Wire 5005 = Doc 5006 (0xCE: Stop)."""
        response = self.transport.write_register(
            address=5005,
            value=0x00CE,
            slave=self.slave_id,
        )
        return self._ensure_write_ok(response, "Shutdown Sungrow inverter")

    def restart(self) -> bool:
        """Khởi động lại (Reset) biến tần Sungrow. Wire 5005 = Doc 5006 (0xBB: Reset)."""
        response = self.transport.write_register(
            address=5005,
            value=0x00BB,
            slave=self.slave_id,
        )
        return self._ensure_write_ok(response, "Restart/Reset Sungrow inverter")

    # 3. Đồng bộ thời gian RTC
    def sync_rtc(self, dt: Optional[datetime] = None) -> bool:
        """Đồng bộ thời gian RTC: Wire 4999-5004 = Doc 5000-5005 (Y, M, D, H, M, S)."""
        now = dt or datetime.now()
        values = [now.year, now.month, now.day, now.hour, now.minute, now.second]
        response = self.transport.write_multiple_registers(
            address=4999,
            values=values,
            slave=self.slave_id,
        )
        return self._ensure_write_ok(response, f"Sync RTC {now}")

    def read_rtc(self) -> Optional[datetime]:
        """Đọc thời gian RTC hiện tại: Wire 4999 count 6."""
        try:
            res = self.transport.read_holding_registers(address=4999, count=6, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                y, m, d, h, mi, s = res.registers
                return datetime(year=y, month=m, day=d, hour=h, minute=mi, second=s)
        except Exception:
            pass
        return None

    # 4. Điều độ Công suất phản kháng & PF
    def set_power_factor(self, pf: float) -> bool:
        """Cài đặt PF: Bật Wire 5035 = 0xA1 (Doc 5036), ghi Wire 5018 = Doc 5019 (scale 1000)."""
        m_res = self.transport.write_register(address=5035, value=0x00A1, slave=self.slave_id)
        self._ensure_write_ok(m_res, "Enable PF mode (Wire 5035=0xA1)")
        raw_val = int(round(pf * 1000))
        if raw_val < 0:
            raw_val = raw_val & 0xFFFF
        p_res = self.transport.write_register(address=5018, value=raw_val, slave=self.slave_id)
        return self._ensure_write_ok(p_res, f"Set PF {pf}")

    def set_reactive_power_percent(self, percent: float) -> bool:
        """Cài đặt Q %: Bật Wire 5035 = 0xA2 (Doc 5036), ghi Wire 5036 = Doc 5037 (scale 10 = 0.1%)."""
        m_res = self.transport.write_register(address=5035, value=0x00A2, slave=self.slave_id)
        self._ensure_write_ok(m_res, "Enable Q% mode (Wire 5035=0xA2)")
        raw_val = int(round(percent * 10))
        if raw_val < 0:
            raw_val = raw_val & 0xFFFF
        q_res = self.transport.write_register(address=5036, value=raw_val, slave=self.slave_id)
        return self._ensure_write_ok(q_res, f"Set Q% {percent}%")

    # 5. Bám tải phát lưới (Export power limit)
    def set_export_limit(self, enabled: bool, limit_kw: float = 0.0, **kwargs) -> bool:
        """Cài đặt bám tải: Wire 5009 (Doc 5010 switch: 0xAA/0x55), Wire 5010 (Doc 5011 limit value)."""
        sw = 0xAA if enabled else 0x55
        res_sw = self.transport.write_register(address=5009, value=sw, slave=self.slave_id)
        self._ensure_write_ok(res_sw, f"Set export limit switch={enabled}")
        if enabled and limit_kw > 0:
            val = int(round(limit_kw))
            res_val = self.transport.write_register(address=5010, value=val, slave=self.slave_id)
            self._ensure_write_ok(res_val, f"Set export limit value {limit_kw}kW")
        return True

    # 6. Phục hồi PID
    def set_pid_recovery(self, enable: bool) -> bool:
        """Bật/tắt PID Recovery: Wire 5040 = Doc 5041 (0xAA: On, 0x55: Off)."""
        val = 0xAA if enable else 0x55
        res = self.transport.write_register(address=5040, value=val, slave=self.slave_id)
        return self._ensure_write_ok(res, f"Set PID recovery={enable}")

    # =========================================================
    # ============ CÁC HÀM ĐỌC THÔNG SỐ CÀI ĐẶT (READ SETTINGS) ==
    # =========================================================

    def read_power_limit(self) -> Dict[str, Any]:
        """Đọc cài đặt giới hạn công suất: Wire 5006 (Switch), 5007 (Percent), 5038 (kW)."""
        result = {"enabled": False, "percent": 0.0, "kw": 0.0}
        try:
            res = self.transport.read_holding_registers(address=5006, count=2, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                sw_raw, pct_raw = res.registers[0], res.registers[1]
                result["enabled"] = (sw_raw == 0x00AA)
                result["percent"] = round(pct_raw / 10.0, 1)
            res_kw = self.transport.read_holding_registers(address=5038, count=1, slave=self.slave_id)
            if res_kw and not (hasattr(res_kw, "isError") and res_kw.isError()):
                result["kw"] = round(res_kw.registers[0] / 10.0, 1)
        except Exception:
            pass
        return result

    def read_power_factor(self) -> Optional[float]:
        """Đọc cài đặt hệ số công suất: Wire 5018 (scale 1000)."""
        try:
            res = self.transport.read_holding_registers(address=5018, count=1, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                val = res.registers[0]
                if val > 32767:
                    val -= 65536
                return round(val / 1000.0, 3)
        except Exception:
            pass
        return None

    def read_reactive_power(self) -> Dict[str, Any]:
        """Đọc cài đặt công suất phản kháng: Wire 5035 (mode), 5036 (percent)."""
        mode_names = {0x00A1: "power_factor", 0x00A2: "reactive_percent", 0x00A3: "reactive_kvar", 0x0055: "disabled"}
        result = {"mode": "disabled", "percent": 0.0, "raw_mode": 0}
        try:
            res = self.transport.read_holding_registers(address=5035, count=2, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                raw_m, raw_v = res.registers[0], res.registers[1]
                if raw_v > 32767:
                    raw_v -= 65536
                result["raw_mode"] = raw_m
                result["mode"] = mode_names.get(raw_m, f"unknown_0x{raw_m:04X}")
                result["percent"] = round(raw_v / 10.0, 1)
        except Exception:
            pass
        return result

    def read_export_limit(self) -> Dict[str, Any]:
        """Đọc cài đặt bám tải phát lưới: Wire 5009 (switch), 5010 (kW)."""
        result = {"enabled": False, "limit_kw": 0.0}
        try:
            res = self.transport.read_holding_registers(address=5009, count=2, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                sw, val = res.registers[0], res.registers[1]
                result["enabled"] = (sw == 0x00AA)
                result["limit_kw"] = float(val)
        except Exception:
            pass
        return result

    def read_pid_recovery(self) -> Dict[str, Any]:
        """Đọc trạng thái phục hồi PID: Wire 5040 (0xAA: On, 0x55: Off)."""
        result = {"enabled": False, "raw": 0}
        try:
            res = self.transport.read_holding_registers(address=5040, count=1, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                val = res.registers[0]
                result["raw"] = val
                result["enabled"] = (val == 0x00AA)
        except Exception:
            pass
        return result

    def read_operation_state(self) -> Dict[str, Any]:
        """Đọc trạng thái vận hành On/Off: Wire 5005 (0xCF: Start, 0xCE: Stop)."""
        result = {"state": "UNKNOWN", "raw": 0}
        try:
            res = self.transport.read_holding_registers(address=5005, count=1, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                val = res.registers[0]
                result["raw"] = val
                if val == 0x00CF:
                    result["state"] = "RUNNING"
                elif val == 0x00CE:
                    result["state"] = "STOPPED"
                elif val == 0x00BB:
                    result["state"] = "RESETTING"
        except Exception:
            pass
        return result

    def get_supported_settings(self) -> list:
        return [
            "power_limit", "power_limit_kw", "power_limit_percent", "startup", "shutdown", "restart",
            "sync_rtc", "rtc", "power_factor", "reactive_power", "export_limit", "pid_recovery", "operation_state"
        ]


# Alias hỗ trợ quy chuẩn viết hoa
SungrowSG110CX = Sungrowsg110cx
