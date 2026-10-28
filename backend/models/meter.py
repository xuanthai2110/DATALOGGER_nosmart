from dataclasses import dataclass
from typing import Optional


# =========================
# CREATE
# =========================
@dataclass
class MeterCreate:
    """Tạo mới Meter — thiết bị đo lường tại điểm đấu nối lưới."""
    # ===== Identity (bắt buộc) =====
    project_id: int
    brand: str              # "Acrel", "Eastron", "Schneider", "Goodwe"...
    model: str              # "SDM630", "PM5110", "DTSD1352", "DG_M330"...
    serial_number: str

    # ===== Configuration =====
    slave_id: Optional[int] = None
    comm_id: Optional[int] = None       # Liên kết comm config (RTU/TCP)
    ct_ratio: Optional[float] = 1.0     # Tỉ lệ biến dòng
    is_active: bool = True
    location: Optional[str] = "GRID"    # "GRID" (Lưới) hoặc "LOAD" (Tải)
    ct_direct: Optional[str] = "GRID_TO_LOAD" # "GRID_TO_LOAD" (Từ lưới đến tải) hoặc "LOAD_TO_GRID" (Từ tải đến lưới)
    created_at: Optional[str] = None    # Thời gian tạo


# =========================
# UPDATE (PATCH)
# =========================
@dataclass
class MeterUpdate:
    project_id: Optional[int] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    serial_number: Optional[str] = None
    slave_id: Optional[int] = None
    comm_id: Optional[int] = None
    ct_ratio: Optional[float] = None
    is_active: Optional[bool] = None
    location: Optional[str] = None
    ct_direct: Optional[str] = None
    created_at: Optional[str] = None


# =========================
# RESPONSE (READ)
# =========================
@dataclass
class MeterResponse:
    id: int
    project_id: int
    brand: str
    model: str
    serial_number: str
    slave_id: Optional[int]
    comm_id: Optional[int]
    ct_ratio: Optional[float] = 1.0
    is_active: Optional[bool] = True
    location: Optional[str] = "GRID"
    ct_direct: Optional[str] = "GRID_TO_LOAD"
    created_at: Optional[str] = None
