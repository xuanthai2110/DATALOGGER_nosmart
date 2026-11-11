"""
backend/drivers/meters/huawei_smartlogger_meter.py — Driver cho Power Meter đọc qua Huawei SmartLogger.

Đọc dữ liệu đo lường công tơ đấu nối qua cổng Modbus TCP (port 502) của Huawei SmartLogger
bằng Function Code 03 (Read Holding Registers), Logic Device ID = địa chỉ RS485 của Power Meter.

Tham chiếu: SmartLogger ModBus Interface Definitions (Issue 43, 2023-10-21),
Mục 3.4 (Table 3-5: Register Definitions for the Power Meter, dải 32260 ~ 32361).

Quy ước dấu (khớp thực tế SmartLogger với Meter access direction = Positive và chuẩn mặc định hệ thống):
    - SmartLogger trả dấu (+) cho công suất mua từ lưới (Import), (-) cho công suất phát lên lưới (Export),
      giữ nguyên không đảo dấu để khớp mặc định GRID / GRID_TO_LOAD và Zero Export GRID_SIDE.
    - Điện năng 2 chiều:
      * 32357 (Positive active electricity)   -> e_pt_import (kWh, >= 0)
      * 32349 (Negative active electricity)   -> e_pt_export (kWh, >= 0)
      * 32361 (Positive reactive electricity) -> e_qt_import (kVArh, >= 0)
      * 32353 (Negative reactive electricity) -> e_qt_export (kVArh, >= 0)
"""

import logging
from typing import Dict, Any, Optional, List, Tuple
from backend.drivers.meters.base import MeterDriverBase

logger = logging.getLogger(__name__)


class MeterHuaweismartloggermeter(MeterDriverBase):
    """
    Driver Power Meter kết nối qua Huawei SmartLogger (3 pha, Modbus TCP FC03).
    """

    # SmartLogger chỉ hỗ trợ Function Code 03 cho các thanh ghi đo lường RO (Mục 3 & 5.3.1)
    read_function = "holding"

    # Khối đọc liên tiếp tối ưu (tối đa 125 thanh ghi/request theo mục 5.3.3.1)
    _BATCH_BLOCKS: Tuple[Tuple[int, int], ...] = (
        (32260, 29),  # 32260 ~ 32288: V_phase, V_line, I_phase, P_total, Q_total, PF, S_total
        (32335, 30),  # 32335 ~ 32364: P_a/b/c và các thanh ghi điện năng 64-bit
    )

    # Các trường luôn không âm (sản lượng tích lũy & công suất biểu kiến)
    _NON_NEGATIVE_FIELDS = frozenset({
        "s_total",
        "e_pt_total",
        "e_qt_total",
        "e_pt_import",
        "e_qt_import",
        "e_pt_export",
        "e_qt_export",
    })

    # Giá trị sentinel biểu thị thanh ghi không hợp lệ / chưa có dữ liệu của Huawei
    _SENTINEL_BY_TYPE: Dict[str, int] = {
        "uint16": 0xFFFF,
        "u16": 0xFFFF,
        "int16": 0x7FFF,
        "s16": 0x7FFF,
        "uint32": 0xFFFFFFFF,
        "u32": 0xFFFFFFFF,
        "int32": 0x7FFFFFFF,
        "s32": 0x7FFFFFFF,
        "uint64": 0xFFFFFFFFFFFFFFFF,
        "u64": 0xFFFFFFFFFFFFFFFF,
        "int64": 0x7FFFFFFFFFFFFFFF,
        "s64": 0x7FFFFFFFFFFFFFFF,
    }

    register_map: Dict[str, Dict[str, Any]] = {
        # === NHÓM 1: ĐIỆN ÁP PHA (U32, Gain 100 -> 0.01 V) ===
        "v_a":          {"address": 32260, "count": 2, "type": "uint32", "scale": 0.01, "unit": "V"},
        "v_b":          {"address": 32262, "count": 2, "type": "uint32", "scale": 0.01, "unit": "V"},
        "v_c":          {"address": 32264, "count": 2, "type": "uint32", "scale": 0.01, "unit": "V"},

        # === NHÓM 2: ĐIỆN ÁP DÂY (U32, Gain 100 -> 0.01 V) ===
        "v_ab":         {"address": 32266, "count": 2, "type": "uint32", "scale": 0.01, "unit": "V"},
        "v_bc":         {"address": 32268, "count": 2, "type": "uint32", "scale": 0.01, "unit": "V"},
        "v_ca":         {"address": 32270, "count": 2, "type": "uint32", "scale": 0.01, "unit": "V"},

        # === NHÓM 3: DÒNG ĐIỆN PHA (I32, Gain 10 -> 0.1 A) ===
        "i_a":          {"address": 32272, "count": 2, "type": "int32",  "scale": 0.1,  "unit": "A"},
        "i_b":          {"address": 32274, "count": 2, "type": "int32",  "scale": 0.1,  "unit": "A"},
        "i_c":          {"address": 32276, "count": 2, "type": "int32",  "scale": 0.1,  "unit": "A"},

        # === NHÓM 4: CÔNG SUẤT TỔNG & HỆ SỐ CÔNG SUẤT ===
        # Tài liệu: kW/kVar/kVA với Gain 1000 => giá trị raw tương ứng đơn vị W/VAr/VA (scale 1.0)
        "p_total":      {"address": 32278, "count": 2, "type": "int32",  "scale": 1.0,  "unit": "W"},
        "q_total":      {"address": 32280, "count": 2, "type": "int32",  "scale": 1.0,  "unit": "VAr"},
        "pf":           {"address": 32284, "count": 1, "type": "int16",  "scale": 0.001, "unit": ""},
        "s_total":      {"address": 32287, "count": 2, "type": "int32",  "scale": 1.0,  "unit": "VA"},

        # === NHÓM 5: CÔNG SUẤT TÁC DỤNG TỪNG PHA (I32, Gain 1000 kW -> 1.0 W) ===
        "p_a":          {"address": 32335, "count": 2, "type": "int32",  "scale": 1.0,  "unit": "W"},
        "p_b":          {"address": 32337, "count": 2, "type": "int32",  "scale": 1.0,  "unit": "W"},
        "p_c":          {"address": 32339, "count": 2, "type": "int32",  "scale": 1.0,  "unit": "W"},

        # === NHÓM 6: ĐIỆN NĂNG TÍCH LŨY 2 CHIỀU (I64, 4 reg, Gain 100 -> 0.01 kWh / kVArh) ===
        "e_pt_total":   {"address": 32341, "count": 4, "type": "int64",  "scale": 0.01, "unit": "kWh"},
        "e_qt_total":   {"address": 32345, "count": 4, "type": "int64",  "scale": 0.01, "unit": "kVArh"},
        "e_pt_export":  {"address": 32349, "count": 4, "type": "int64",  "scale": 0.01, "unit": "kWh"},
        "e_qt_export":  {"address": 32353, "count": 4, "type": "int64",  "scale": 0.01, "unit": "kVArh"},
        "e_pt_import":  {"address": 32357, "count": 4, "type": "int64",  "scale": 0.01, "unit": "kWh"},
        "e_qt_import":  {"address": 32361, "count": 4, "type": "int64",  "scale": 0.01, "unit": "kVArh"},
    }

    @classmethod
    def _is_invalid_sentinel(cls, registers: List[int], reg_type: str) -> bool:
        """Kiểm tra thanh ghi thô có phải giá trị invalid sentinel của Huawei hay không."""
        sentinel = cls._SENTINEL_BY_TYPE.get(reg_type.lower())
        if sentinel is None:
            return False

        raw = 0
        for r in registers:
            raw = (raw << 16) | (r & 0xFFFF)
        return raw == sentinel

    def _decode_field(self, field_name: str, registers: List[int], reg_info: Dict[str, Any]) -> Optional[float]:
        """Decode một trường từ slice thanh ghi, lọc sentinel và chuẩn hóa dấu theo hệ thống."""
        reg_type = reg_info.get("type", "int32")
        if self._is_invalid_sentinel(registers, reg_type):
            return None

        val = self._decode_value(registers, reg_type, reg_info.get("scale", 1.0))
        if val is None:
            return None

        if field_name in self._NON_NEGATIVE_FIELDS:
            val = abs(val)
        elif val == 0:
            val = 0.0

        return val

    def _read_fields_individually(self, fields: List[Tuple[str, Dict[str, Any]]], result: Dict[str, Any]) -> int:
        """Fallback đọc từng thanh ghi khi lệnh đọc khối liên tiếp bị thiết bị từ chối."""
        ok_count = 0
        for field_name, reg_info in fields:
            try:
                resp = self._read_registers(reg_info["address"], reg_info["count"])
                if not resp or (hasattr(resp, "isError") and resp.isError()):
                    result[field_name] = None
                    continue

                regs = getattr(resp, "registers", None)
                if not regs or len(regs) < reg_info["count"]:
                    result[field_name] = None
                    continue

                val = self._decode_field(field_name, regs[:reg_info["count"]], reg_info)
                result[field_name] = val
                if val is not None:
                    ok_count += 1
            except Exception as e:
                logger.debug(
                    "[HuaweiSmartLoggerMeter] Individual read failed field=%s addr=%s slave=%s: %s",
                    field_name, reg_info["address"], self.slave_id, e,
                )
                result[field_name] = None
        return ok_count

    def read_all(self) -> Optional[Dict[str, Any]]:
        """
        Đọc dữ liệu Power Meter qua 2 khối liên tiếp (fallback đọc lẻ nếu firmware từ chối vùng Reserved).
        Trả về None nếu toàn bộ các lần đọc đều thất bại.
        """
        result: Dict[str, Any] = {}
        ok_reads = 0

        for start_addr, block_count in self._BATCH_BLOCKS:
            end_addr = start_addr + block_count
            block_fields = [
                (name, info)
                for name, info in self.register_map.items()
                if start_addr <= info["address"] < end_addr
            ]

            try:
                resp = self._read_registers(start_addr, block_count)
                if resp and not (hasattr(resp, "isError") and resp.isError()):
                    regs = getattr(resp, "registers", None) or []
                    if len(regs) >= block_count:
                        for field_name, reg_info in block_fields:
                            offset = reg_info["address"] - start_addr
                            cnt = reg_info["count"]
                            val = self._decode_field(field_name, regs[offset : offset + cnt], reg_info)
                            result[field_name] = val
                        ok_reads += 1
                        continue

                # Firmware trả lỗi Modbus exception (VD: 0x02 qua vùng Reserved) -> fallback đọc lẻ
                logger.debug(
                    "[HuaweiSmartLoggerMeter] Batch %s..%s rejected (slave=%s), falling back to individual reads.",
                    start_addr, end_addr - 1, self.slave_id,
                )
                if self._read_fields_individually(block_fields, result) > 0:
                    ok_reads += 1
            except Exception as e:
                # Lỗi kết nối / timeout tầng transport: không lặp thêm từng thanh ghi để tránh nghẽn chu kỳ poll
                logger.warning(
                    "[HuaweiSmartLoggerMeter] Transport error reading block %s..%s (slave=%s): %s",
                    start_addr, end_addr - 1, self.slave_id, e,
                )
                for field_name, _ in block_fields:
                    result[field_name] = None

        if ok_reads == 0 or all(v is None for v in result.values()):
            logger.error("[HuaweiSmartLoggerMeter] All block reads failed for slave %s", self.slave_id)
            return None

        # Tính các trường ảo bổ sung (v_phase_avg, i_avg, fallback p_total/s_total/pf nếu thiếu)
        result = self._compute_virtual_fields(result)

        # MeterDriverBase._compute_virtual_fields chỉ tính v_line_avg khi v_ab chưa có,
        # nên cần tính bổ sung v_line_avg từ các điện áp dây đã đọc trực tiếp.
        if result.get("v_line_avg") is None:
            valid_vline = [result.get(k) for k in ("v_ab", "v_bc", "v_ca") if result.get(k) is not None]
            if valid_vline:
                result["v_line_avg"] = round(sum(valid_vline) / len(valid_vline), 2)

        return result


# Alias class để tương thích dynamic import hoa thường / model viết gọn
MeterHuaweiSmartLoggerMeter = MeterHuaweismartloggermeter
MeterHuaweismartlogger = MeterHuaweismartloggermeter
