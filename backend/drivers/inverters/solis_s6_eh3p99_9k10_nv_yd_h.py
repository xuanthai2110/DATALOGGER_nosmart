"""
backend/drivers/inverters/solis_s6_eh3p99_9k10_nv_yd_h.py
Driver độc lập cho Inverter Hybrid Solis S6-EH3P99.9K10-NV-YD-H (99.9kW 3 Pha).
Tài liệu tham chiếu: RS485_MODBUS(ESINV-33000ID) Hybrid Inverter Ver 3.4.
Datasheet: Solis S6-EH3P(75K-125K) Series - Model 99.9K:
- Rated AC Output Power: 99.9 kW / 99.9 kVA (3 Phase)
- Max usable PV input power: 200.0 kWp
- 10 MPPT (PV1 ~ PV10), 10 Strings đo lường trực tiếp
- 2 Cổng Pin lưu trữ (Battery Ports)
"""

import logging
from datetime import datetime
from typing import Dict, Any, List, Optional

from backend.drivers.inverters.base import BaseDriver

logger = logging.getLogger(__name__)


class Soliss6eh3p999k10nvydh(BaseDriver):
    """
    Driver độc lập cho Inverter Hybrid Solis 99.9kW 3 Pha: S6-EH3P99.9K10-NV-YD-H.
    Đầy đủ các phương thức đọc thông tin định danh, AC 3 pha, DC 10 MPPT,
    trạng thái điện năng, cảnh báo lỗi và điều khiển công suất Zero Export.
    """

    def __init__(self, transport, slave_id: int = 1):
        self.transport = transport
        self.slave_id = slave_id
        self.brand = "Solis"
        self.model = "S6_EH3P99_9K10_NV_YD_H"
        self.capacity_kw = 99.9
        self.rate_dc_kwp = 200.0
        self.mppt_count = 10
        self.string_count = 10
        self.strings_per_mppt = 1
        self.phase_count = 3

    # =========================================================
    # ================= REGISTER MAP ==========================
    # =========================================================

    def register_map(self) -> Dict[str, Any]:
        return {
            "info": [
                {"name": "inverter_type", "address": 35000, "length": 1, "type": "uint16", "scale": None},
                {"name": "product_model", "address": 33000, "length": 1, "type": "uint16", "scale": None},
                {"name": "dsp_major", "address": 33001, "length": 1, "type": "uint16", "scale": None},
                {"name": "dsp_minor", "address": 33021, "length": 1, "type": "uint16", "scale": None},
                {"name": "hmi_major", "address": 33002, "length": 1, "type": "uint16", "scale": None},
                {"name": "hmi_minor", "address": 33069, "length": 1, "type": "uint16", "scale": None},
                {"name": "serial_number", "address": 33004, "length": 16, "type": "string", "scale": None},
                {"name": "rated_apparent_power", "address": 33067, "length": 1, "type": "uint16", "scale": 10.0},
            ],
            "ac": [
                {"name": "v_a", "address": 33073, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "v_b", "address": 33074, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "v_c", "address": 33075, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "i_a", "address": 33076, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "i_b", "address": 33077, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "i_c", "address": 33078, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "p_inv_w", "address": 33079, "length": 2, "type": "sint32", "scale": 1.0},
                {"name": "p_grid_port_w", "address": 33151, "length": 2, "type": "sint32", "scale": 1.0},
                {"name": "q_inv_var", "address": 33081, "length": 2, "type": "sint32", "scale": 1.0},
                {"name": "s_inv_va", "address": 33083, "length": 2, "type": "sint32", "scale": 1.0},
                {"name": "grid_hz", "address": 33094, "length": 1, "type": "uint16", "scale": 0.01},
                {"name": "temp_c", "address": 33093, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "e_daily", "address": 33035, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "e_total", "address": 33029, "length": 2, "type": "uint32", "scale": 1.0},
                {"name": "inv_grid_export_total", "address": 33186, "length": 2, "type": "uint32", "scale": 1.0},
                {"name": "inv_grid_import_total", "address": 33188, "length": 2, "type": "uint32", "scale": 1.0},
            ],
            "dc": [
                {"name": "p_dc_w", "address": 33057, "length": 2, "type": "uint32", "scale": 1.0},
                # MPPT 1 ~ 8 (Khối 33049 ~ 33066)
                {"name": "mppt_1_voltage", "address": 33049, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_1_current", "address": 33050, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_2_voltage", "address": 33051, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_2_current", "address": 33052, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_3_voltage", "address": 33053, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_3_current", "address": 33054, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_4_voltage", "address": 33055, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_4_current", "address": 33056, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_5_voltage", "address": 33059, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_5_current", "address": 33060, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_6_voltage", "address": 33061, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_6_current", "address": 33062, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_7_voltage", "address": 33063, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_7_current", "address": 33064, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_8_voltage", "address": 33065, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_8_current", "address": 33066, "length": 1, "type": "uint16", "scale": 0.1},
                # MPPT 9 ~ 10 (Khối 34498 ~ 34501)
                {"name": "mppt_9_voltage", "address": 34498, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_9_current", "address": 34499, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_10_voltage", "address": 34500, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_10_current", "address": 34501, "length": 1, "type": "uint16", "scale": 0.1},
            ],
            "string": [
                {"name": f"string_{i}_current", "address": None, "length": 1, "type": "uint16", "scale": 0.1}
                for i in range(1, 11)
            ],
            "errors": [
                {"name": "state_id", "address": 33095, "length": 1, "type": "uint16", "scale": None},
                {"name": "fault_code", "address": 33095, "length": 1, "type": "uint16", "scale": None},
                {"name": "fault_sub_code", "address": 33070, "length": 1, "type": "uint16", "scale": None},
                {"name": "operating_status", "address": 33121, "length": 1, "type": "uint16", "scale": None},
                {"name": "inverter_warning", "address": 33339, "length": 1, "type": "uint16", "scale": None},
                {"name": "drm_status", "address": 33098, "length": 1, "type": "uint16", "scale": None},
            ],
            "control": [
                {"name": "enable_power_limit", "address": 43073, "length": 1, "type": "uint16", "scale": None},
                {"name": "power_limit_kw", "address": 43074, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "power_limit_percent", "address": 44112, "length": 1, "type": "uint16", "scale": 0.01},
                {"name": "power_on_off", "address": 43007, "length": 1, "type": "uint16", "scale": None},
                {"name": "reset_fault", "address": 43008, "length": 1, "type": "uint16", "scale": None},
                {"name": "rtc_year", "address": 43000, "length": 1, "type": "uint16", "scale": None},
                {"name": "rtc_month", "address": 43001, "length": 1, "type": "uint16", "scale": None},
                {"name": "rtc_day", "address": 43002, "length": 1, "type": "uint16", "scale": None},
                {"name": "rtc_hour", "address": 43003, "length": 1, "type": "uint16", "scale": None},
                {"name": "rtc_minute", "address": 43004, "length": 1, "type": "uint16", "scale": None},
                {"name": "rtc_second", "address": 43005, "length": 1, "type": "uint16", "scale": None},
                {"name": "power_factor", "address": 43041, "length": 1, "type": "sint16", "scale": 0.001},
                {"name": "reactive_power_ratio", "address": 43040, "length": 1, "type": "sint16", "scale": 0.1},
                {"name": "battery_work_mode_switch", "address": 43110, "length": 1, "type": "uint16", "scale": None},
                {"name": "battery_force_charge_soc", "address": 43010, "length": 1, "type": "uint16", "scale": 1.0},
                {"name": "battery_overdischarge_soc", "address": 43011, "length": 1, "type": "uint16", "scale": 1.0},
                {"name": "battery_soc_upper_limit", "address": 44110, "length": 1, "type": "uint16", "scale": 1.0},
            ],
        }

    # =========================================================
    # ================= DECODE HELPERS ========================
    # =========================================================

    @staticmethod
    def _decode_serial_number(registers: List[int]) -> str:
        """
        Giải mã Serial Number 16 thanh ghi (33004 ~ 33019).
        Mỗi thanh ghi chứa 2 byte ASCII (VD: 0x31, 0x30, 0x35, 0x33... -> '105322025C260025').
        """
        raw_bytes = bytearray()
        for reg in registers:
            raw_bytes.append((reg >> 8) & 0xFF)
            raw_bytes.append(reg & 0xFF)
        sn_str = "".join(chr(b) for b in raw_bytes if 32 <= b <= 126).strip()
        return sn_str

    @staticmethod
    def _convert(registers: List[int], data_type: str) -> Optional[Any]:
        if not registers:
            return None
        if data_type == "uint16":
            return registers[0] & 0xFFFF
        elif data_type == "sint16":
            val = registers[0] & 0xFFFF
            return val - 65536 if val >= 32768 else val
        elif data_type == "uint32":
            if len(registers) < 2:
                return None
            return ((registers[0] & 0xFFFF) << 16) | (registers[1] & 0xFFFF)
        elif data_type == "sint32":
            if len(registers) < 2:
                return None
            val = ((registers[0] & 0xFFFF) << 16) | (registers[1] & 0xFFFF)
            return val - 4294967296 if val >= 2147483648 else val
        return None

    def _read_input_block(self, start_address: int, count: int) -> Optional[List[int]]:
        try:
            res = self.transport.read_input_registers(
                address=start_address, count=count, slave=self.slave_id
            )
            if res is None or (hasattr(res, "isError") and res.isError()):
                logger.debug(f"[Solis 99.9K] Read input error at {start_address}, count {count}: {res}")
                return None
            return res.registers
        except Exception as e:
            logger.debug(f"[Solis 99.9K] Exception reading input {start_address}: {e}")
            return None

    def _read_holding_block(self, start_address: int, count: int) -> Optional[List[int]]:
        try:
            res = self.transport.read_holding_registers(
                address=start_address, count=count, slave=self.slave_id
            )
            if res is None or (hasattr(res, "isError") and res.isError()):
                logger.debug(f"[Solis 99.9K] Read holding error at {start_address}, count {count}: {res}")
                return None
            return res.registers
        except Exception as e:
            logger.debug(f"[Solis 99.9K] Exception reading holding {start_address}: {e}")
            return None

    # =========================================================
    # ================= IMPLEMENT INTERFACES ==================
    # =========================================================

    def parse(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        return raw_data

    def read_info(self) -> Dict[str, Any]:
        """
        Đọc thông tin định danh: Serial Number, DSP/HMI firmware, công suất, số MPPT.
        Đọc khối thanh ghi 33000 ~ 33022 (23 thanh ghi).
        """
        regs = self._read_input_block(33000, 23)
        if not regs or len(regs) < 22:
            return {
                "brand": self.brand,
                "model": self.model,
                "serial_number": "",
                "capacity_kw": self.capacity_kw,
                "rate_dc_kwp": self.rate_dc_kwp,
                "rate_ac_kw": self.capacity_kw,
                "firmware_version": "0.0",
                "phase_count": self.phase_count,
                "mppt_count": self.mppt_count,
                "string_count": self.string_count,
                "strings_per_mppt": self.strings_per_mppt,
                "is_active": False,
                "slave_id": self.slave_id,
            }

        # Serial number: 33004 ~ 33019 (offset 4 ~ 19)
        sn_regs = regs[4:20]
        sn = self._decode_serial_number(sn_regs)

        # Firmware: DSP Major (offset 1 = 33001), DSP Minor (offset 21 = 33021)
        dsp_major = regs[1] & 0xFF
        dsp_minor = regs[21] & 0xFF
        firmware_ver = f"{dsp_major:02X}{dsp_minor:02X}"

        is_active = bool(sn and len(sn) >= 4)

        return {
            "brand": self.brand,
            "model": self.model,
            "serial_number": sn,
            "capacity_kw": self.capacity_kw,
            "rate_dc_kwp": self.rate_dc_kwp,
            "rate_ac_kw": self.capacity_kw,
            "firmware_version": firmware_ver,
            "phase_count": self.phase_count,
            "mppt_count": self.mppt_count,
            "string_count": self.string_count,
            "strings_per_mppt": self.strings_per_mppt,
            "is_active": is_active,
            "slave_id": self.slave_id,
            "usage_start_at": datetime.now().isoformat(),
            "usage_end_at": None,
            "replaced_by_id": None,
        }

    def read_ac(self) -> Dict[str, Any]:
        """
        Đọc thông số AC Grid Port 3 pha từ khối 33073 ~ 33095 (23 thanh ghi).
        """
        regs = self._read_input_block(33073, 23)
        if not regs or len(regs) < 22:
            return {}

        data = {
            "v_a": round(regs[0] * 0.1, 1),             # 33073
            "v_b": round(regs[1] * 0.1, 1),             # 33074
            "v_c": round(regs[2] * 0.1, 1),             # 33075
            "i_a": round(regs[3] * 0.1, 1),             # 33076
            "i_b": round(regs[4] * 0.1, 1),             # 33077
            "i_c": round(regs[5] * 0.1, 1),             # 33078
            "p_inv_w": self._convert(regs[6:8], "sint32") or 0,    # 33079~33080
            "q_inv_var": self._convert(regs[8:10], "sint32") or 0, # 33081~33082
            "s_inv_va": self._convert(regs[10:12], "sint32") or 0, # 33083~33084
            "grid_hz": round(regs[21] * 0.01, 2),        # 33094
            "temp_c": round((regs[20] - 65536 if regs[20] >= 32768 else regs[20]) * 0.1, 1), # 33093
        }

        s_val = abs(data["s_inv_va"])
        if s_val > 0:
            data["pf"] = round(data["p_inv_w"] / s_val, 3)
        else:
            data["pf"] = 1.0

        return data

    def read_power(self) -> float:
        """Đọc tức thời công suất AC P_inv_w (W) phục vụ Zero Export."""
        regs = self._read_input_block(33079, 2)
        if not regs or len(regs) < 2:
            return 0.0
        return float(self._convert(regs, "sint32") or 0.0)

    def read_dc(self) -> Dict[str, Any]:
        """
        Đọc thông số DC của toàn bộ 10 MPPT và tổng công suất DC:
        - Khối 1: 33049 ~ 33067 (19 thanh ghi): MPPT 1 ~ 8 và P_DC_W
        - Khối 2: 34498 ~ 34502 (4 thanh ghi): MPPT 9 & 10
        """
        data: Dict[str, Any] = {}

        # 1. Đọc khối 1 (MPPT 1 ~ 8 và tổng P_DC)
        regs1 = self._read_input_block(33049, 19)
        if regs1 and len(regs1) >= 18:
            data["mppt_1_voltage"] = round(regs1[0] * 0.1, 1)   # 33049
            data["mppt_1_current"] = round(regs1[1] * 0.1, 1)   # 33050
            data["mppt_2_voltage"] = round(regs1[2] * 0.1, 1)   # 33051
            data["mppt_2_current"] = round(regs1[3] * 0.1, 1)   # 33052
            data["mppt_3_voltage"] = round(regs1[4] * 0.1, 1)   # 33053
            data["mppt_3_current"] = round(regs1[5] * 0.1, 1)   # 33054
            data["mppt_4_voltage"] = round(regs1[6] * 0.1, 1)   # 33055
            data["mppt_4_current"] = round(regs1[7] * 0.1, 1)   # 33056
            data["p_dc_w"] = self._convert(regs1[8:10], "uint32") or 0 # 33057~33058
            data["mppt_5_voltage"] = round(regs1[10] * 0.1, 1)  # 33059
            data["mppt_5_current"] = round(regs1[11] * 0.1, 1)  # 33060
            data["mppt_6_voltage"] = round(regs1[12] * 0.1, 1)  # 33061
            data["mppt_6_current"] = round(regs1[13] * 0.1, 1)  # 33062
            data["mppt_7_voltage"] = round(regs1[14] * 0.1, 1)  # 33063
            data["mppt_7_current"] = round(regs1[15] * 0.1, 1)  # 33064
            data["mppt_8_voltage"] = round(regs1[16] * 0.1, 1)  # 33065
            data["mppt_8_current"] = round(regs1[17] * 0.1, 1)  # 33066

        # 2. Đọc khối 2 (MPPT 9 & 10)
        regs2 = self._read_input_block(34498, 4)
        if regs2 and len(regs2) >= 4:
            data["mppt_9_voltage"] = round(regs2[0] * 0.1, 1)   # 34498
            data["mppt_9_current"] = round(regs2[1] * 0.1, 1)   # 34499
            data["mppt_10_voltage"] = round(regs2[2] * 0.1, 1)  # 34500
            data["mppt_10_current"] = round(regs2[3] * 0.1, 1)  # 34501

        return data

    def read_string(self) -> Dict[str, Any]:
        """
        Đọc dòng điện của 10 chuỗi pin (tương ứng trực tiếp 10 MPPT từ thanh ghi PV 1 ~ 10).
        """
        dc = self.read_dc()
        return {
            f"string_{i}_current": dc.get(f"mppt_{i}_current", 0.0)
            for i in range(1, 11)
        }

    def read_stat(self) -> Dict[str, Any]:
        """
        Đọc các chỉ số sản lượng điện và năng lượng:
        - 33035: e_daily (kWh, scale 0.1)
        - 33029 ~ 33030: e_total (kWh, scale 1.0)
        - 33186 ~ 33189: inv_grid_export_total, inv_grid_import_total
        """
        data: Dict[str, Any] = {}
        regs = self._read_input_block(33029, 8)
        if regs and len(regs) >= 7:
            data["e_total"] = self._convert(regs[0:2], "uint32") or 0.0 # 33029~33030
            data["e_daily"] = round(regs[6] * 0.1, 1)                   # 33035

        regs_grid = self._read_input_block(33186, 4)
        if regs_grid and len(regs_grid) >= 4:
            data["inv_grid_export_total"] = self._convert(regs_grid[0:2], "uint32") or 0.0 # 33186~33187
            data["inv_grid_import_total"] = self._convert(regs_grid[2:4], "uint32") or 0.0 # 33188~33189

        return data

    def read_errors(self) -> Dict[str, Any]:
        """Đọc trạng thái vận hành và mã lỗi."""
        data: Dict[str, Any] = {}
        # Đọc 33095 ~ 33098 (Inverter Current Status, ..., DRM Status)
        regs = self._read_input_block(33095, 4)
        if regs and len(regs) >= 4:
            st_raw = regs[0]                  # 33095 (Inverter Current Status)
            data["state_id"] = st_raw
            data["fault_code"] = st_raw if st_raw >= 0x1000 else 0
            data["drm_status"] = regs[3]      # 33098

        # Đọc sub-code lỗi 33070
        regs_sub = self._read_input_block(33070, 1)
        if regs_sub:
            data["fault_sub_code"] = regs_sub[0]

        # Đọc bitmask trạng thái làm việc 33121
        regs_st = self._read_input_block(33121, 1)
        if regs_st:
            data["operating_status"] = regs_st[0]

        # Đọc bitmask cảnh báo 33339
        regs_warn = self._read_input_block(33339, 1)
        if regs_warn:
            data["inverter_warning"] = regs_warn[0] # 33339

        return data

    def read_all(self) -> Dict[str, Any]:
        """Đọc toàn bộ thông số: Info, AC, DC (10 MPPT), Strings (20 Strings), Stat, Errors."""
        result: Dict[str, Any] = {}
        result.update(self.read_info())
        result.update(self.read_ac())
        result.update(self.read_dc())
        result.update(self.read_string())
        result.update(self.read_stat())
        result.update(self.read_errors())
        return result

    # =========================================================
    # ================= ZERO EXPORT & CONTROL =================
    # =========================================================

    def enable_power_limit(self, enable: bool = True) -> bool:
        """Bật/Tắt chế độ giới hạn công suất qua thanh ghi holding 43073."""
        try:
            val = 1 if enable else 0
            res = self.transport.write_register(address=43073, value=val, slave=self.slave_id)
            return bool(res and not (hasattr(res, "isError") and res.isError()))
        except Exception as e:
            logger.error(f"[Solis 99.9K] enable_power_limit error: {e}")
            return False

    def write_power_limit_kw(self, kw: float) -> bool:
        """
        Giới hạn công suất phát theo kW qua thanh ghi holding 43074 (scale 0.1 kW, max 99.9kW).
        """
        try:
            val_units = max(0, min(999, int(round(kw * 10))))
            res = self.transport.write_register(address=43074, value=val_units, slave=self.slave_id)
            return bool(res and not (hasattr(res, "isError") and res.isError()))
        except Exception as e:
            logger.error(f"[Solis 99.9K] write_power_limit_kw error: {e}")
            return False

    def write_power_limit_percent(self, percent: float) -> bool:
        """
        Giới hạn công suất theo phần trăm (0..100%) qua thanh ghi holding 44112 (scale 100 <-> 1%).
        """
        try:
            val_raw = max(0, min(10000, int(percent * 100)))
            res = self.transport.write_register(address=44112, value=val_raw, slave=self.slave_id)
            return bool(res and not (hasattr(res, "isError") and res.isError()))
        except Exception as e:
            logger.error(f"[Solis 99.9K] write_power_limit_percent error: {e}")
            return False

    def set_power_kw(self, kw: float) -> bool:
        """Alias tương thích cho ControlService và ZeroExportService."""
        return self.write_power_limit_kw(kw)

    def reset_power_limit(self) -> bool:
        """Hủy giới hạn công suất, đưa Inverter về chế độ bình thường 100%."""
        p_ok = self.write_power_limit_percent(100.0)
        e_ok = self.enable_power_limit(False)
        return p_ok or e_ok

    # --------------------------------
    # Vận hành Bật / Tắt / Khởi động lại (Lifecycle)
    # --------------------------------
    def startup(self) -> bool:
        """Bật biến tần Solis S6: Ghi 0x00BE vào thanh ghi 43007."""
        try:
            res = self.transport.write_register(address=43007, value=0x00BE, slave=self.slave_id)
            return bool(res and not (hasattr(res, "isError") and res.isError()))
        except Exception as e:
            logger.error(f"[Solis 99.9K] startup failed: {e}")
            return False

    def shutdown(self) -> bool:
        """Tắt biến tần Solis S6: Ghi 0x00DE vào thanh ghi 43007."""
        try:
            res = self.transport.write_register(address=43007, value=0x00DE, slave=self.slave_id)
            return bool(res and not (hasattr(res, "isError") and res.isError()))
        except Exception as e:
            logger.error(f"[Solis 99.9K] shutdown failed: {e}")
            return False

    def restart(self) -> bool:
        """Khởi động lại Solis S6: Shutdown sau đó Startup."""
        ok_off = self.shutdown()
        ok_on = self.startup()
        return ok_off and ok_on

    # --------------------------------
    # Đồng bộ thời gian RTC (43000..43005)
    # --------------------------------
    def sync_rtc(self, dt: Optional[datetime] = None) -> bool:
        """
        Đồng bộ RTC Solis S6:
        43000: Năm (0-99 đại diện 2000-2099)
        43001: Tháng (1-12)
        43002: Ngày (1-31)
        43003: Giờ (0-23)
        43004: Phút (0-59)
        43005: Giây (0-59)
        """
        now = dt or datetime.now()
        values = [now.year % 100, now.month, now.day, now.hour, now.minute, now.second]
        try:
            if hasattr(self.transport, "write_multiple_registers"):
                res = self.transport.write_multiple_registers(address=43000, values=values, slave=self.slave_id)
            elif hasattr(self.transport, "write_registers"):
                res = self.transport.write_registers(address=43000, values=values, slave=self.slave_id)
            else:
                res = None
                for idx, v in enumerate(values):
                    res = self.transport.write_register(address=43000 + idx, value=v, slave=self.slave_id)
            return bool(res and not (hasattr(res, "isError") and res.isError()))
        except Exception as e:
            logger.error(f"[Solis 99.9K] sync_rtc failed: {e}")
            return False

    def read_rtc(self) -> Optional[datetime]:
        """Đọc thời gian RTC từ thanh ghi 43000 (count 6)."""
        try:
            res = self.transport.read_holding_registers(address=43000, count=6, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                y, m, d, h, mi, s = res.registers
                full_year = 2000 + y if y < 100 else y
                return datetime(year=full_year, month=m, day=d, hour=h, minute=mi, second=s)
        except Exception as e:
            logger.debug(f"[Solis 99.9K] read_rtc error: {e}")
        return None

    # --------------------------------
    # Điều độ Công suất Phản kháng & PF
    # --------------------------------
    def set_power_factor(self, pf: float) -> bool:
        """
        Cài đặt hệ số công suất PF (Thanh ghi 43041, scale 1000, [-1.0 .. 1.0]).
        """
        try:
            pf = max(-1.0, min(1.0, float(pf)))
            raw_val = int(round(pf * 1000))
            if raw_val < 0:
                raw_val = raw_val & 0xFFFF
            res = self.transport.write_register(address=43041, value=raw_val, slave=self.slave_id)
            return bool(res and not (hasattr(res, "isError") and res.isError()))
        except Exception as e:
            logger.error(f"[Solis 99.9K] set_power_factor failed: {e}")
            return False

    def set_reactive_power_percent(self, q_pct: float) -> bool:
        """
        Cài đặt tỷ lệ công suất phản kháng theo % (Thanh ghi 43040, scale 0.1%).
        """
        try:
            raw_val = int(round(q_pct * 10))
            if raw_val < 0:
                raw_val = raw_val & 0xFFFF
            res = self.transport.write_register(address=43040, value=raw_val, slave=self.slave_id)
            return bool(res and not (hasattr(res, "isError") and res.isError()))
        except Exception as e:
            logger.error(f"[Solis 99.9K] set_reactive_power_percent failed: {e}")
            return False

    # --------------------------------
    # Quản lý Chế độ Pin Lưu trữ (Bảng 119 - Read-Modify-Write thanh ghi 43110)
    # --------------------------------
    MODE_BIT_MAP = {
        "self_consumption": 0,    # Bit 0: Tự dùng tối đa
        "feed_in_priority": 1,    # Bit 1: Ưu tiên phát lưới
        "off_grid": 2,            # Bit 2: Chế độ độc lập
        "battery_wakeup": 3,      # Bit 3: Đánh thức pin
        "backup": 4,              # Bit 4: Dự phòng mất lưới
        "grid_charge": 5,         # Bit 5: Cho phép sạc từ lưới
        "feed_in_priority_2": 6,  # Bit 6: Ưu tiên phát lưới 2
        "peak_shaving": 8,        # Bit 8: Cắt đỉnh phụ tải Peak-shaving
    }

    def set_battery_work_mode(self, mode: str, enable: bool = True) -> bool:
        """
        Cài đặt chế độ làm việc pin lưu trữ qua thanh ghi 43110 (Bảng 119) sử dụng Read-Modify-Write.
        """
        bit = self.MODE_BIT_MAP.get(mode.lower())
        if bit is None:
            logger.error(f"[Solis 99.9K] Unsupported battery mode '{mode}'. Supported: {list(self.MODE_BIT_MAP.keys())}")
            return False

        try:
            read_res = self.transport.read_holding_registers(address=43110, count=1, slave=self.slave_id)
            if not read_res or (hasattr(read_res, "isError") and read_res.isError()):
                logger.error(f"[Solis 99.9K] Cannot read register 43110 for mode modification")
                return False

            curr_val = read_res.registers[0]
            if enable:
                new_val = curr_val | (1 << bit)
            else:
                new_val = curr_val & ~(1 << bit)

            write_res = self.transport.write_register(address=43110, value=new_val, slave=self.slave_id)
            return bool(write_res and not (hasattr(write_res, "isError") and write_res.isError()))
        except Exception as e:
            logger.error(f"[Solis 99.9K] set_battery_work_mode failed: {e}")
            return False

    def set_battery_soc_limits(
        self,
        force_charge_soc: Optional[int] = None,
        min_discharge_soc: Optional[int] = None,
        max_charge_soc: Optional[int] = None,
    ) -> bool:
        """
        Cài đặt các ngưỡng SOC pin lưu trữ:
        - force_charge_soc: Ngưỡng sạc cưỡng bức (Thanh ghi 43010, 0-100%)
        - min_discharge_soc: Ngưỡng ngắt xả Over-discharge SOC (Thanh ghi 43011, 0-100%)
        - max_charge_soc: Ngưỡng sạc tối đa Upper Limit (Thanh ghi 44110, 0-100%)
        """
        ok = True
        try:
            if force_charge_soc is not None:
                val = max(0, min(100, int(force_charge_soc)))
                res = self.transport.write_register(address=43010, value=val, slave=self.slave_id)
                ok = ok and bool(res and not (hasattr(res, "isError") and res.isError()))
            if min_discharge_soc is not None:
                val = max(0, min(100, int(min_discharge_soc)))
                res = self.transport.write_register(address=43011, value=val, slave=self.slave_id)
                ok = ok and bool(res and not (hasattr(res, "isError") and res.isError()))
            if max_charge_soc is not None:
                val = max(0, min(100, int(max_charge_soc)))
                res = self.transport.write_register(address=44110, value=val, slave=self.slave_id)
                ok = ok and bool(res and not (hasattr(res, "isError") and res.isError()))
            return ok
        except Exception as e:
            logger.error(f"[Solis 99.9K] set_battery_soc_limits failed: {e}")
            return False

    def get_supported_settings(self) -> list:
        return [
            "power_limit", "power_limit_kw", "power_limit_percent", "startup", "shutdown", "restart",
            "sync_rtc", "rtc", "power_factor", "reactive_power", "battery_settings",
            "battery_work_mode", "battery_soc_limits", "operation_state"
        ]

    # =========================================================
    # ============ CÁC HÀM ĐỌC THÔNG SỐ CÀI ĐẶT (READ SETTINGS) ==
    # =========================================================

    def read_power_limit(self) -> Dict[str, Any]:
        """Đọc cài đặt giới hạn công suất Solis S6: 43073 (switch), 43074 (kW), 44112 (%)."""
        result = {"enabled": False, "kw": 0.0, "percent": 0.0}
        try:
            res_sw = self.transport.read_holding_registers(address=43073, count=2, slave=self.slave_id)
            if res_sw and not (hasattr(res_sw, "isError") and res_sw.isError()):
                result["enabled"] = bool(res_sw.registers[0] == 1)
                result["kw"] = round(res_sw.registers[1] * 0.1, 1)
            res_pct = self.transport.read_holding_registers(address=44112, count=1, slave=self.slave_id)
            if res_pct and not (hasattr(res_pct, "isError") and res_pct.isError()):
                result["percent"] = round(res_pct.registers[0] / 100.0, 1)
        except Exception as e:
            logger.debug(f"[Solis 99.9K] read_power_limit error: {e}")
        return result

    def read_power_factor(self) -> Optional[float]:
        """Đọc cài đặt hệ số công suất: 43041 (scale 1000)."""
        try:
            res = self.transport.read_holding_registers(address=43041, count=1, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                val = res.registers[0]
                if val > 32767:
                    val -= 65536
                return round(val / 1000.0, 3)
        except Exception:
            pass
        return None

    def read_reactive_power(self) -> Dict[str, Any]:
        """Đọc cài đặt tỷ lệ công suất phản kháng %: 43040 (scale 10 = 0.1%)."""
        result = {"percent": 0.0, "raw": 0}
        try:
            res = self.transport.read_holding_registers(address=43040, count=1, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                val = res.registers[0]
                if val > 32767:
                    val -= 65536
                result["raw"] = val
                result["percent"] = round(val / 10.0, 1)
        except Exception:
            pass
        return result

    def read_battery_settings(self) -> Dict[str, Any]:
        """Đọc toàn bộ cấu hình pin lưu trữ: Chế độ làm việc (43110) và các ngưỡng SOC (43010, 43011, 44110)."""
        result = {
            "work_mode_raw": 0,
            "active_modes": [],
            "force_charge_soc": 10,
            "min_discharge_soc": 10,
            "max_charge_soc": 100
        }
        try:
            res_mode = self.transport.read_holding_registers(address=43110, count=1, slave=self.slave_id)
            if res_mode and not (hasattr(res_mode, "isError") and res_mode.isError()):
                val = res_mode.registers[0]
                result["work_mode_raw"] = val
                result["active_modes"] = [name for name, bit in self.MODE_BIT_MAP.items() if (val & (1 << bit))]

            res_soc = self.transport.read_holding_registers(address=43010, count=2, slave=self.slave_id)
            if res_soc and not (hasattr(res_soc, "isError") and res_soc.isError()):
                result["force_charge_soc"] = res_soc.registers[0]
                result["min_discharge_soc"] = res_soc.registers[1]

            res_max = self.transport.read_holding_registers(address=44110, count=1, slave=self.slave_id)
            if res_max and not (hasattr(res_max, "isError") and res_max.isError()):
                result["max_charge_soc"] = res_max.registers[0]
        except Exception as e:
            logger.debug(f"[Solis 99.9K] read_battery_settings error: {e}")
        return result

    def read_operation_state(self) -> Dict[str, Any]:
        """Đọc trạng thái vận hành Solis S6: 43007 (0xBE: Start, 0xDE: Stop)."""
        result = {"state": "UNKNOWN", "raw": 0}
        try:
            res = self.transport.read_holding_registers(address=43007, count=1, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                val = res.registers[0]
                result["raw"] = val
                if val == 0x00BE:
                    result["state"] = "RUNNING"
                elif val == 0x00DE:
                    result["state"] = "STOPPED"
        except Exception:
            pass
        return result


# Aliases để hệ thống nạp động tự nhận dạng
Soliss6_eh3p99_9k10_nv_yd_h = Soliss6eh3p999k10nvydh
SolisS6_EH3P99_9K10_NV_YD_H = Soliss6eh3p999k10nvydh
SolisS6eh3p999k10nvydh = Soliss6eh3p999k10nvydh
Soliss6eh3p999k10 = Soliss6eh3p999k10nvydh

__all__ = [
    "Soliss6eh3p999k10nvydh",
    "Soliss6_eh3p99_9k10_nv_yd_h",
    "SolisS6_EH3P99_9K10_NV_YD_H",
    "SolisS6eh3p999k10nvydh",
    "Soliss6eh3p999k10",
]
