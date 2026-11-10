"""
backend/drivers/inverters/solis_s6_eh3p.py — Driver cho Solis Energy Storage Inverter S6 Series (3 Phase HV).
Đại diện chung cho toàn bộ dòng Solis S6 3 pha High-Voltage Hybrid (S6-EH3P5K đến S6-EH3P12K, S6_EH3P99_9K10_NV_YD_H).
Dựa trên tài liệu: Modbus RTU Communication Protocol for Energy Storage Inverters Ver3.4.

Giao thức Modbus RTU:
- FC04 (Read Input Registers): 33000 ~ 36999 (Thông tin vận hành)
- FC03/FC06/FC10 (Holding Registers): 43000 ~ 44999 (Tham số cài đặt & Điều khiển)
"""

import logging
import struct
from datetime import datetime
from typing import Dict, Any, List, Optional
from backend.drivers.inverters.base import BaseDriver

logger = logging.getLogger(__name__)


class Soliss6eh3p(BaseDriver):
    """
    Driver cho Inverter lai lưu trữ Solis S6 (3 pha High-Voltage).
    Tương thích toàn bộ dòng S6-EH3P: 5K, 6K, 8K, 10K, 12K và các biến thể Solis S6 Energy Storage.
    """

    def __init__(self, transport, slave_id: int = 1):
        self.transport = transport
        self.slave_id = slave_id
        self.model = "S6-EH3P"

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
                {"name": "mppt_9_voltage", "address": 34498, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_9_current", "address": 34499, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_10_voltage", "address": 34500, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "mppt_10_current", "address": 34501, "length": 1, "type": "uint16", "scale": 0.1},
            ],
            "errors": [
                {"name": "state_id", "address": 33095, "length": 1, "type": "uint16", "scale": None},
                {"name": "fault_code", "address": 33095, "length": 1, "type": "uint16", "scale": None},
                {"name": "fault_sub_code", "address": 33070, "length": 1, "type": "uint16", "scale": None},
                {"name": "operating_status", "address": 33121, "length": 1, "type": "uint16", "scale": None},
                {"name": "inverter_warning", "address": 33339, "length": 1, "type": "uint16", "scale": None},
                {"name": "drm_status", "address": 33098, "length": 1, "type": "uint16", "scale": None},
            ]
        }

    # =========================================================
    # ================= DECODE HELPERS ========================
    # =========================================================

    @staticmethod
    def _decode_serial_number(registers: List[int]) -> str:
        """
        Giải mã Serial Number 16 thanh ghi (33004 ~ 33019).
        Mỗi thanh ghi chứa 2 byte ASCII (hoặc hex representation).
        Ví dụ trong tài liệu: 0x31, 0x30, 0x33, 0x31... -> '1031730254300884'
        """
        raw_bytes = bytearray()
        for reg in registers:
            raw_bytes.append((reg >> 8) & 0xFF)
            raw_bytes.append(reg & 0xFF)
        
        # Lọc bỏ byte null (0x00) và ký tự không in được
        sn_str = "".join(chr(b) for b in raw_bytes if 32 <= b <= 126).strip()
        return sn_str

    @staticmethod
    def _convert(registers: List[int], data_type: str) -> Optional[Any]:
        if not registers:
            return None
        
        if data_type == "uint16":
            return registers[0]
        elif data_type == "sint16":
            val = registers[0]
            return val - 65536 if val >= 32768 else val
        elif data_type == "uint32":
            if len(registers) < 2:
                return None
            return (registers[0] << 16) | registers[1]
        elif data_type == "sint32":
            if len(registers) < 2:
                return None
            val = (registers[0] << 16) | registers[1]
            return val - 4294967296 if val >= 2147483648 else val
        return None

    def _read_input_block(self, start_address: int, count: int) -> Optional[List[int]]:
        try:
            res = self.transport.read_input_registers(
                address=start_address, count=count, slave=self.slave_id
            )
            if res is None or (hasattr(res, "isError") and res.isError()):
                logger.debug(f"[Solis S6] Read input registers error at {start_address}, count {count}: {res}")
                return None
            return res.registers
        except Exception as e:
            logger.debug(f"[Solis S6] Exception reading {start_address}: {e}")
            return None

    # =========================================================
    # ================= IMPLEMENT INTERFACES ==================
    # =========================================================

    def parse(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        return raw_data

    def read_info(self) -> Dict[str, Any]:
        """
        Đọc thông tin định danh biến tần: SN, Firmware version, Model.
        Đọc khối 33000 ~ 33022 (23 thanh ghi).
        """
        regs = self._read_input_block(33000, 23)
        if not regs or len(regs) < 22:
            return {
                "brand": "Solis",
                "model": self.model,
                "serial_number": "",
                "capacity_kw": 10.0,
                "firmware_version": "0.0",
                "phase_count": 3,
                "mppt_count": 4,
                "is_active": False,
                "slave_id": self.slave_id,
            }

        # Serial number tại offset 4..19 (33004 ~ 33019)
        sn_regs = regs[4:20]
        sn = self._decode_serial_number(sn_regs)

        # DSP Version: Major (offset 1 = 33001), Minor (offset 21 = 33021)
        dsp_major = regs[1] & 0xFF
        dsp_minor = regs[21] & 0xFF
        firmware_ver = f"{dsp_major:02X}{dsp_minor:02X}"

        is_active = bool(sn and len(sn) >= 4)

        return {
            "brand": "Solis",
            "model": self.model,
            "serial_number": sn,
            "capacity_kw": 10.0,
            "firmware_version": firmware_ver,
            "phase_count": 3,
            "mppt_count": 4,
            "string_count": 4,
            "strings_per_mppt": 1,
            "rate_dc_kwp": 15.0,
            "rate_ac_kw": 10.0,
            "is_active": is_active,
            "slave_id": self.slave_id,
            "usage_start_at": datetime.now().isoformat(),
            "usage_end_at": None,
            "replaced_by_id": None,
        }

    def read_ac(self) -> Dict[str, Any]:
        """Đọc thông số AC Grid Port từ khối 33073 ~ 33095 (23 thanh ghi)."""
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

        # Tính power factor nếu có S và P
        s_val = abs(data["s_inv_va"])
        if s_val > 0:
            data["pf"] = round(data["p_inv_w"] / s_val, 3)
        else:
            data["pf"] = 1.0

        return data

    def read_dc(self) -> Dict[str, Any]:
        """Đọc thông số DC/PV từ khối 33049 ~ 33067 (19 thanh ghi)."""
        regs = self._read_input_block(33049, 19)
        if not regs or len(regs) < 18:
            return {}

        data = {
            "mppt_1_voltage": round(regs[0] * 0.1, 1),   # 33049
            "mppt_1_current": round(regs[1] * 0.1, 1),   # 33050
            "mppt_2_voltage": round(regs[2] * 0.1, 1),   # 33051
            "mppt_2_current": round(regs[3] * 0.1, 1),   # 33052
            "mppt_3_voltage": round(regs[4] * 0.1, 1),   # 33053
            "mppt_3_current": round(regs[5] * 0.1, 1),   # 33054
            "mppt_4_voltage": round(regs[6] * 0.1, 1),   # 33055
            "mppt_4_current": round(regs[7] * 0.1, 1),   # 33056
            "p_dc_w": self._convert(regs[8:10], "uint32") or 0, # 33057~33058
        }
        return data

    def read_string(self) -> Dict[str, Any]:
        """Tương thích interface: gán dòng điện string từ MPPT 1..4."""
        dc = self.read_dc()
        return {
            "string_1_current": dc.get("mppt_1_current", 0.0),
            "string_2_current": dc.get("mppt_2_current", 0.0),
            "string_3_current": dc.get("mppt_3_current", 0.0),
            "string_4_current": dc.get("mppt_4_current", 0.0),
        }

    def read_stat(self) -> Dict[str, Any]:
        """Đọc sản lượng ngày và tổng tích lũy: khối 33029 ~ 33036 (7 thanh ghi)."""
        regs = self._read_input_block(33029, 7)
        if not regs or len(regs) < 7:
            return {}

        return {
            "e_total": float(self._convert(regs[0:2], "uint32") or 0), # 33029~33030 (1 kWh)
            "e_daily": round(regs[6] * 0.1, 1),                        # 33035 (0.1 kWh)
        }

    def read_states_and_faults(self) -> Dict[str, Any]:
        """Đọc trạng thái hoạt động và cảnh báo: 33095, 33121, 33070, 33339."""
        data: Dict[str, Any] = {
            "state_id": 0,
            "fault_code": 0,
            "operating_status": 0,
            "fault_sub_code": 0,
            "inverter_warning": 0,
            "drm_status": 0
        }

        # 33095 ~ 33098 (Inverter Current Status, ..., DRM Status)
        regs = self._read_input_block(33095, 4)
        if regs and len(regs) >= 4:
            st_raw = regs[0]
            data["state_id"] = st_raw
            data["fault_code"] = st_raw if st_raw >= 0x1000 else 0
            data["drm_status"] = regs[3]

        # 33121
        r_status = self._read_input_block(33121, 1)
        if r_status:
            data["operating_status"] = r_status[0]

        # 33070
        r_sub = self._read_input_block(33070, 1)
        if r_sub:
            data["fault_sub_code"] = r_sub[0]

        # 33339
        r_warn = self._read_input_block(33339, 1)
        if r_warn:
            data["inverter_warning"] = r_warn[0]

        return data

    def read_power(self) -> int:
        """Đọc công suất tác dụng Inverter (Watts) phục vụ cấp phát Zero Export."""
        regs = self._read_input_block(33079, 2)
        val = self._convert(regs, "sint32")
        return int(val) if val is not None else 0

    def read_all(self) -> Dict[str, Any]:
        """Đọc toàn bộ số liệu Inverter gom thành 1 dictionary tổng hợp."""
        data = {}
        data.update(self.read_info())
        data.update(self.read_ac())
        data.update(self.read_dc())
        data.update(self.read_string())
        data.update(self.read_stat())
        data.update(self.read_states_and_faults())
        return data

    # =========================================================
    # ================= POWER CONTROL (ZERO EXPORT) ===========
    # =========================================================

    def enable_power_limit(self, enable: bool) -> bool:
        """
        Bật/Tắt chế độ hạn chế phát ngược lưới (EPM / Anti-Reverse-Flow).
        Thanh ghi 43073 (Meter/CT Placement & EPM Setting), BIT04 là EPM switch.
        """
        try:
            # Đọc giá trị hiện tại của thanh ghi 43073 (FC03)
            res = self.transport.read_holding_registers(address=43073, count=1, slave=self.slave_id)
            curr_val = 0
            if res and not (hasattr(res, "isError") and res.isError()):
                curr_val = res.registers[0]

            if enable:
                new_val = curr_val | (1 << 4)  # Bật BIT04
            else:
                new_val = curr_val & ~(1 << 4) # Tắt BIT04

            w_res = self.transport.write_register(address=43073, value=new_val, slave=self.slave_id)
            return bool(w_res and not (hasattr(w_res, "isError") and w_res.isError()))
        except Exception as e:
            logger.error(f"[Solis S6] enable_power_limit failed: {e}")
            return False

    def write_power_limit_kw(self, kw: float) -> bool:
        """
        Ghi giới hạn công suất phát ngược (kW).
        Thanh ghi 43074: EPM Backflow Power Setting (Scale: 100W/unit -> value = kw * 10).
        """
        try:
            val_units = max(0, int(kw * 10))
            res = self.transport.write_register(address=43074, value=val_units, slave=self.slave_id)
            return bool(res and not (hasattr(res, "isError") and res.isError()))
        except Exception as e:
            logger.error(f"[Solis S6] write_power_limit_kw failed: {e}")
            return False

    def write_power_limit_percent(self, percent: float) -> bool:
        """
        Giới hạn công suất theo tỷ lệ phần trăm (0..100%).
        Solis S6 hỗ trợ qua thanh ghi điều khiển từ xa 44112 (PV power-limit percent, scale 100 <-> 1%).
        """
        try:
            val_raw = max(0, min(10000, int(percent * 100)))
            res = self.transport.write_register(address=44112, value=val_raw, slave=self.slave_id)
            return bool(res and not (hasattr(res, "isError") and res.isError()))
        except Exception as e:
            logger.error(f"[Solis S6] write_power_limit_percent failed: {e}")
            return False

    def set_power_kw(self, kw: float) -> bool:
        """Alias tương thích cho ControlService và ZeroExportService."""
        return self.write_power_limit_kw(kw)

    def reset_power_limit(self) -> bool:
        """Hủy giới hạn công suất, trả Inverter về chế độ hoạt động bình thường 100%."""
        p_ok = self.write_power_limit_percent(100.0)
        e_ok = self.enable_power_limit(False)
        return p_ok or e_ok



class Soliss6eh3p10k(Soliss6eh3p):
    """Driver chuyên biệt cho Solis S6-EH3P10K."""
    def __init__(self, transport, slave_id: int = 1):
        super().__init__(transport, slave_id=slave_id)
        self.model = "S6_EH3P10K"


# Aliases để hệ thống nạp động tự nhận dạng
Soliss6_eh3p = Soliss6eh3p
Soliss6_eh3p10k = Soliss6eh3p10k
Soliss6eh3p10k = Soliss6eh3p10k
SolisS6EH3P = Soliss6eh3p
Solis_S6_EH3P = Soliss6eh3p
