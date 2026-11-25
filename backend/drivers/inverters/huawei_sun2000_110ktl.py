# drivers/huawei_sun2000_110ktl.py

from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
from backend.drivers.inverters.base import BaseDriver

class Huaweisun2000110ktl(BaseDriver):
    default_model = "SUN2000-110KTL"
    default_kw = 110.0
    default_mppt = 10
    default_strings = 20
    default_strings_per_mppt = 2

    def __init__(self, transport, slave_id=1):
        self.transport = transport
        self.slave_id = slave_id

    # =========================================================
    # ================= REGISTER MAP ==========================
    # =========================================================

    def register_map(self) -> Dict[str, Any]:

        return {

            "info": [
                {"name": "model_name", "address": 30000, "length": 15, "type": "string", "scale": None},
                {"name": "serial_number", "address": 30015, "length": 10, "type": "string", "scale": None},
                {"name": "type_code", "address": 30070, "length": 1, "type": "uint16", "scale": None},
                {"name": "string_count", "address": 30071, "length": 1, "type": "uint16", "scale": None},
                {"name": "mppt_count", "address": 30072, "length": 1, "type": "uint16", "scale": None},
                {"name": "rate_dc_kwp", "address": 30073, "length": 2, "type": "uint32", "scale": 0.001},
                {"name": "rate_ac_kw", "address": 30075, "length": 2, "type": "uint32", "scale": 0.001},
            ],

            "ac": [
                {"name": "v_a", "address": 32069, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "v_b", "address": 32070, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "v_c", "address": 32071, "length": 1, "type": "uint16", "scale": 0.1},

                {"name": "i_a", "address": 32072, "length": 2, "type": "sint32", "scale": 0.001},    
                {"name": "i_b", "address": 32074, "length": 2, "type": "sint32", "scale": 0.001},
                {"name": "i_c", "address": 32076, "length": 2, "type": "sint32", "scale": 0.001},

                {"name": "p_inv_w", "address": 32080, "length": 2, "type": "sint32", "scale": 1},
                {"name": "q_inv_var", "address": 32082, "length": 2, "type": "sint32", "scale": 1},
                {"name": "pf", "address": 32084, "length": 1, "type": "sint16", "scale": 0.001},
                {"name": "grid_hz", "address": 32085, "length": 1, "type": "uint16", "scale": 0.01},
            ],

            "dc": [
                {"name": "p_dc_w", "address": 32064, "length": 2, "type": "uint32", "scale": 1},

                {"name": "mppt_1_voltage", "address": 32016, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "mppt_2_voltage", "address": 32018, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "mppt_3_voltage", "address": 32020, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "mppt_4_voltage", "address": 32022, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "mppt_5_voltage", "address": 32024, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "mppt_6_voltage", "address": 32026, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "mppt_7_voltage", "address": 32028, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "mppt_8_voltage", "address": 32030, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "mppt_9_voltage", "address": 32032, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "mppt_10_voltage", "address": 32034, "length": 1, "type": "sint16", "scale": 0.1},
            ],

            "string": [
                {
                    "name": f"string_{i}_current",
                    "address": 32017 + (i - 1) * 2,
                    "length": 1,
                    "type": "sint16",
                    "scale": 0.01
                }
                for i in range(1, self.default_strings + 1)
            ],

            "stat": [
                # Nhiệt độ bộ tản nhiệt inverter (C)
                {"name": "temp_c",   "address": 32087, "length": 1, "type": "sint16", "scale": 0.1},
                # Điện trở cách điện PV (Ω)
                {"name": "ir",       "address": 32088, "length": 1, "type": "uint16", "scale": 1},
                # Sản lượng ngày (kWh)
                {"name": "e_daily",  "address": 32114, "length": 2, "type": "uint32", "scale": 0.01},
                # Sản lượng tổng (kWh)
                {"name": "e_total",  "address": 32106, "length": 2, "type": "uint32", "scale": 0.01},
            ],
            "control": [
                {"name": "p_set_kw", "address": 40120, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "p_set_percent", "address": 40125, "length": 1, "type": "uint16", "scale": 0.1},       
                {"name": "p_set_w", "address": 40126, "length": 2, "type": "uint32", "scale": 1},
                {"name": "power_factor", "address": 40122, "length": 1, "type": "sint16", "scale": 0.001},
                {"name": "q_over_s", "address": 40123, "length": 1, "type": "sint16", "scale": 0.001},
                {"name": "q_set_var", "address": 40129, "length": 2, "type": "sint32", "scale": 1},
                {"name": "startup", "address": 40200, "length": 1, "type": "uint16", "scale": None},
                {"name": "shutdown", "address": 40201, "length": 1, "type": "uint16", "scale": None},
                {"name": "system_time_utc", "address": 40000, "length": 2, "type": "uint32", "scale": None},
                {"name": "time_zone", "address": 43006, "length": 1, "type": "sint16", "scale": None},
                {"name": "failsafe_timeout", "address": 42019, "length": 2, "type": "uint32", "scale": None},
                {"name": "failsafe_power_kw", "address": 42405, "length": 2, "type": "sint32", "scale": 0.001},
                {"name": "active_power_control_mode", "address": 47415, "length": 1, "type": "uint16", "scale": None},
                {"name": "max_feed_grid_power_kw", "address": 47416, "length": 2, "type": "sint32", "scale": 0.001},
                {"name": "max_feed_grid_power_percent", "address": 47418, "length": 1, "type": "sint16", "scale": 0.1},
            ]

        }

    # =========================================================
    # ================= MODBUS READ ===========================
    # =========================================================

    def _read_block(self, start: int, length: int):

        response = self.transport.read_holding_registers(
            address=start,
            count=length,
            slave=self.slave_id
        )

        if response.isError():
            raise Exception("Modbus read error")

        return response.registers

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

        # Huawei word order: high word first

        if data_type == "uint32":
            high = registers[0]
            low = registers[1]
            return ((high & 0xFFFF) << 16) | (low & 0xFFFF)

        if data_type == "sint32":
            high = registers[0]
            low = registers[1]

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

            return raw_bytes.decode("utf-8", errors="ignore").split("\x00", 1)[0].strip()

        return None

    # =========================================================
    # ================= PARSE BLOCK ===========================
    # =========================================================

    def parse(self, raw_block: Dict[str, Any], reg_list: list = None) -> Dict[str, Any]:
        """ Implement base parsing compatibility. The original API takes block and list. """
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
        from backend.services.detect_service import build_huawei_info_from_parsed

        try:
            regs = self.register_map()["info"]

            start = min(r["address"] for r in regs)
            end = max(r["address"] + r["length"] - 1 for r in regs)

            raw = self._read_block(start, end - start + 1)

            ordered = []

            for r in regs:
                idx = r["address"] - start
                ordered.extend(raw[idx: idx + r["length"]])

            parsed = self.parse(ordered, regs)
            return build_huawei_info_from_parsed(
                parsed,
                slave_id=self.slave_id,
                default_model=self.default_model,
                default_kw=self.default_kw,
                default_mppt=self.default_mppt,
                default_strings=self.default_strings,
            )
        except Exception as e:
            return {
                "brand": "Huawei",
                "model": self.default_model,
                "type_code": None,
                "serial_number": "",
                "capacity_kw": self.default_kw,
                "mppt_count": self.default_mppt,
                "firmware_version": "1.0",
                "phase_count": 3,
                "strings_per_mppt": self.default_strings_per_mppt,
                "string_count": self.default_strings,
                "rate_dc_kwp": self.default_kw,
                "rate_ac_kw": self.default_kw,
                "is_active": False,
                "slave_id": self.slave_id,
                "usage_start_at": datetime.now().isoformat(),
                "usage_end_at": None,
                "replaced_by_id": None
            }

    def read_ac(self) -> Dict[str, Any]:

        regs = self.register_map()["ac"]

        start = min(r["address"] for r in regs)
        end = max(r["address"] + r["length"] - 1 for r in regs)

        raw = self._read_block(start, end - start + 1)

        ordered = []

        for r in regs:
            idx = r["address"] - start
            ordered.extend(raw[idx: idx + r["length"]])

        return self.parse(ordered, regs)

    def read_dc(self) -> Dict[str, Any]:

        regs = self.register_map()["dc"]

        start = min(r["address"] for r in regs)
        end = max(r["address"] + r["length"] - 1 for r in regs)

        raw = self._read_block(start, end - start + 1)

        ordered = []

        for r in regs:
            idx = r["address"] - start
            ordered.extend(raw[idx: idx + r["length"]])

        return self.parse(ordered, regs)

    def read_string(self) -> Dict[str, Any]:

        regs = self.register_map()["string"]

        start = regs[0]["address"]
        end = regs[-1]["address"]

        raw = self._read_block(start, end - start + 1)

        result = {}

        for r in regs:

            idx = r["address"] - start
            val = self._convert([raw[idx]], r["type"])

            if val is not None:
                val *= r["scale"]

            result[r["name"]] = val

        return result

    def read_stat(self) -> Dict[str, Any]:
        """Đọc thống kê vận hành: nhiệt độ, điện trở cách điện, sản lượng ngày và tổng."""
        regs  = self.register_map()["stat"]
        start = min(r["address"] for r in regs)
        end   = max(r["address"] + r["length"] - 1 for r in regs)
        raw   = self._read_block(start, end - start + 1)
        ordered = []
        for r in regs:
            idx = r["address"] - start
            ordered.extend(raw[idx: idx + r["length"]])
        return self.parse(ordered, regs)

    # =========================================================
    # ================= FAULTS & STATES =======================
    # =========================================================

    def read_states_and_faults(self) -> Dict[str, Any]:
        """
        Đọc trạng thái và lỗi thô từ inverter Huawei:
        - Thanh ghi 32089 (Device Status)
        - Thanh ghi 32008-32010 (Alarm Bitmasks 1, 2, 3)
        """
        ALARM_1_BITS = {
            0: 2001, 1: 2002, 2: 2011, 3: 2012, 4: 2013, 5: 2021, 6: 2031, 
            7: 2032, 8: 2033, 9: 2034, 10: 2035, 11: 2036, 12: 2037, 13: 2038, 
            14: 2039, 15: 2040
        }
        ALARM_2_BITS = {
            0: 2051, 1: 2061, 2: 2062, 3: 2063, 4: 2064, 5: 2065, 6: 2066, 
            7: 61440, 8: 2067, 9: 2068, 10: 2070, 11: 2071, 12: 2072, 13: 2075, 
            14: 2077, 15: 2080
        }
        ALARM_3_BITS = {
            0: 2081, 1: 2085, 2: 2014, 3: 2086, 4: 2069, 5: 2082, 6: 2015, 
            7: 2087, 8: 2088, 9: 2089, 10: 2090, 11: 2091, 12: 2092, 13: 2003, 
            14: 2093, 15: 2094
        }

        # 1. Đọc Device Status (32089)
        res_state = self.transport.read_holding_registers(
            address=32089,
            count=1,
            slave=self.slave_id
        )
        state_id = 0
        if not res_state.isError():
            state_id = res_state.registers[0]

        # 2. Đọc Alarms (32008 - 32010)
        res_fault = self.transport.read_holding_registers(
            address=32008,
            count=3,
            slave=self.slave_id
        )
        fault_code = 0
        active_faults = []
        if not res_fault.isError():
            alarm_1, alarm_2, alarm_3 = res_fault.registers
            
            # Quét Alarm 1
            for bit, alarm_id in ALARM_1_BITS.items():
                if (alarm_1 >> bit) & 1:
                    active_faults.append(alarm_id)
            
            # Quét Alarm 2
            for bit, alarm_id in ALARM_2_BITS.items():
                if (alarm_2 >> bit) & 1:
                    active_faults.append(alarm_id)
            
            # Quét Alarm 3
            for bit, alarm_id in ALARM_3_BITS.items():
                if (alarm_3 >> bit) & 1:
                    active_faults.append(alarm_id)
                    
            if active_faults:
                fault_code = active_faults[0]

        return {
            "state_id": state_id,
            "fault_code": fault_code,
            "active_faults": active_faults
        }


    # =========================================================
    # ================= READ ALL ==============================
    # =========================================================

    def read_all(self) -> Dict[str, Any]:
        import json
        data = {}

        data.update(self.read_info())
        data.update(self.read_ac())

        dc = self.read_dc()
        strings = self.read_string()

        data.update(dc)
        data.update(strings)

        # Đọc thống kê: nhiệt độ, IR, sản lượng ngày/tổng
        try:
            data.update(self.read_stat())
        except Exception:
            pass

        # calculate MPPT current
        spm = max(1, self.default_strings_per_mppt)
        for i in range(1, self.default_mppt + 1):
            vals = [strings.get(f"string_{(i - 1) * spm + j}_current") for j in range(1, spm + 1)]
            if all(v is not None for v in vals):
                data[f"mppt_{i}_current"] = sum(vals)

        # Đọc trạng thái và lỗi
        try:
            states_and_faults = self.read_states_and_faults()
            data.update(states_and_faults)
        except Exception:
            pass

        return data


    # =========================================================
    # ================= CONTROL ===============================
    # =========================================================

    def enable_power_limit(self, enable: bool) -> bool:
        # Huawei SUN2000 không có bit enable độc lập cho derating 40120/40125,
        # nhưng hỗ trợ bật/tắt bám tải qua thanh ghi 47415.
        return True

    def write_power_limit_kw(self, kw: float) -> bool:
        return self.set_power_kw(kw)

    def write_power_limit_percent(self, percent: float) -> bool:
        return self.set_power_percent(percent)

    @staticmethod
    def _ensure_write_ok(response, action: str) -> bool:
        if response is None:
            raise Exception(f"{action} returned no response")
        if hasattr(response, "isError") and response.isError():
            raise Exception(f"{action} failed: {response}")
        return True

    def set_power_percent(self, percent):

        addr = 40125

        value = int(percent * 10)

        response = self.transport.write_register(
            address=addr,
            value=value,
            slave=self.slave_id
        )

        return self._ensure_write_ok(response, f"Write percent limit {percent}")


    # --------------------------------
    # Set power limit by kW
    # --------------------------------
    def set_power_kw(self, kw):

        addr = 40120

        value = int(kw * 10)

        response = self.transport.write_register(
            address=addr,
            value=value,
            slave=self.slave_id
        )

        return self._ensure_write_ok(response, f"Write kW limit {kw}")


    # --------------------------------
    # Set power limit by W
    # --------------------------------
    def set_power_w(self, watt):

        addr = 40126

        watt = int(round(watt))

        high = (watt >> 16) & 0xFFFF
        low = watt & 0xFFFF

        # Thay vì viết thuần pymodbus, ta sử dụng method write_multiple_registers của communication ModbusTCP
        response = self.transport.write_multiple_registers(
            address=addr,
            values=[high, low],
            slave=self.slave_id
        )

        return self._ensure_write_ok(response, f"Write watt limit {watt}")

    # --------------------------------
    # Vận hành Bật / Tắt (Lifecycle)
    # --------------------------------
    def startup(self) -> bool:
        """Khởi động biến tần Huawei SUN2000 (ghi 0 vào 40200 WO)."""
        response = self.transport.write_register(address=40200, value=0, slave=self.slave_id)
        return self._ensure_write_ok(response, "Startup Huawei SUN2000")

    def shutdown(self) -> bool:
        """Tắt biến tần Huawei SUN2000 (ghi 0 vào 40201 WO)."""
        response = self.transport.write_register(address=40201, value=0, slave=self.slave_id)
        return self._ensure_write_ok(response, "Shutdown Huawei SUN2000")

    # --------------------------------
    # Đồng bộ thời gian RTC
    # --------------------------------
    def sync_rtc(self, dt: Optional[datetime] = None) -> bool:
        """Đồng bộ Epoch UTC seconds vào 40000 (U32, 2 words) và Timezone vào 43006 (min)."""
        now = dt or datetime.now(timezone.utc)
        epoch_sec = int(now.timestamp())
        high = (epoch_sec >> 16) & 0xFFFF
        low = epoch_sec & 0xFFFF
        res_time = self.transport.write_multiple_registers(address=40000, values=[high, low], slave=self.slave_id)
        self._ensure_write_ok(res_time, "Sync Epoch UTC time (40000)")
        
        # Múi giờ địa phương (phút so với UTC, ví dụ VN GMT+7 = +420)
        try:
            local_tz_offset = int((datetime.now() - datetime.utcnow()).total_seconds() / 60)
            if -720 <= local_tz_offset <= 840:
                raw_tz = local_tz_offset if local_tz_offset >= 0 else (local_tz_offset & 0xFFFF)
                self.transport.write_register(address=43006, value=raw_tz, slave=self.slave_id)
        except Exception:
            pass
        return True

    def read_rtc(self) -> Optional[datetime]:
        """Đọc thời gian Epoch UTC từ 40000 (2 words)."""
        try:
            res = self.transport.read_holding_registers(address=40000, count=2, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                epoch_sec = (res.registers[0] << 16) + res.registers[1]
                return datetime.fromtimestamp(epoch_sec)
        except Exception:
            pass
        return None

    # --------------------------------
    # Điều độ Công suất Phản kháng Q & PF
    # --------------------------------
    def set_power_factor(self, pf: float) -> bool:
        """Cài đặt PF: thanh ghi 40122 (I16, scale 1000, dải -1..-0.8 & 0.8..1.0)."""
        raw_val = int(round(pf * 1000))
        if raw_val < 0:
            raw_val = raw_val & 0xFFFF
        response = self.transport.write_register(address=40122, value=raw_val, slave=self.slave_id)
        return self._ensure_write_ok(response, f"Set PF {pf}")

    def set_reactive_power_kvar(self, kvar: float) -> bool:
        """Cài đặt công suất phản kháng cố định ban đêm: thanh ghi 40129 (I32, scale 1000, 2 words)."""
        raw_val = int(round(kvar * 1000))
        if raw_val < 0:
            raw_val = (1 << 32) + raw_val
        high = (raw_val >> 16) & 0xFFFF
        low = raw_val & 0xFFFF
        response = self.transport.write_multiple_registers(address=40129, values=[high, low], slave=self.slave_id)
        return self._ensure_write_ok(response, f"Set reactive power {kvar}kVar")

    # --------------------------------
    # Bám tải (Zero Export) tích hợp Inverter
    # --------------------------------
    def set_export_limit(self, enabled: bool, limit_kw: float = 0.0, limit_pct: Optional[float] = None, **kwargs) -> bool:
        """
        Cài đặt bám tải tích hợp:
        - 47415 (Active power control mode): 0=Unlimited, 5=Zero power, 6=Limit by kW, 7=Limit by %
        - 47416 (Max Feed Grid Power kW, I32 scale 1000)
        - 47418 (Max Feed Grid Power %, I16 scale 10)
        """
        if not enabled:
            res = self.transport.write_register(address=47415, value=0, slave=self.slave_id)
            return self._ensure_write_ok(res, "Set Export Limit Mode=Unlimited (0)")
        
        if limit_pct is not None:
            res_mode = self.transport.write_register(address=47415, value=7, slave=self.slave_id)
            self._ensure_write_ok(res_mode, "Set Export Limit Mode=Percent (7)")
            res_val = self.transport.write_register(address=47418, value=int(round(limit_pct * 10)), slave=self.slave_id)
            return self._ensure_write_ok(res_val, f"Set Max Feed Grid Power {limit_pct}%")
        elif limit_kw > 0:
            res_mode = self.transport.write_register(address=47415, value=6, slave=self.slave_id)
            self._ensure_write_ok(res_mode, "Set Export Limit Mode=kW (6)")
            raw_val = int(round(limit_kw * 1000))
            high = (raw_val >> 16) & 0xFFFF
            low = raw_val & 0xFFFF
            res_val = self.transport.write_multiple_registers(address=47416, values=[high, low], slave=self.slave_id)
            return self._ensure_write_ok(res_val, f"Set Max Feed Grid Power {limit_kw}kW")
        else:
            # Zero power grid connection
            res = self.transport.write_register(address=47415, value=5, slave=self.slave_id)
            return self._ensure_write_ok(res, "Set Export Limit Mode=Zero Power (5)")

    def set_failsafe(self, duration_sec: int, failsafe_kw: float = 0.0) -> bool:
        """Cấu hình Failsafe timeout 42019 (U32 s) và Failsafe power 42405 (I32 kW, scale 1000)."""
        high_d = (duration_sec >> 16) & 0xFFFF
        low_d = duration_sec & 0xFFFF
        res_d = self.transport.write_multiple_registers(address=42019, values=[high_d, low_d], slave=self.slave_id)
        self._ensure_write_ok(res_d, f"Set failsafe timeout {duration_sec}s")
        
        raw_p = int(round(failsafe_kw * 1000))
        high_p = (raw_p >> 16) & 0xFFFF
        low_p = raw_p & 0xFFFF
        res_p = self.transport.write_multiple_registers(address=42405, values=[high_p, low_p], slave=self.slave_id)
        return self._ensure_write_ok(res_p, f"Set failsafe power {failsafe_kw}kW")

    def get_supported_settings(self) -> list:
        return [
            "power_limit", "power_limit_kw", "power_limit_percent", "power_limit_w", "startup", "shutdown",
            "sync_rtc", "rtc", "power_factor", "reactive_power", "export_limit", "failsafe", "operation_state"
        ]

    # --------------------------------
    # Read power limit
    # --------------------------------
    def read_power_limit(self):
        # Huawei requires 35300-35303 to be read as a single block.
        try:
            res = self.transport.read_holding_registers(
                address=35300,
                count=4,
                slave=self.slave_id
            )
            if res and not (hasattr(res, "isError") and res.isError()):
                regs = res.registers
                mode = regs[0]
                limit_w = (regs[2] << 16) + regs[3]
                cap = getattr(self, "capacity_kw", 110.0) or 110.0
                return {
                    "mode": mode,
                    "limit_w": limit_w,
                    "kw": round(limit_w / 1000.0, 2),
                    "percent": round((limit_w / (cap * 1000.0)) * 100, 1)
                }
        except Exception:
            pass

        try:
            res = self.transport.read_holding_registers(address=40120, count=6, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                kw_limit = round(res.registers[0] * 0.1, 2)
                pct_limit = round(res.registers[5] * 0.1, 1)
                return {
                    "mode": 1,
                    "kw": kw_limit,
                    "percent": pct_limit,
                    "limit_w": int(kw_limit * 1000)
                }
        except Exception:
            pass

        return {"mode": 0, "limit_w": 0, "kw": 0.0, "percent": 0.0}

    # --------------------------------
    # Read power factor & reactive power
    # --------------------------------
    def read_power_factor(self) -> Optional[float]:
        """Đọc cài đặt PF: thanh ghi 40122 (I16, scale 1000)."""
        try:
            res = self.transport.read_holding_registers(address=40122, count=1, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                val = res.registers[0]
                if val > 32767:
                    val -= 65536
                return round(val / 1000.0, 3)
        except Exception:
            pass
        return None

    def read_reactive_power(self) -> Dict[str, Any]:
        """Đọc cài đặt công suất phản kháng: 40129 (I32 kVar, scale 1000)."""
        result = {"kvar": 0.0, "raw": 0}
        try:
            res = self.transport.read_holding_registers(address=40129, count=2, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                raw = (res.registers[0] << 16) + res.registers[1]
                if raw > 0x7FFFFFFF:
                    raw -= 0x100000000
                result["raw"] = raw
                result["kvar"] = round(raw / 1000.0, 3)
        except Exception:
            pass
        return result

    # --------------------------------
    # Read export limit & failsafe
    # --------------------------------
    def read_export_limit(self) -> Dict[str, Any]:
        """Đọc cài đặt bám tải tích hợp: 47415 (mode), 47416 (kW, 2 words), 47418 (%)."""
        result = {"mode": 0, "mode_desc": "Unlimited", "limit_kw": 0.0, "limit_pct": 0.0}
        modes = {0: "Unlimited", 5: "Zero Power", 6: "Limit by kW", 7: "Limit by Percent"}
        try:
            res = self.transport.read_holding_registers(address=47415, count=4, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                mode = res.registers[0]
                raw_kw = (res.registers[1] << 16) + res.registers[2]
                if raw_kw > 0x7FFFFFFF:
                    raw_kw -= 0x100000000
                raw_pct = res.registers[3]
                if raw_pct > 32767:
                    raw_pct -= 65536
                result["mode"] = mode
                result["mode_desc"] = modes.get(mode, f"Mode {mode}")
                result["limit_kw"] = round(raw_kw / 1000.0, 3)
                result["limit_pct"] = round(raw_pct / 10.0, 1)
        except Exception:
            pass
        return result

    def read_failsafe(self) -> Dict[str, Any]:
        """Đọc cấu hình Failsafe: 42019 (timeout s), 42405 (failsafe kW)."""
        result = {"timeout_sec": 0, "failsafe_kw": 0.0}
        try:
            res_t = self.transport.read_holding_registers(address=42019, count=2, slave=self.slave_id)
            if res_t and not (hasattr(res_t, "isError") and res_t.isError()):
                result["timeout_sec"] = (res_t.registers[0] << 16) + res_t.registers[1]
            res_p = self.transport.read_holding_registers(address=42405, count=2, slave=self.slave_id)
            if res_p and not (hasattr(res_p, "isError") and res_p.isError()):
                val = (res_p.registers[0] << 16) + res_p.registers[1]
                if val > 0x7FFFFFFF:
                    val -= 0x100000000
                result["failsafe_kw"] = round(val / 1000.0, 3)
        except Exception:
            pass
        return result

    # --------------------------------
    # Read Operation State
    # --------------------------------
    def read_operation_state(self) -> Dict[str, Any]:
        """
        Đọc trạng thái vận hành Inverter từ Input Register 32089 (Device status).
        Lưu ý: Không đọc 40200/40201 vì đây là thanh ghi Write-Only.
        """
        status_desc = {
            0x0000: "Standby: initializing",
            0x0001: "Standby: detecting insulation resistance",
            0x0002: "Standby: detecting irradiation",
            0x0003: "Standby: grid detecting",
            0x0100: "Starting",
            0x0200: "On-grid (Running)",
            0x0201: "Grid connection: power limited",
            0x0202: "Grid connection: self-derating",
            0x0300: "Shutdown: fault",
            0x0301: "Shutdown: command",
            0x0302: "Shutdown: OVGR",
            0x0303: "Shutdown: communication disconnected",
            0x0304: "Shutdown: power limited",
            0x0305: "Shutdown: manual startup required",
            0x0306: "Shutdown: DC switches disconnected",
            0x0307: "Shutdown: rapid cutoff",
            0x0308: "Shutdown: input underpower",
            0x0A00: "Standby: no irradiation",
        }
        result = {"state": "UNKNOWN", "raw_status": 0, "description": "Unknown"}
        try:
            res = self.transport.read_holding_registers(address=32089, count=1, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                code = res.registers[0]
                result["raw_status"] = code
                result["description"] = status_desc.get(code, f"Status code {code}")
                if code in [0x0100, 0x0200, 0x0201, 0x0202]:
                    result["state"] = "RUNNING"
                elif 0x0300 <= code <= 0x0308:
                    result["state"] = "STOPPED"
                else:
                    result["state"] = "STANDBY"
        except Exception:
            pass
        return result

    # --------------------------------
    # Read actual inverter power
    # --------------------------------
    def read_power(self):

        res = self.transport.read_holding_registers(
            address=32080,
            count=2,
            slave=self.slave_id
        )

        if res.isError():
            raise Exception(f"Read inverter power failed: {res}")

        regs = res.registers

        value = (regs[0] << 16) + regs[1]

        if value > 0x7FFFFFFF:
            value -= 0x100000000

        return value
