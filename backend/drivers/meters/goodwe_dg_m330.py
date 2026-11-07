"""
backend/drivers/goodwe_dg_m330.py — Driver cho Smart Meter GoodWe DG_M330.
Hỗ trợ đọc dữ liệu tức thời và điện năng tích lũy 2 chiều qua Modbus RTU/TCP bằng Function Code 03.
Tham chiếu: Ezlogger MODBUS Interface Description V1.0, Table 2-9 Smart Meter Register Definition.
"""

import logging
from typing import Dict, Any, Optional
from backend.drivers.meters.base import MeterDriverBase

logger = logging.getLogger(__name__)


class MeterGoodwedgm330(MeterDriverBase):
    """
    Driver cho Smart Meter GoodWe DG_M330 (3 pha).
    Sử dụng Function Code 03 (Holding Registers).
    """

    # GoodWe Smart Meter sử dụng FC03 cho các thanh ghi đo lường
    read_function = "holding"

    register_map: Dict[str, Dict[str, Any]] = {
        # === NHÓM 1: ĐIỆN ÁP PHA (U32, Gain 100 -> Scale 0.01 V) ===
        "v_a":          {"address": 1665, "count": 2, "type": "u32", "scale": 0.01, "unit": "V"},
        "v_b":          {"address": 1667, "count": 2, "type": "u32", "scale": 0.01, "unit": "V"},
        "v_c":          {"address": 1669, "count": 2, "type": "u32", "scale": 0.01, "unit": "V"},

        # === NHÓM 2: DÒNG ĐIỆN PHA (U32, Gain 100 -> Scale 0.01 A) ===
        "i_a":          {"address": 1671, "count": 2, "type": "u32", "scale": 0.01, "unit": "A"},
        "i_b":          {"address": 1673, "count": 2, "type": "u32", "scale": 0.01, "unit": "A"},
        "i_c":          {"address": 1675, "count": 2, "type": "u32", "scale": 0.01, "unit": "A"},

        # === NHÓM 3: CÔNG SUẤT TÁC DỤNG (S32, Gain 1000 kW -> Scale 1.0 W) ===
        # Giá trị raw = P_kW * 1000. Do CacheDB quy chuẩn công suất đơn vị W:
        # P_W = P_kW * 1000 = raw * 1.0
        "p_a":          {"address": 1677, "count": 2, "type": "s32", "scale": 1.0, "unit": "W"},
        "p_b":          {"address": 1679, "count": 2, "type": "s32", "scale": 1.0, "unit": "W"},
        "p_c":          {"address": 1681, "count": 2, "type": "s32", "scale": 1.0, "unit": "W"},
        "p_total":      {"address": 1683, "count": 2, "type": "s32", "scale": 1.0, "unit": "W"},

        # === NHÓM 4: CÔNG SUẤT PHẢN KHÁNG (S32, Gain 1000 kVar -> Scale 1.0 VAr) ===
        "q_a":          {"address": 1685, "count": 2, "type": "s32", "scale": 1.0, "unit": "VAr"},
        "q_b":          {"address": 1687, "count": 2, "type": "s32", "scale": 1.0, "unit": "VAr"},
        "q_c":          {"address": 1689, "count": 2, "type": "s32", "scale": 1.0, "unit": "VAr"},
        "q_total":      {"address": 1691, "count": 2, "type": "s32", "scale": 1.0, "unit": "VAr"},

        # === NHÓM 5: CÔNG SUẤT BIỂU KIẾN (U32, Gain 1000 kVA -> Scale 1.0 VA) ===
        "s_a":          {"address": 1693, "count": 2, "type": "u32", "scale": 1.0, "unit": "VA"},
        "s_b":          {"address": 1695, "count": 2, "type": "u32", "scale": 1.0, "unit": "VA"},
        "s_c":          {"address": 1697, "count": 2, "type": "u32", "scale": 1.0, "unit": "VA"},
        "s_total":      {"address": 1699, "count": 2, "type": "u32", "scale": 1.0, "unit": "VA"},

        # === NHÓM 6: HỆ SỐ CÔNG SUẤT (S32, Gain 1000 -> Scale 0.001) ===
        "pf_a":         {"address": 1701, "count": 2, "type": "s32", "scale": 0.001, "unit": ""},
        "pf_b":         {"address": 1703, "count": 2, "type": "s32", "scale": 0.001, "unit": ""},
        "pf_c":         {"address": 1705, "count": 2, "type": "s32", "scale": 0.001, "unit": ""},
        "pf":           {"address": 1707, "count": 2, "type": "s32", "scale": 0.001, "unit": ""},

        # === NHÓM 7: TẦN SỐ LƯỚI (U32, Gain 100 -> Scale 0.01 Hz) ===
        "f":            {"address": 1709, "count": 2, "type": "u32", "scale": 0.01, "unit": "Hz"},

        # === NHÓM 8: ĐIỆN NĂNG TÍCH LŨY 2 CHIỀU (U64, Gain 1000 -> Scale 0.001 kWh / kVArh) ===
        "e_pt_export":  {"address": 1723, "count": 4, "type": "u64", "scale": 0.001, "unit": "kWh"},
        "e_pt_import":  {"address": 1739, "count": 4, "type": "u64", "scale": 0.001, "unit": "kWh"},
        "e_qt_export":  {"address": 1755, "count": 4, "type": "u64", "scale": 0.001, "unit": "kVArh"},
        "e_qt_import":  {"address": 1771, "count": 4, "type": "u64", "scale": 0.001, "unit": "kVArh"},
    }


# Alias class để tương thích dynamic import hoa thường
MeterGoodWeDGM330 = MeterGoodwedgm330

