"""
backend/drivers/meter_base.py — Base driver cho thiết bị đo lường Meter.

Meter đọc dữ liệu tại điểm đấu nối lưới qua Modbus RTU/TCP.
Các driver cụ thể (Acrel, Eastron, Schneider, Goodwe...) kế thừa class này
và điền register_map theo datasheet của hãng.
"""

import math
import struct
import logging
from typing import Dict, Optional, Any

logger = logging.getLogger(__name__)


class MeterDriverBase:
    """
    Base class cho tất cả meter driver.

    Subclass cần override `register_map` với các thanh ghi cụ thể theo hãng.
    Mỗi entry trong register_map:
        "field_name": {
            "address": <int>,       # Địa chỉ thanh ghi bắt đầu
            "count": <int>,         # Số thanh ghi cần đọc (thường 2 cho float)
            "type": "float32" | "uint16" | "int16" | "uint32" | "int32" | "uint64" | "int64",
            "scale": <float>,       # Hệ số nhân (mặc định 1.0)
            "unit": <str>,          # Đơn vị (kW, kVAr, V, A, Hz...)
        }
    """

    # ===== REGISTER MAP (User sẽ điền cho từng hãng) =====
    register_map: Dict[str, Dict[str, Any]] = {
        # --- Công suất biểu kiến (S) ---
        "s_total":      {"address": 0,  "count": 2, "type": "float32", "scale": 1.0, "unit": "kVA"},
        "s_a":          {"address": 2,  "count": 2, "type": "float32", "scale": 1.0, "unit": "kVA"},
        "s_b":          {"address": 4,  "count": 2, "type": "float32", "scale": 1.0, "unit": "kVA"},
        "s_c":          {"address": 6,  "count": 2, "type": "float32", "scale": 1.0, "unit": "kVA"},
        
        # --- Công suất tác dụng (P) ---
        "p_total":      {"address": 8,  "count": 2, "type": "float32", "scale": 1.0, "unit": "kW"},
        "p_a":          {"address": 10, "count": 2, "type": "float32", "scale": 1.0, "unit": "kW"},
        "p_b":          {"address": 12, "count": 2, "type": "float32", "scale": 1.0, "unit": "kW"},
        "p_c":          {"address": 14, "count": 2, "type": "float32", "scale": 1.0, "unit": "kW"},
        
        # --- Công suất phản kháng (Q) ---
        "q_total":      {"address": 16, "count": 2, "type": "float32", "scale": 1.0, "unit": "kVAr"},
        "q_a":          {"address": 18, "count": 2, "type": "float32", "scale": 1.0, "unit": "kVAr"},
        "q_b":          {"address": 20, "count": 2, "type": "float32", "scale": 1.0, "unit": "kVAr"},
        "q_c":          {"address": 22, "count": 2, "type": "float32", "scale": 1.0, "unit": "kVAr"},
        
        # --- Điện áp pha (V_phase) ---
        "v_a":          {"address": 24, "count": 2, "type": "float32", "scale": 1.0, "unit": "V"},
        "v_b":          {"address": 26, "count": 2, "type": "float32", "scale": 1.0, "unit": "V"},
        "v_c":          {"address": 28, "count": 2, "type": "float32", "scale": 1.0, "unit": "V"},
        "v_phase_avg":  {"address": 30, "count": 2, "type": "float32", "scale": 1.0, "unit": "V"},

        # --- Điện áp dây (V_line) ---
        "v_ab":         {"address": 32, "count": 2, "type": "float32", "scale": 1.0, "unit": "V"},
        "v_bc":         {"address": 34, "count": 2, "type": "float32", "scale": 1.0, "unit": "V"},
        "v_ca":         {"address": 36, "count": 2, "type": "float32", "scale": 1.0, "unit": "V"},
        "v_line_avg":   {"address": 38, "count": 2, "type": "float32", "scale": 1.0, "unit": "V"},

        # --- Dòng điện (I) ---
        "i_a":          {"address": 40, "count": 2, "type": "float32", "scale": 1.0, "unit": "A"},
        "i_b":          {"address": 42, "count": 2, "type": "float32", "scale": 1.0, "unit": "A"},
        "i_c":          {"address": 44, "count": 2, "type": "float32", "scale": 1.0, "unit": "A"},
        "i_avg":        {"address": 46, "count": 2, "type": "float32", "scale": 1.0, "unit": "A"},

        # --- Hệ số công suất & Tần số ---
        "pf":           {"address": 48, "count": 2, "type": "float32", "scale": 1.0, "unit": ""},
        "pf_a":         {"address": 50, "count": 2, "type": "float32", "scale": 1.0, "unit": ""},
        "pf_b":         {"address": 52, "count": 2, "type": "float32", "scale": 1.0, "unit": ""},
        "pf_c":         {"address": 54, "count": 2, "type": "float32", "scale": 1.0, "unit": ""},
        "f":            {"address": 56, "count": 2, "type": "float32", "scale": 1.0, "unit": "Hz"},

        # --- Sản lượng TRONG NGÀY (Today) ---
        "exp_st_today": {"address": 58, "count": 2, "type": "float32", "scale": 1.0, "unit": "kVAh"},
        "exp_pt_today": {"address": 60, "count": 2, "type": "float32", "scale": 1.0, "unit": "kWh"},
        "exp_qt_today": {"address": 62, "count": 2, "type": "float32", "scale": 1.0, "unit": "kVArh"},
        "imp_st_today": {"address": 64, "count": 2, "type": "float32", "scale": 1.0, "unit": "kVAh"},
        "imp_pt_today": {"address": 66, "count": 2, "type": "float32", "scale": 1.0, "unit": "kWh"},
        "imp_qt_today": {"address": 68, "count": 2, "type": "float32", "scale": 1.0, "unit": "kVArh"},

        # --- Tổng sản lượng lũy kế (Lifetime) ---
        "e_pt_import":  {"address": 70, "count": 2, "type": "float32", "scale": 1.0, "unit": "kWh"},
        "e_pt_export":  {"address": 72, "count": 2, "type": "float32", "scale": 1.0, "unit": "kWh"},
        "e_qt_import":  {"address": 74, "count": 2, "type": "float32", "scale": 1.0, "unit": "kVArh"},
        "e_qt_export":  {"address": 76, "count": 2, "type": "float32", "scale": 1.0, "unit": "kVArh"},
        "e_st_import":  {"address": 78, "count": 2, "type": "float32", "scale": 1.0, "unit": "kVAh"},
        "e_st_export":  {"address": 80, "count": 2, "type": "float32", "scale": 1.0, "unit": "kVAh"},
    }

    # Đọc input registers (FC04) hay holding registers (FC03)?
    read_function = "input"  # "input" = FC04, "holding" = FC03

    def __init__(self, transport, slave_id: int = 1):
        """
        Args:
            transport: ModbusTCP hoặc ModbusRTU instance.
            slave_id: Địa chỉ slave Modbus của meter.
        """
        self.transport = transport
        self.slave_id = slave_id

    def _read_registers(self, address: int, count: int):
        """Đọc thanh ghi theo read_function (FC03 hoặc FC04)."""
        if self.read_function == "input":
            return self.transport.read_input_registers(address, count, slave=self.slave_id)
        else:
            return self.transport.read_holding_registers(address, count, slave=self.slave_id)

    def _decode_value(self, registers, reg_type: str, scale: float = 1.0) -> Optional[float]:
        """Decode giá trị từ registers theo kiểu dữ liệu."""
        try:
            rt = reg_type.lower()
            if rt == "float32" and len(registers) >= 2:
                raw = struct.pack(">HH", registers[0], registers[1])
                value = struct.unpack(">f", raw)[0]
                return round(value * scale, 4)
            elif rt in ("uint16", "u16") and len(registers) >= 1:
                return round(registers[0] * scale, 4)
            elif rt in ("int16", "s16") and len(registers) >= 1:
                val = registers[0]
                if val >= 0x8000:
                    val -= 0x10000
                return round(val * scale, 4)
            elif rt in ("uint32", "u32") and len(registers) >= 2:
                val = (registers[0] << 16) | registers[1]
                return round(val * scale, 4)
            elif rt in ("int32", "s32") and len(registers) >= 2:
                val = (registers[0] << 16) | registers[1]
                if val >= 0x80000000:
                    val -= 0x100000000
                return round(val * scale, 4)
            elif rt in ("uint64", "u64") and len(registers) >= 4:
                val = (registers[0] << 48) | (registers[1] << 32) | (registers[2] << 16) | registers[3]
                return round(val * scale, 4)
            elif rt in ("int64", "s64") and len(registers) >= 4:
                val = (registers[0] << 48) | (registers[1] << 32) | (registers[2] << 16) | registers[3]
                if val >= 0x8000000000000000:
                    val -= 0x10000000000000000
                return round(val * scale, 4)
        except Exception as e:
            logger.warning(f"[MeterDriver] Decode error: {e}")
        return None

    def read_serial_number(self) -> Optional[str]:
        """
        Đọc Serial Number nếu có thanh ghi tương ứng.
        Nếu không có, trả về None.
        """
        if "serial" in self.register_map:
            reg_info = self.register_map["serial"]
            try:
                response = self._read_registers(reg_info["address"], reg_info["count"])
                if not response.isError():
                    # Decode serial tùy theo type (có thể là float32 chứa số, hoặc string)
                    if reg_info.get("type") == "string":
                        # Giả định string ASCII
                        raw = response.registers
                        chars = []
                        for r in raw:
                            chars.append(chr(r >> 8))
                            chars.append(chr(r & 0xFF))
                        return "".join(chars).strip('\x00').strip()
                    else:
                        val = self._decode_value(response.registers, reg_info.get("type", "float32"))
                        return str(int(val)) if val is not None else None
            except Exception as e:
                logger.warning(f"[MeterDriver] Error reading serial: {e}")
        return None

    def read_all(self) -> Optional[Dict[str, float]]:
        """
        Đọc toàn bộ dữ liệu meter theo register_map.

        Returns:
            dict với các key chuẩn hóa:
                p_total, q_total, s_total,
                v_a, v_b, v_c, v_ab, v_bc, v_ca,
                i_a, i_b, i_c,
                pf, pf_a, pf_b, pf_c, f,
                e_import, e_export
            hoặc None nếu đọc thất bại.
        """
        result = {}
        error_count = 0

        for field_name, reg_info in self.register_map.items():
            try:
                response = self._read_registers(reg_info["address"], reg_info["count"])
                if response.isError():
                    logger.warning(
                        "[MeterDriver] Read error field=%s addr=%s slave=%s: %s",
                        field_name, reg_info["address"], self.slave_id, response,
                    )
                    result[field_name] = None
                    error_count += 1
                    continue

                value = self._decode_value(
                    response.registers,
                    reg_info.get("type", "float32"),
                    reg_info.get("scale", 1.0),
                )
                result[field_name] = value

            except Exception as e:
                logger.warning("[MeterDriver] Exception reading %s: %s", field_name, e)
                result[field_name] = None
                error_count += 1

        if error_count == len(self.register_map):
            logger.error("[MeterDriver] All reads failed for slave %s", self.slave_id)
            return None

        # 2. Tính toán các trường ảo (Virtual Fields) để bù đắp dữ liệu thiếu
        result = self._compute_virtual_fields(result)
        return result

    def _compute_virtual_fields(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Tính toán bù các giá trị thiếu dựa trên các giá trị đã có. Giữ None nếu không có dữ liệu."""

        # --- 1. Tính toán Total nếu có các pha A, B, C ---
        for prefix in ['p', 'q', 's']:
            total_key = f"{prefix}_total"
            if data.get(total_key) is None:
                valid_phases = [data.get(f"{prefix}_{ph}") for ph in ['a', 'b', 'c'] if data.get(f"{prefix}_{ph}") is not None]
                if valid_phases:
                    data[total_key] = round(sum(valid_phases), 4)

        # --- 2. Tính toán S nếu có P và Q ---
        for suffix in ['total', 'a', 'b', 'c']:
            s_key = f"s_{suffix}"
            if data.get(s_key) is None:
                p = data.get(f"p_{suffix}")
                q = data.get(f"q_{suffix}")
                if p is not None or q is not None:
                    p_val = p or 0.0
                    q_val = q or 0.0
                    if p_val != 0 or q_val != 0:
                        data[s_key] = round(math.sqrt(p_val**2 + q_val**2), 4)

        # --- 3. Tính toán PF nếu có P và S ---
        for suffix in ['total', 'a', 'b', 'c']:
            pf_key = "pf" if suffix == 'total' else f"pf_{suffix}"
            if data.get(pf_key) is None:
                p = data.get(f"p_{suffix}")
                s = data.get(f"s_{suffix}")
                if p is not None and s is not None and s > 0:
                    data[pf_key] = round(abs(p) / s, 4)

        # --- 4. Tính toán Averages ---
        if data.get("v_phase_avg") is None:
            valid_v = [data.get(k) for k in ["v_a", "v_b", "v_c"] if data.get(k) is not None]
            if valid_v:
                data["v_phase_avg"] = round(sum(valid_v) / len(valid_v), 2)
            
        if data.get("i_avg") is None:
            valid_i = [data.get(k) for k in ["i_a", "i_b", "i_c"] if data.get(k) is not None]
            if valid_i:
                data["i_avg"] = round(sum(valid_i) / len(valid_i), 4)

        # --- 5. Chuyển đổi V pha sang V dây (nếu có đủ 3 pha nhưng thiếu V dây) ---
        if data.get("v_ab") is None and data.get("v_a") is not None and data.get("v_b") is not None and data.get("v_c") is not None:
            sqrt3 = math.sqrt(3)
            data["v_ab"] = round(data["v_a"] * sqrt3, 2)
            data["v_bc"] = round(data["v_b"] * sqrt3, 2)
            data["v_ca"] = round(data["v_c"] * sqrt3, 2)
            data["v_line_avg"] = round((data["v_ab"] + data["v_bc"] + data["v_ca"]) / 3.0, 2)

        return data
