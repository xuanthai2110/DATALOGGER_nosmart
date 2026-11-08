"""
backend/api/battery_api.py — API quản lý Battery (CRUD).
"""
from fastapi import APIRouter, Depends, Body, HTTPException
from fastapi.responses import JSONResponse
from backend.services.project_service import ProjectService
from backend.api.scan_api import get_project_service
from backend.models.battery import BatteryCreate, BatteryUpdate
from dataclasses import fields
import logging

router = APIRouter(tags=["batteries"])
logger = logging.getLogger(__name__)

@router.get("/")
def get_all_batteries(project_id: int = None, svc: ProjectService = Depends(get_project_service)):
    """Lấy danh sách tất cả battery hoặc lọc theo project_id."""
    try:
        if project_id is not None:
            return svc.get_batteries_by_project(project_id)
        return svc.get_all_batteries()
    except Exception as e:
        logger.error(f"get_all_batteries error: {e}")
        return JSONResponse(status_code=500, content={"ok": False, "error": str(e)})

@router.get("/project/{project_id}")
def get_batteries_by_project(project_id: int, svc: ProjectService = Depends(get_project_service)):
    """Lấy danh sách battery theo project."""
    try:
        return svc.get_batteries_by_project(project_id)
    except Exception as e:
        logger.error(f"get_batteries_by_project error: {e}")
        return JSONResponse(status_code=500, content={"ok": False, "error": str(e)})

@router.get("/inverter/{inverter_id}")
def get_batteries_by_inverter(inverter_id: int, svc: ProjectService = Depends(get_project_service)):
    """Lấy danh sách battery theo inverter."""
    try:
        return svc.get_batteries_by_inverter(inverter_id)
    except Exception as e:
        logger.error(f"get_batteries_by_inverter error: {e}")
        return JSONResponse(status_code=500, content={"ok": False, "error": str(e)})

@router.get("/{battery_id}")
def get_battery(battery_id: int, svc: ProjectService = Depends(get_project_service)):
    """Lấy chi tiết một battery theo ID."""
    try:
        batt = svc.get_battery_by_id(battery_id)
        if not batt:
            return JSONResponse(status_code=404, content={"ok": False, "error": "Battery not found"})
        return batt
    except Exception as e:
        logger.error(f"get_battery error: {e}")
        return JSONResponse(status_code=500, content={"ok": False, "error": str(e)})

@router.post("/")
def create_battery(
    svc: ProjectService = Depends(get_project_service),
    body: dict = Body(..., example={
        "serial_number": "BAT123456",
        "brand": "Pylontech",
        "model": "US5000",
        "slave_id": 1,
        "comm_id": 1,
        "capacity_kwh": 4.8,
        "capacity_ah": 100.0,
        "project_id": 1,
        "inverter_id": 1
    })
):
    """Tạo mới battery thủ công."""
    try:
        valid_fields = {f.name for f in fields(BatteryCreate)}
        filtered_body = {k: v for k, v in body.items() if k in valid_fields and k != "id"}
        
        logger.info(f"create_battery body: {filtered_body}")
        battery_id = svc.create_battery(BatteryCreate(**filtered_body))
        return {"ok": True, "id": battery_id}
    except Exception as e:
        logger.error(f"create_battery error: {e}")
        return JSONResponse(status_code=500, content={"ok": False, "error": str(e)})

@router.post("/upsert")
def upsert_battery(
    svc: ProjectService = Depends(get_project_service),
    body: dict = Body(...)
):
    """Thêm mới hoặc cập nhật battery theo serial_number."""
    try:
        valid_fields = {f.name for f in fields(BatteryCreate)}
        filtered_body = {k: v for k, v in body.items() if k in valid_fields and k != "id"}
        
        result = svc.upsert_battery(BatteryCreate(**filtered_body))
        return {"ok": True, "data": result}
    except Exception as e:
        logger.error(f"upsert_battery error: {e}")
        return JSONResponse(status_code=500, content={"ok": False, "error": str(e)})

@router.patch("/{battery_id}")
def update_battery(
    battery_id: int,
    svc: ProjectService = Depends(get_project_service),
    body: dict = Body(...)
):
    """Cập nhật thông tin battery."""
    try:
        valid_fields = {f.name for f in fields(BatteryUpdate)}
        filtered_body = {k: v for k, v in body.items() if k in valid_fields and k != "id"}
        
        svc.update_battery(battery_id, BatteryUpdate(**filtered_body))
        return {"ok": True}
    except Exception as e:
        logger.error(f"update_battery error: {e}")
        return JSONResponse(status_code=500, content={"ok": False, "error": str(e)})

@router.delete("/{battery_id}")
def delete_battery(battery_id: int, svc: ProjectService = Depends(get_project_service)):
    """Xóa battery."""
    try:
        svc.delete_battery(battery_id)
        return {"ok": True}
    except Exception as e:
        logger.error(f"delete_battery error: {e}")
        return JSONResponse(status_code=500, content={"ok": False, "error": str(e)})

