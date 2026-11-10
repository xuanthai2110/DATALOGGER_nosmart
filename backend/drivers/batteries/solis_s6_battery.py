"""
backend/drivers/batteries/solis_s6_battery.py — Driver cho Pin lưu trữ (Battery / BMS) kết nối qua Solis Hybrid S6.
Đọc các thông số thời gian thực từ BMS Pin Lithium (SoC, SoH, điện áp, dòng điện, nhiệt độ, cell min/max).

Tham chiếu: Modbus RTU Communication Protocol for Energy Storage Inverters Ver3.4.
Sử dụng FC04 (Read Input Registers) dải 33133 ~ 33167 và 34348 ~ 34351.
"""

import logging
from typing import Dict, Any, Optional, List
from backend.drivers.batteries.base import BatteryDriverBase

logger = logging.getLogger(__name__)


class BatterySoliss6battery(BatteryDriverBase):
    """
    Driver Battery cho biến tần Solis S6 Hybrid.
    Chuẩn hóa dữ liệu trả về khớp hoàn toàn với bảng battery_cache và battery_realtime.
    """

    read_function = "input"

    register_map: Dict[str, Dict[str, Any]] = {
        # === NHÓM 1: ĐIỆN ÁP, DÒNG ĐIỆN, CHIỀU, SOC, SOH ===
        "bms_batt_u":       {"address": 33133, "count": 1, "type": "uint16", "scale": 0.1,   "unit": "V"},
        "bms_batt_i":       {"address": 33134, "count": 1, "type": "sint16", "scale": 0.1,   "unit": "A"},
        "batt_direction":   {"address": 33135, "count": 1, "type": "uint16", "scale": None,  "unit": ""}, # 0: Sạc, 1: Xả
        "bms_batt_soc":     {"address": 33139, "count": 1, "type": "uint16", "scale": 1.0,   "unit": "%"},
        "bms_batt_soh":     {"address": 33140, "count": 1, "type": "uint16", "scale": 1.0,   "unit": "%"},

        # === NHÓM 2: CÔNG SUẤT PIN TỨC THỜI (W) ===
        "bms_batt_p":       {"address": 33149, "count": 2, "type": "sint32", "scale": 1.0,   "unit": "W"},

        # === NHÓM 3: NHIỆT ĐỘ BMS LITHIUM & DÒNG TỐI ĐA ===
        "bms_batt_temp":    {"address": 33043, "count": 1, "type": "sint16", "scale": 0.1,   "unit": "C"},
        "bms_max_charge_i": {"address": 33041, "count": 1, "type": "uint16", "scale": 0.1,   "unit": "A"},

        # === NHÓM 4: ĐIỆN NĂNG SẠC / XẢ ===
        "e_charge_total":   {"address": 33161, "count": 2, "type": "uint32", "scale": 1.0,   "unit": "kWh"},
        "e_charge_daily":   {"address": 33163, "count": 1, "type": "uint16", "scale": 0.1,   "unit": "kWh"},
        "e_discharge_total":{"address": 33165, "count": 2, "type": "uint32", "scale": 1.0,   "unit": "kWh"},
        "e_discharge_daily":{"address": 33167, "count": 1, "type": "uint16", "scale": 0.1,   "unit": "kWh"},

        # === NHÓM 5: CELL MIN/MAX VOLTAGE & TEMPERATURE ===
        "bms_min_cell_volt":{"address": 34348, "count": 1, "type": "uint16", "scale": 0.001, "unit": "V"},
        "bms_max_cell_volt":{"address": 34349, "count": 1, "type": "uint16", "scale": 0.001, "unit": "V"},
        "bms_min_cell_temp":{"address": 34350, "count": 1, "type": "uint16", "scale": 0.1,   "unit": "C"},
        "bms_max_cell_temp":{"address": 34351, "count": 1, "type": "uint16", "scale": 0.1,   "unit": "C"},

        # === NHÓM 6: TRẠNG THÁI BMS RAW ===
        "bms_state_raw":    {"address": 33295, "count": 1, "type": "uint16", "scale": None,  "unit": ""},
    }

    def read_info(self) -> Dict[str, Any]:
        """Đọc thông tin định danh pin."""
        sn = self.read_serial_number() or "SOLIS_BATT_01"
        return {
            "serial_number": sn,
            "brand": "Solis_BMS",
            "model": "S6_HV_Battery",
            "firmware_version": "1.0",
            "rated_capacity_kwh": 10.0,
            "is_active": True,
        }

    def read_all(self) -> Dict[str, Any]:
        """
        Đọc tối ưu hóa theo Lô (Batch Read):
        1. Khối 33133 ~ 33141 (9 thanh ghi): V, I, Direction, SoC, SoH
        2. Khối 33149 ~ 33168 (20 thanh ghi): Power, Charge/Discharge Energy
        3. Khối 33041 ~ 33044 (4 thanh ghi): Max Current, Temperature
        4. Khối 34348 ~ 34352 (4 thanh ghi): Cell Min/Max Volt & Temp
        """
        result = {}

        # 1. Đọc khối 33133 ~ 33141
        try:
            r1 = self.transport.read_input_registers(address=33133, count=8, slave=self.slave_id)
            if r1 and not (hasattr(r1, "isError") and r1.isError()):
                regs1 = r1.registers
                v_batt = round(regs1[0] * 0.1, 1)        # 33133
                i_raw = abs(regs1[1] - 65536 if regs1[1] >= 32768 else regs1[1]) * 0.1 # 33134
                direction = regs1[2]                     # 33135 (0: Sạc, 1: Xả)
                soc = float(regs1[6])                    # 33139
                soh = float(regs1[7])                    # 33140

                # Quy chuẩn dấu Telemetry V2: Sạc là Âm (-), Xả là Dương (+)
                i_batt = round(-i_raw if direction == 0 else i_raw, 2)

                result["bms_batt_u"] = v_batt
                result["inv_batt_u"] = v_batt
                result["bms_batt_i"] = i_batt
                result["inv_batt_i"] = i_batt
                result["bms_batt_soc"] = soc
                result["bms_batt_soh"] = soh
                result["bms_state"] = "CHARGING" if direction == 0 and abs(i_batt) > 0.1 else ("DISCHARGING" if direction == 1 and abs(i_batt) > 0.1 else "STANDBY")
        except Exception as e:
            logger.debug(f"[Solis Battery] Error reading block 33133: {e}")

        # 2. Đọc khối 33149 ~ 33168 (Power & Energy)
        try:
            r2 = self.transport.read_input_registers(address=33149, count=19, slave=self.slave_id)
            if r2 and not (hasattr(r2, "isError") and r2.isError()):
                regs2 = r2.registers
                p_raw = self._decode_s32(regs2[0], regs2[1]) # 33149~33150
                direction = result.get("batt_direction", 0) if "batt_direction" in result else (0 if result.get("bms_batt_i", 0) < 0 else 1)
                # Gán dấu công suất theo Telemetry V2: Sạc là Âm (-), Xả là Dương (+)
                p_batt = -abs(p_raw) if result.get("bms_batt_i", 0) < 0 else abs(p_raw)
                result["bms_batt_p"] = float(p_batt)
                result["inv_batt_p"] = float(p_batt)

                # Năng lượng sạc/xả
                result["e_charge_total"] = float(self._decode_u32(regs2[12], regs2[13]))  # 33161~33162
                result["e_charge_daily"] = round(regs2[14] * 0.1, 1)                      # 33163
                result["e_discharge_total"] = float(self._decode_u32(regs2[16], regs2[17])) # 33165~33166
                result["e_discharge_daily"] = round(regs2[18] * 0.1, 1)                   # 33167
        except Exception as e:
            logger.debug(f"[Solis Battery] Error reading block 33149: {e}")

        # 3. Đọc nhiệt độ và dòng sạc tối đa (33041 ~ 33044)
        try:
            r3 = self.transport.read_input_registers(address=33041, count=3, slave=self.slave_id)
            if r3 and not (hasattr(r3, "isError") and r3.isError()):
                regs3 = r3.registers
                result["bms_max_charge_i"] = round(regs3[0] * 0.1, 1)    # 33041
                result["bms_max_discharge_i"] = round(regs3[0] * 0.1, 1)
                temp_raw = regs3[2]                                      # 33043 (Nhiệt độ Pin Lithium)
                result["bms_batt_temp"] = round((temp_raw - 65536 if temp_raw >= 32768 else temp_raw) * 0.1, 1)
        except Exception as e:
            logger.debug(f"[Solis Battery] Error reading block 33041: {e}")

        # 4. Đọc Cell Min/Max (34348 ~ 34351)
        try:
            r4 = self.transport.read_input_registers(address=34348, count=4, slave=self.slave_id)
            if r4 and not (hasattr(r4, "isError") and r4.isError()):
                regs4 = r4.registers
                result["bms_min_cell_volt"] = round(regs4[0] * 0.001, 3) # 34348
                result["bms_max_cell_volt"] = round(regs4[1] * 0.001, 3) # 34349
                result["bms_min_cell_temp"] = round(regs4[2] * 0.1, 1)   # 34350
                result["bms_max_cell_temp"] = round(regs4[3] * 0.1, 1)   # 34351
        except Exception as e:
            logger.debug(f"[Solis Battery] Error reading block 34348: {e}")

        return result

    @staticmethod
    def _decode_s32(high: int, low: int) -> int:
        val = (high << 16) | low
        return val - 4294967296 if val >= 2147483648 else val

    @staticmethod
    def _decode_u32(high: int, low: int) -> int:
        return (high << 16) | low

    def read_serial_number(self) -> Optional[str]:
        """Đọc SN Inverter để tạo định danh Battery."""
        try:
            res = self.transport.read_input_registers(address=33004, count=16, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                raw_bytes = bytearray()
                for reg in res.registers:
                    raw_bytes.append((reg >> 8) & 0xFF)
                    raw_bytes.append(reg & 0xFF)
                sn = "".join(chr(b) for b in raw_bytes if 32 <= b <= 126).strip()
                return f"{sn}_BATT" if sn else None
        except Exception:
            pass
        return None


# Alias hỗ trợ dynamic loader
BatterySoliss6eh3p = BatterySoliss6battery
BatterySoliss6eh3p10k = BatterySoliss6battery
BatterySoliss6eh3p999k10nvydh = BatterySoliss6battery
