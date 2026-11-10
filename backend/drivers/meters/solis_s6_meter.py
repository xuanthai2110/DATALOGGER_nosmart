"""
backend/drivers/meters/solis_s6_meter.py — Driver cho Smart Meter & Đo lường lưới đọc qua biến tần Solis Hybrid S6.
Đọc trực tiếp dữ liệu đo đếm lưới (Grid Meter/CT) và dữ liệu phụ tải (Load/Backup) từ Solis Hybrid.

Tham chiếu: Modbus RTU Communication Protocol for Energy Storage Inverters Ver3.4.
Sử dụng FC04 (Read Input Registers) dải 33251 ~ 33286.
"""

import logging
from typing import Dict, Any, Optional, List
from backend.drivers.meters.base import MeterDriverBase

logger = logging.getLogger(__name__)


class MeterSoliss6meter(MeterDriverBase):
    """
    Driver Smart Meter Solis S6 (3 pha).
    Đo lường điểm đấu nối lưới (P_grid, Q, S, V, I, PF, Freq, E_import, E_export)
    và công suất phụ tải tiêu thụ phục vụ giải thuật Zero Export.
    """

    # Solis lưu trữ số liệu đo đếm tại Input Registers (FC04)
    read_function = "input"

    register_map: Dict[str, Dict[str, Any]] = {
        # === NHÓM 1: ĐIỆN ÁP PHA LƯỚI (0.1 V) ===
        "v_a":          {"address": 33251, "count": 1, "type": "uint16", "scale": 0.1,  "unit": "V"},
        "v_b":          {"address": 33253, "count": 1, "type": "uint16", "scale": 0.1,  "unit": "V"},
        "v_c":          {"address": 33255, "count": 1, "type": "uint16", "scale": 0.1,  "unit": "V"},

        # === NHÓM 2: DÒNG ĐIỆN PHA LƯỚI (0.01 A) ===
        "i_a":          {"address": 33252, "count": 1, "type": "uint16", "scale": 0.01, "unit": "A"},
        "i_b":          {"address": 33254, "count": 1, "type": "uint16", "scale": 0.01, "unit": "A"},
        "i_c":          {"address": 33256, "count": 1, "type": "uint16", "scale": 0.01, "unit": "A"},

        # === NHÓM 3: CÔNG SUẤT TÁC DỤNG TỪNG PHA (1.0 W) ===
        "p_a":          {"address": 33257, "count": 2, "type": "int32",  "scale": 1.0,  "unit": "W"},
        "p_b":          {"address": 33259, "count": 2, "type": "int32",  "scale": 1.0,  "unit": "W"},
        "p_c":          {"address": 33261, "count": 2, "type": "int32",  "scale": 1.0,  "unit": "W"},

        # === NHÓM 4: TỔNG CÔNG SUẤT ĐIỂM ĐẤU NỐI LƯỚI (P_TOTAL) ===
        # Dương: phát lên lưới (Feed-in), Âm: mua điện từ lưới (Import)
        "p_total":      {"address": 33263, "count": 2, "type": "int32",  "scale": 1.0,  "unit": "W"},

        # === NHÓM 5: CÔNG SUẤT PHẢN KHÁNG & BIỂU KIẾN ===
        "q_total":      {"address": 33271, "count": 2, "type": "int32",  "scale": 1.0,  "unit": "VAr"},
        "s_total":      {"address": 33279, "count": 2, "type": "int32",  "scale": 1.0,  "unit": "VA"},

        # === NHÓM 6: HỆ SỐ CÔNG SUẤT & TẦN SỐ ===
        "pf":           {"address": 33281, "count": 1, "type": "int16",  "scale": 0.01, "unit": ""},
        "freq":         {"address": 33282, "count": 1, "type": "uint16", "scale": 0.01, "unit": "Hz"},

        # === NHÓM 7: ĐIỆN NĂNG 2 CHIỀU LŨY KẾ (Scale: 0.01 kWh -> 100 <-> 1 kWh) ===
        "e_pt_import":  {"address": 33283, "count": 2, "type": "uint32", "scale": 0.01, "unit": "kWh"},
        "e_pt_export":  {"address": 33285, "count": 2, "type": "uint32", "scale": 0.01, "unit": "kWh"},
    }

    def read_all(self) -> Dict[str, Any]:
        """
        Đọc tối ưu hóa theo Lô (Batch Read):
        1. Đọc khối Grid Meter: 33251 ~ 33286 (36 thanh ghi)
        2. Đọc khối Phụ tải tiêu thụ: 33147 ~ 33179
        """
        result = {}

        # 1. Đọc khối Grid Meter (33251 ~ 33286)
        try:
            res = self.transport.read_input_registers(address=33251, count=36, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                regs = res.registers
                # Map theo offset trong khối 36 thanh ghi (start = 33251)
                result["v_a"] = round(regs[0] * 0.1, 1)          # 33251
                result["i_a"] = round(regs[1] * 0.01, 2)         # 33252
                result["v_b"] = round(regs[2] * 0.1, 1)          # 33253
                result["i_b"] = round(regs[3] * 0.01, 2)         # 33254
                result["v_c"] = round(regs[4] * 0.1, 1)          # 33255
                result["i_c"] = round(regs[5] * 0.01, 2)         # 33256

                # P từng pha (sint32)
                result["p_a"] = self._decode_s32(regs[6], regs[7])
                result["p_b"] = self._decode_s32(regs[8], regs[9])
                result["p_c"] = self._decode_s32(regs[10], regs[11])

                # P_total, Q_total, S_total
                result["p_total"] = self._decode_s32(regs[12], regs[13]) # 33263~33264
                result["q_total"] = self._decode_s32(regs[20], regs[21]) # 33271~33272
                result["s_total"] = self._decode_s32(regs[28], regs[29]) # 33279~33280

                # PF & Freq
                pf_raw = regs[30]
                result["pf"] = round((pf_raw - 65536 if pf_raw >= 32768 else pf_raw) * 0.01, 2)
                f_val = round(regs[31] * 0.01, 2)
                result["freq"] = f_val
                result["f"] = f_val  # Đồng bộ key 'f' cho CacheDB và GridLoadService

                # Điện năng 2 chiều
                result["e_pt_import"] = round(((regs[32] << 16) | regs[33]) * 0.01, 2)
                result["e_pt_export"] = round(((regs[34] << 16) | regs[35]) * 0.01, 2)
            else:
                logger.debug(f"[Solis S6 Meter] Failed to read grid block 33251..33286: {res}")
        except Exception as e:
            logger.debug(f"[Solis S6 Meter] Exception reading grid block: {e}")

        # 2. Đọc bổ sung công suất phụ tải (Home Load & Backup Load)
        try:
            r_load = self.transport.read_input_registers(address=33147, count=2, slave=self.slave_id)
            if r_load and not (hasattr(r_load, "isError") and r_load.isError()):
                result["p_load_w"] = float(r_load.registers[0])
                bk_raw = r_load.registers[1]
                result["p_backup_w"] = float(bk_raw - 65536 if bk_raw >= 32768 else bk_raw)
        except Exception as e:
            logger.debug(f"[Solis S6 Meter] Exception reading load power (33147..33148): {e}")

        # 3. Đọc bổ sung điện năng phụ tải (Load Total & Daily Power Consumption)
        try:
            r_energy = self.transport.read_input_registers(address=33177, count=3, slave=self.slave_id)
            if r_energy and not (hasattr(r_energy, "isError") and r_energy.isError()):
                regs_e = r_energy.registers
                result["e_load_total"] = float((regs_e[0] << 16) | regs_e[1]) # 33177~33178 (1 kWh)
                result["e_load_daily"] = round(regs_e[2] * 0.1, 2)            # 33179 (0.1 kWh)
        except Exception as e:
            logger.debug(f"[Solis S6 Meter] Exception reading load energy (33177..33179): {e}")

        return result

    @staticmethod
    def _decode_s32(high: int, low: int) -> int:
        val = (high << 16) | low
        return val - 4294967296 if val >= 2147483648 else val

    def read_serial_number(self) -> Optional[str]:
        """Đọc SN Inverter để định danh đồng hồ đi kèm."""
        try:
            res = self.transport.read_input_registers(address=33004, count=16, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                raw_bytes = bytearray()
                for reg in res.registers:
                    raw_bytes.append((reg >> 8) & 0xFF)
                    raw_bytes.append(reg & 0xFF)
                sn = "".join(chr(b) for b in raw_bytes if 32 <= b <= 126).strip()
                return f"{sn}_METER" if sn else None
        except Exception as e:
            logger.debug(f"[Solis S6 Meter] read_serial_number error: {e}")
        return None


# Alias hỗ trợ dynamic loader
MeterSoliss6eh3p = MeterSoliss6meter
MeterSoliss6eh3p10k = MeterSoliss6meter
MeterSoliss6eh3p999k10nvydh = MeterSoliss6meter
MeterSoliss6eh3pmeter = MeterSoliss6meter
