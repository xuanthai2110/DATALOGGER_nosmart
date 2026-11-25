# drivers/base.py

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List


class BaseDriver(ABC):
    """
    Abstract base class cho tất cả inverter drivers.

    Mỗi hãng inverter phải implement đầy đủ các method dưới đây.
    """

    # =========================================================
    # ===================== INIT ===============================
    # =========================================================

    @abstractmethod
    def __init__(self, transport, slave_id: int): #Khởi tạo driver với transport (Modbus RTU/TCP) và slave ID của inverter.
        pass

    #============khai báo registor của inverter================================

    @abstractmethod
    def register_map(self) -> Dict[str, Any]: #Trả về một dict chứa thông tin về các register của inverter, bao gồm địa chỉ, kiểu dữ liệu, v.v.
        pass

    #================ hàm parse dữ liệu từ raw register sang engineering value =========================
    @abstractmethod
    def parse(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        pass
    # =============Các hàm đọc dữ liệu từ inverter =========================
    @abstractmethod
    def read_ac(self) -> Dict[str, Any]: #Đọc toàn bộ AC data:
        pass

    @abstractmethod
    def read_dc(self) -> Dict[str, Any]: #Đọc toàn bộ DC data:
        pass

    @abstractmethod
    def read_info(self) -> Dict[str, Any]: #Đọc thông tin inverter như model, firmware version, serial number, v.v.
        pass

    @abstractmethod
    def read_string(self) -> Dict[str, Any]: #Đọc dữ liệu từng string :
        pass

    @abstractmethod
    def read_all(self) -> Dict[str, Any]: #Đọc tất cả dữ liệu (AC, DC, info, string) trong một lần gọi.
        pass

    #================ Điều khiển inverter =========================

    @abstractmethod
    def enable_power_limit(self, enable: bool) -> bool: #Bật / tắt chế độ power limit.
        pass

    @abstractmethod
    def write_power_limit_kw(self, kw: float) -> bool: #Ghi giá trị giới hạn công suất (kW).
        pass
    def read_states_and_faults(self) -> Dict[str, Any]: #Đọc trạng thái và lỗi của inverter.
        pass
    def write_power_limit_percent(self, percent: float) -> bool: #Ghi giá trị giới hạn công suất (%).
        pass

    # =========================================================
    # ============ CÀI ĐẶT & ĐIỀU KHIỂN MỞ RỘNG (EXTENDED) ======
    # =========================================================
    # Các hàm bên dưới có triển khai mặc định (non-breaking)
    # Các driver cụ thể ghi đè (override) khi model hỗ trợ.

    # 1. Nhóm Vận hành hệ thống (Lifecycle)
    def startup(self) -> bool:
        """Bật / khởi động biến tần từ xa."""
        return False

    def shutdown(self) -> bool:
        """Tắt / dừng biến tần từ xa."""
        return False

    def restart(self) -> bool:
        """Khởi động lại (Reset) biến tần."""
        return False

    # 2. Nhóm Đồng hồ Thời gian thực (RTC)
    def sync_rtc(self, dt=None) -> bool:
        """Đồng bộ thời gian RTC cho biến tần (mặc định lấy thời gian hiện tại)."""
        return False

    def read_rtc(self):
        """Đọc thời gian RTC hiện tại từ biến tần."""
        return None

    # 3. Nhóm Điều độ Công suất Phản kháng & Hệ số Công suất
    def set_power_factor(self, pf: float) -> bool:
        """Cài đặt hệ số công suất (PF/cosφ, dải -1.0 .. +1.0)."""
        return False

    def set_reactive_power_kvar(self, kvar: float) -> bool:
        """Cài đặt công suất phản kháng cố định (kVar)."""
        return False

    def set_reactive_power_percent(self, percent: float) -> bool:
        """Cài đặt công suất phản kháng theo % (Q/S hoặc %Qn)."""
        return False

    # 4. Nhóm Bám tải / Chống phát ngược (Zero Export)
    def set_export_limit(self, enabled: bool, limit_kw: float = 0.0, **kwargs) -> bool:
        """Bật/tắt bám tải và cài đặt ngưỡng công suất đẩy lưới (Zero Export)."""
        return False

    # 5. Nhóm Lưu trữ Năng lượng (Hybrid Inverters)
    def set_battery_work_mode(self, mode: str, **kwargs) -> bool:
        """Cấu hình chế độ làm việc cho pin/ESS (Self-Consumption, Backup, Peak-Shaving...)."""
        return False

    def set_battery_soc_limits(self, max_charge: float, min_discharge: float, force_charge: float = 10.0) -> bool:
        """Cấu hình các ngưỡng SOC bảo vệ pin (Max charge SOC, Cut-off SOC, Force charge SOC)."""
        return False

    # 6. Nhóm Chức năng phụ trợ
    def set_shadow_scan(self, enable: bool, interval_min: int = 15) -> bool:
        """Bật/tắt chế độ quét MPPT bóng râm (Shadow MPPT Scan)."""
        return False

    def set_pid_recovery(self, enable: bool) -> bool:
        """Bật/tắt chức năng phục hồi / chống suy giảm PID tấm pin."""
        return False

    # 7. Nhóm Đọc thông số cài đặt (Read Settings)
    def read_power_limit(self) -> Dict[str, Any]:
        """Đọc thông số giới hạn công suất hiện hành."""
        return {}

    def read_power_factor(self) -> Optional[float]:
        """Đọc hệ số công suất (PF/cosφ) hiện hành."""
        return None

    def read_reactive_power(self) -> Dict[str, Any]:
        """Đọc cấu hình công suất phản kháng hiện hành."""
        return {}

    def read_export_limit(self) -> Dict[str, Any]:
        """Đọc cấu hình bám tải / chống phát ngược (Zero Export) hiện hành."""
        return {}

    def read_battery_settings(self) -> Dict[str, Any]:
        """Đọc cấu hình lưu trữ ESS / Pin (dành cho dòng Hybrid)."""
        return {}

    def read_shadow_scan(self) -> Dict[str, Any]:
        """Đọc trạng thái quét MPPT bóng râm."""
        return {}

    def read_pid_recovery(self) -> Dict[str, Any]:
        """Đọc trạng thái chức năng chống suy giảm PID."""
        return {}

    def read_operation_state(self) -> Dict[str, Any]:
        """Đọc trạng thái vận hành chạy/dừng/chờ (Startup/Shutdown state)."""
        return {}

    # 8. Nhóm Generic Parameter Dispatch
    def get_supported_settings(self) -> List[str]:
        """Danh sách các mã setting/control mà driver này hỗ trợ."""
        return []

    def write_setting(self, setting_name: str, value: Any) -> bool:
        """Generic setter điều phối theo tên tham số."""
        handler = getattr(self, f"set_{setting_name}", None)
        if callable(handler):
            try:
                return bool(handler(value))
            except Exception:
                return False
        return False

    def read_setting(self, setting_name: str) -> Any:
        """Generic getter điều phối theo tên tham số."""
        handler = getattr(self, f"read_{setting_name}", None)
        if callable(handler):
            try:
                return handler()
            except Exception:
                return None
        return None

    def read_all_settings(self) -> Dict[str, Any]:
        """Đọc toàn bộ các thông số cài đặt mà driver hỗ trợ."""
        supported = self.get_supported_settings()
        results = {}
        for item in supported:
            # item có thể là 'power_limit', 'power_factor', v.v.
            val = self.read_setting(item)
            if val is not None:
                results[item] = val
        return results

        