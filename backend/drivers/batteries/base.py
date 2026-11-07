"""
backend/drivers/batteries/base.py — Base Driver cho hệ thống Pin lưu trữ (Battery / BMS).

Quy chuẩn đọc các thông số vận hành của Pin lưu trữ qua Modbus RTU/TCP/CAN.
Dữ liệu trả về từ read_all() khớp hoàn toàn với schema của bảng battery_cache và battery_realtime:
- cycle_count: Số chu kỳ sạc/xả
- e_charge_daily, e_discharge_daily: Điện năng sạc/xả trong ngày (kWh)
- e_charge_total, e_discharge_total: Tổng điện năng sạc/xả tích lũy (kWh)
- inv_batt_u, inv_batt_i, inv_batt_p: Điện áp (V), dòng điện (A), công suất (W) phía Inverter
- bms_batt_u, bms_batt_i, bms_batt_p: Điện áp (V), dòng điện (A), công suất (W) phía BMS
- bms_batt_soc: Tỷ lệ phần trăm dung lượng khả dụng (%)
- bms_batt_soh: Tỷ lệ phần trăm tình trạng sức khỏe pin (%)
- bms_max_charge_i, bms_max_discharge_i: Giới hạn dòng sạc/xả tối đa (A)
- bms_discharge_volt_limit: Ngưỡng điện áp ngắt xả (V)
- bms_state: Trạng thái BMS (STANDBY, CHARGING, DISCHARGING, FAULT, SLEEP)
- bms_min_cell_volt, bms_max_cell_volt: Điện áp cell nhỏ nhất / lớn nhất (V)
- bms_min_cell_temp, bms_max_cell_temp: Nhiệt độ cell nhỏ nhất / lớn nhất (°C)
"""

import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class BatteryDriverBase(ABC):
    """
    Abstract Base Class cho tất cả Battery/BMS drivers.
    Các driver cụ thể (Huawei LUNA2000, BYD Battery-Box, Pylontech, GoodWe Lynx, v.v.)
    sẽ kế thừa class này và hiện thực các phương thức Modbus tương ứng.
    """

    read_function: str = "holding"
    register_map: Dict[str, Dict[str, Any]] = {}

    def __init__(self, transport, slave_id: int):
        self.transport = transport
        self.slave_id = slave_id

    @abstractmethod
    def read_info(self) -> Dict[str, Any]:
        """
        Đọc thông tin định danh của Battery Pack / BMS:
        Trả về dict gồm:
        {
            "serial_number": str,
            "brand": str,
            "model": str,
            "firmware_version": Optional[str],
            "rated_capacity_kwh": Optional[float],
            "is_active": bool
        }
        """
        pass

    @abstractmethod
    def read_all(self) -> Dict[str, Any]:
        """
        Đọc toàn bộ dữ liệu đo lường tức thời của Pin.
        Các key trả về tương thích trực tiếp với battery_cache:
        - cycle_count: float
        - e_charge_daily: float
        - e_discharge_daily: float
        - e_charge_total: float
        - e_discharge_total: float
        - inv_batt_u: float
        - inv_batt_i: float
        - inv_batt_p: float
        - bms_batt_u: float
        - bms_batt_i: float
        - bms_batt_p: float
        - bms_batt_soc: float (0.0 - 100.0)
        - bms_batt_soh: float (0.0 - 100.0)
        - bms_max_charge_i: float
        - bms_max_discharge_i: float
        - bms_discharge_volt_limit: float
        - bms_state: str
        - bms_min_cell_volt: float
        - bms_max_cell_volt: float
        - bms_min_cell_temp: float
        - bms_max_cell_temp: float
        """
        pass

    def read_serial_number(self) -> Optional[str]:
        """Đọc và trả về serial_number của pin."""
        try:
            info = self.read_info() or {}
            return info.get("serial_number")
        except Exception as e:
            logger.warning(f"[BatteryDriverBase] Failed to read serial number: {e}")
            return None

    def read_soc_soh(self) -> Dict[str, Optional[float]]:
        """Hàm tiện ích đọc nhanh SoC và SoH."""
        data = self.read_all() or {}
        return {
            "soc": data.get("bms_batt_soc"),
            "soh": data.get("bms_batt_soh"),
        }
