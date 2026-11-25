"""
backend/drivers/inverters/settings_schema.py
Định nghĩa metadata cấu hình và thông số cài đặt chung cho toàn bộ các driver biến tần.
Cung cấp schema cho Web UI, API và các dịch vụ cấu hình tự động nhận diện
các tính năng cài đặt mà từng biến tần hỗ trợ.
"""

from typing import Dict, Any

INVERTER_SETTINGS_SCHEMA: Dict[str, Dict[str, Any]] = {
    "power_limit_kw": {
        "name": "Giới hạn công suất tác dụng (kW)",
        "unit": "kW",
        "type": "float",
        "min": 0.0,
        "description": "Điều chỉnh giới hạn công suất phát lưới trực tiếp theo kW.",
    },
    "power_limit_percent": {
        "name": "Giới hạn công suất tác dụng (%)",
        "unit": "%",
        "type": "float",
        "min": 0.0,
        "max": 100.0,
        "description": "Giới hạn công suất phát lưới theo phần trăm công suất định mức.",
    },
    "power_limit_w": {
        "name": "Giới hạn công suất tác dụng (W)",
        "unit": "W",
        "type": "float",
        "min": 0.0,
        "description": "Điều chỉnh giới hạn công suất phát lưới theo đơn vị Watt.",
    },
    "startup": {
        "name": "Khởi động biến tần (Power On)",
        "type": "action",
        "description": "Bật biến tần, cho phép hòa lưới phát điện.",
    },
    "shutdown": {
        "name": "Tắt biến tần (Power Off)",
        "type": "action",
        "description": "Dừng biến tần, cắt kết nối phát điện lên lưới.",
    },
    "restart": {
        "name": "Khởi động lại (Restart)",
        "type": "action",
        "description": "Khởi động lại biến tần / xóa lỗi tạm thời.",
    },
    "sync_rtc": {
        "name": "Đồng bộ đồng hồ RTC",
        "type": "datetime",
        "description": "Đồng bộ thời gian hệ thống của Inverter với đồng hồ Datalogger.",
    },
    "power_factor": {
        "name": "Hệ số công suất (PF)",
        "unit": "",
        "type": "float",
        "min": -1.0,
        "max": 1.0,
        "description": "Cài đặt hệ số công suất Cos Phi (-0.80..1.00..0.80).",
    },
    "reactive_power_kvar": {
        "name": "Công suất phản kháng (kVar)",
        "unit": "kVar",
        "type": "float",
        "description": "Điều chỉnh công suất phản kháng trực tiếp theo kVar.",
    },
    "reactive_power_percent": {
        "name": "Công suất phản kháng (%)",
        "unit": "%",
        "type": "float",
        "min": -100.0,
        "max": 100.0,
        "description": "Điều chỉnh công suất phản kháng theo % công suất phản kháng cực đại.",
    },
    "shadow_scan": {
        "name": "Quét đổ bóng MPPT Shadow Scan",
        "type": "boolean",
        "description": "Bật/tắt tính năng quét toàn diện MPPT định kỳ chống tổn hao bóng râm.",
    },
    "pid_recovery": {
        "name": "Phục hồi suy giảm PID",
        "type": "boolean",
        "description": "Bật tính năng chống và phục hồi suy giảm hiệu suất tấm pin PV do hiệu ứng PID.",
    },
    "battery_work_mode": {
        "name": "Chế độ làm việc Pin lưu trữ",
        "type": "select",
        "options": [
            "self_consumption",
            "feed_in_priority",
            "off_grid",
            "backup",
            "grid_charge",
            "feed_in_priority_2",
            "peak_shaving",
        ],
        "description": "Lựa chọn chế độ làm việc cho hệ thống lưu trữ ESS.",
    },
    "battery_soc_limits": {
        "name": "Giới hạn SOC Pin lưu trữ (%)",
        "type": "object",
        "description": "Cấu hình các ngưỡng giới hạn sạc/xả pin lưu trữ (Min Discharge, Max Charge, Force Charge).",
    },
    "configure_epm": {
        "name": "Cấu hình bộ bám tải ngoài EPM",
        "type": "action",
        "description": "Cài đặt tỷ số CT, công suất dòng ngược và chế độ bảo vệ Fail-safe bộ EPM.",
    },
}


def get_driver_settings_metadata(driver_instance) -> Dict[str, Any]:
    """
    Trả về metadata chi tiết các thiết lập được hỗ trợ bởi một driver instance cụ thể.
    """
    supported_keys = driver_instance.get_supported_settings()
    return {
        key: INVERTER_SETTINGS_SCHEMA[key]
        for key in supported_keys
        if key in INVERTER_SETTINGS_SCHEMA
    }
