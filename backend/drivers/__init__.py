"""
backend/drivers/__init__.py — Backward Compatibility & Namespace Hub.

Hỗ trợ tương thích ngược hoàn toàn cho các import cũ:
- backend.drivers.base -> backend.drivers.inverters.base
- backend.drivers.meter_base -> backend.drivers.meters.base
- backend.drivers.battery_base -> backend.drivers.batteries.base
- Mở rộng __path__ để Python import system tự động tìm thấy các file trong:
  - backend/drivers/inverters/
  - backend/drivers/meters/
  - backend/drivers/batteries/
"""

import os
import sys
import importlib
import logging

logger = logging.getLogger(__name__)

# Mở rộng đường dẫn tìm kiếm package __path__ cho Python import system
_base_dir = os.path.dirname(__file__)
__path__ = [
    _base_dir,
    os.path.join(_base_dir, "inverters"),
    os.path.join(_base_dir, "meters"),
    os.path.join(_base_dir, "batteries"),
]

# Re-export các lớp cơ sở thông dụng
from backend.drivers.inverters.base import BaseDriver
from backend.drivers.meters.base import MeterDriverBase
from backend.drivers.batteries.base import BatteryDriverBase

__all__ = ["BaseDriver", "MeterDriverBase", "BatteryDriverBase"]

SUBPACKAGES = ["inverters", "meters", "batteries"]


def __getattr__(name: str):
    """
    Fallback hook (PEP 562) khi mã nguồn cũ truy cập thuộc tính từ backend.drivers.
    """
    if name == "base":
        return importlib.import_module("backend.drivers.inverters.base")
    if name in ("meter_base", "base_meter"):
        return importlib.import_module("backend.drivers.meters.base")
    if name in ("battery_base", "base_battery"):
        return importlib.import_module("backend.drivers.batteries.base")

    for sub in SUBPACKAGES:
        target_module = f"backend.drivers.{sub}.{name}"
        try:
            mod = importlib.import_module(target_module)
            sys.modules[f"backend.drivers.{name}"] = mod
            return mod
        except ModuleNotFoundError:
            continue

    raise AttributeError(f"module 'backend.drivers' has no attribute '{name}'")
