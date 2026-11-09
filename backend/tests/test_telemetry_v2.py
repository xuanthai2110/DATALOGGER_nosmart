#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
backend/tests/test_telemetry_v2.py — Script kiểm thử tích hợp đọc Inverter, Battery, Meter
và tính toán đóng gói Payload Telemetry V2 chuẩn của hệ thống Datalogger.

Tính năng:
1. Nạp danh sách Inverters, Meters, Batteries từ MetadataDB.
2. Đọc dữ liệu thực tế qua Modbus RTU / TCP bằng driver tương ứng.
3. Hỗ trợ cờ `--mock-if-offline`: Tự động sinh dữ liệu mẫu hợp lệ khi thiết bị không phản hồi
   hoặc chưa kết nối cáp vật lý (giúp kiểm tra toàn bộ luồng đóng gói Telemetry V2).
4. Tính toán Lưới (Grid) và Phụ tải (Load) qua GridLoadService theo vị trí và chiều CT.
5. Tạo Telemetry V2 Payload hoàn chỉnh gồm 5 khối: project, inverters, grid, load, batteries.
6. Hiển thị bảng tóm tắt trực quan, in đẹp JSON (pretty print) và xuất ra file.
7. Tương thích hoàn toàn với pytest (pytest backend/tests/test_telemetry_v2.py).
"""

import sys
import os
import json
import argparse
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple

# Thêm thư mục gốc của project vào sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.core import settings
from backend.db_manager import MetadataDB, CacheDB, RealtimeDB
from backend.services.project_service import ProjectService
from backend.services.polling_service import PollingService
from backend.services.grid_load_service import GridLoadService
from backend.services.telemetry_service import TelemetryService


def setup_logger(verbose: bool = False):
    """Thiết lập logging định dạng rõ ràng."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S"
    )
    # Tắt bớt log quá chi tiết từ pymodbus hoặc urllib3 nếu không ở chế độ debug sâu
    if not verbose:
        logging.getLogger("pymodbus").setLevel(logging.WARNING)


def generate_mock_inverter_data(inv) -> Tuple[Dict[str, Any], List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    """Tạo dữ liệu mẫu đại diện cho một Inverter khi thiết bị offline."""
    now_iso = datetime.now().astimezone().isoformat()
    mppt_count = getattr(inv, "mppt_count", None) or 8
    strings_per_mppt = getattr(inv, "strings_per_mppt", None) or 2
    string_count = getattr(inv, "string_count", None) or (mppt_count * strings_per_mppt)

    # AC Data mẫu (chứa cả keys chuẩn mà CacheDB.upsert_inverter_ac mong đợi)
    ac_data = {
        "p_inv_w": 75000.0,
        "P_ac": 75000.0,
        "q_inv_var": 500.0,
        "Q_ac": 500.0,
        "v_a": 230.5,
        "v_b": 231.2,
        "v_c": 229.8,
        "i_a": 108.5,
        "i_b": 108.1,
        "i_c": 109.0,
        "pf": 0.999,
        "grid_hz": 50.02,
        "ir": 10.5,
        "temp_c": 48.6,
        "e_daily": 260.5,
        "e_monthly": 4500.0,
        "e_total": 85000.0,
        "p_dc_w": 77200.0,
        "updated_at": now_iso
    }

    # MPPT Data mẫu
    mppt_data_list = []
    p_per_mppt = round(77200.0 / max(1, mppt_count), 2)
    v_mppt = 620.0
    i_mppt = round(p_per_mppt / v_mppt, 2)

    for m_idx in range(1, mppt_count + 1):
        mppt_data_list.append({
            "inverter_id": inv.id,
            "mppt_index": m_idx,
            "data": {
                "v_mppt": v_mppt,
                "i_mppt": i_mppt,
                "p_mppt": p_per_mppt,
                "V_mppt": v_mppt,
                "I_mppt": i_mppt,
                "P_mppt": p_per_mppt,
                "Max_V": 650.0,
                "Max_I": 25.0,
                "Max_P": 12000.0,
                "string_on_mppt": strings_per_mppt,
                "updated_at": now_iso
            }
        })

    # Strings Data mẫu
    string_data_list = []
    i_str = round(i_mppt / max(1, strings_per_mppt), 2)
    str_global_idx = 1
    for m_idx in range(1, mppt_count + 1):
        for s_idx in range(1, strings_per_mppt + 1):
            if str_global_idx <= string_count:
                string_data_list.append({
                    "inverter_id": inv.id,
                    "string_id": str_global_idx,
                    "mppt_id": m_idx,
                    "i_string": i_str,
                    "max_I": 15.0,
                    "updated_at": now_iso
                })
                str_global_idx += 1

    # Error / Trạng thái mẫu: Vận hành bình thường (STABLE)
    error_data = {
        "status_code": 1,
        "fault_code": 0,
        "status_text": "RUNNING",
        "fault_text": "NORMAL",
        "fault_json": json.dumps([{
            "fault_code": 1,
            "fault_description": "ĐANG VẬN HÀNH",
            "repair_instruction": "Đang vận hành bình thường",
            "severity": "STABLE",
            "created_at": now_iso
        }], ensure_ascii=False)
    }

    return ac_data, mppt_data_list, string_data_list, error_data


def generate_mock_meter_data() -> Dict[str, Any]:
    """Tạo dữ liệu mẫu cho Meter điểm đấu nối lưới."""
    now_iso = datetime.now().astimezone().isoformat()
    return {
        "p_total": 45000.0,
        "P_total": 45000.0,
        "p_a": 15000.0,
        "p_b": 15000.0,
        "p_c": 15000.0,
        "q_total": 1200.0,
        "Q_total": 1200.0,
        "s_total": 45100.0,
        "S_total": 45100.0,
        "v_a": 230.2,
        "v_b": 230.8,
        "v_c": 229.5,
        "V_a": 230.2,
        "V_b": 230.8,
        "V_c": 229.5,
        "i_a": 65.2,
        "i_b": 65.0,
        "i_c": 65.4,
        "I_a": 65.2,
        "I_b": 65.0,
        "I_c": 65.4,
        "pf": 0.998,
        "PF": 0.998,
        "f": 50.01,
        "F": 50.01,
        "e_pt_import": 12500.0,
        "e_pt_export": 3400.0,
        "e_import_daily": 150.0,
        "e_export_daily": 45.0,
        "e_import_total": 12500.0,
        "e_export_total": 3400.0,
        "updated_at": now_iso
    }


def generate_mock_battery_data(serial_number: str) -> Dict[str, Any]:
    """Tạo dữ liệu mẫu cho Battery / BMS."""
    now_iso = datetime.now().astimezone().isoformat()
    return {
        "serial_number": serial_number,
        "cycle_count": 142,
        "e_charge_daily": 45.2,
        "e_discharge_daily": 40.8,
        "e_charge_total": 3200.5,
        "e_discharge_total": 3120.0,
        "inv_batt_u": 780.5,
        "inv_batt_i": 25.4,
        "inv_batt_p": 19824.7,
        "bms_batt_u": 780.2,
        "bms_batt_i": 25.3,
        "bms_batt_p": 19739.0,
        "bms_batt_soc": 85.5,
        "bms_batt_soh": 98.0,
        "bms_max_charge_i": 100.0,
        "bms_max_discharge_i": 100.0,
        "bms_discharge_volt_limit": 600.0,
        "bms_state": "DISCHARGING",
        "bms_min_cell_volt": 3.25,
        "bms_max_cell_volt": 3.28,
        "bms_min_cell_temp": 28.5,
        "bms_max_cell_temp": 31.2,
        "updated_at": now_iso
    }


def run_telemetry_v2_test(
    project_id: Optional[int] = None,
    mock_if_offline: bool = False,
    force_mock: bool = False,
    from_cache: bool = False,
    output_file: Optional[str] = None,
    metadata_db_path: Optional[str] = None,
    cache_db_path: Optional[str] = None,
    realtime_db_path: Optional[str] = None,
    verbose: bool = False
) -> Dict[str, Any]:
    """Thực thi toàn bộ luồng kiểm thử đọc thiết bị và xuất Telemetry V2.
    
    Returns:
        Dict chứa payload Telemetry V2 hoàn chỉnh.
    """
    setup_logger(verbose)
    logger = logging.getLogger("TestTelemetryV2")
    
    meta_path = metadata_db_path or settings.METADATA_DB
    cache_path = cache_db_path or settings.CACHE_DB
    rt_path = realtime_db_path or settings.REALTIME_DB

    logger.info("=" * 70)
    logger.info("   KIỂM THỬ ĐỌC THIẾT BỊ VÀ TÍNH TOÁN TELEMETRY V2")
    logger.info("=" * 70)
    logger.info(f"Database Metadata: {meta_path}")
    logger.info(f"Database Cache:    {cache_path}")
    logger.info(f"Database Realtime: {rt_path}")
    
    meta_db = MetadataDB(meta_path)
    cache_db = CacheDB(cache_path)
    realtime_db = RealtimeDB(rt_path)
    project_svc = ProjectService(metadata_db=meta_db, realtime_db=realtime_db)
    polling_svc = PollingService(project_svc=project_svc, cache_db=cache_db, realtime_db=realtime_db)
    grid_load_svc = GridLoadService(cache_db=cache_db, metadata_db=meta_db)
    telemetry_svc = TelemetryService(realtime_db=realtime_db)

    # 1. Xác định Project cần kiểm thử
    projects = meta_db.get_projects()
    if not projects:
        raise RuntimeError("Không tìm thấy dự án (Project) nào trong metadata.db!")

    target_project = None
    if project_id is not None:
        for p in projects:
            if p.id == project_id:
                target_project = p
                break
        if not target_project:
            raise ValueError(f"Không tìm thấy Project với ID = {project_id}")
    else:
        target_project = projects[0]

    p_id = target_project.id
    logger.info(f"-> Đang xử lý Dự án ID={p_id}: '{target_project.name}' (Server ID: {target_project.server_id})")

    # 2. Lấy danh sách thiết bị thuộc dự án
    inverters = meta_db.get_inverters_by_project(p_id)
    meters = meta_db.get_meters_by_project(p_id)
    batteries = meta_db.get_batteries_by_project(p_id)

    logger.info(f"-> Số lượng thiết bị tìm thấy:")
    logger.info(f"   * Inverters: {len(inverters)} thiết bị")
    logger.info(f"   * Meters:    {len(meters)} thiết bị")
    logger.info(f"   * Batteries: {len(batteries)} thiết bị")

    results_summary = {
        "inverters": [],
        "meters": [],
        "batteries": []
    }

    # 3. Quét Inverter
    logger.info("\n--- BƯỚC 1: ĐỌC DỮ LIỆU INVERTER ---")
    active_inverters = [inv for inv in inverters if getattr(inv, "is_active", True)]
    
    if from_cache:
        logger.info("[from-cache] Đọc dữ liệu Inverter trực tiếp từ CacheDB (không chiếm dụng cổng truyền thông)...")
        for inv in active_inverters:
            cached_ac = cache_db.get_ac_cache(inv.id, max_age_seconds=None)
            if cached_ac:
                results_summary["inverters"].append({
                    "id": inv.id, "sn": inv.serial_number, "model": inv.model, "status": "CACHED_LIVE"
                })
                logger.info(f"Inverter {inv.id} ({inv.serial_number}): Đã nạp thành công từ CacheDB (P_ac={cached_ac.get('P_ac')} W).")
            else:
                results_summary["inverters"].append({
                    "id": inv.id, "sn": inv.serial_number, "model": inv.model, "status": "NO_CACHE"
                })
                logger.warning(f"Inverter {inv.id} ({inv.serial_number}): Chưa có dữ liệu trong CacheDB.")
    elif force_mock:
        logger.info("[force-mock] Chế độ ép buộc giả lập dữ liệu Inverter.")
        for inv in active_inverters:
            ac_d, mppt_list, str_list, err_d = generate_mock_inverter_data(inv)
            cache_db.upsert_inverter_ac(inv.id, p_id, ac_d)
            for m in mppt_list:
                cache_db.upsert_mppt(inv.id, m["mppt_index"], p_id, m["data"])
            for s in str_list:
                cache_db.upsert_string(inv.id, s["string_id"], p_id, s["mppt_id"], s["i_string"])
            cache_db.upsert_error(inv.id, p_id, err_d["status_code"], err_d["fault_code"],
                                  err_d["status_text"], err_d["fault_text"], err_d["fault_json"])
            results_summary["inverters"].append({
                "id": inv.id, "sn": inv.serial_number, "model": inv.model, "status": "MOCKED"
            })
    else:
        # Thử đọc qua PollingService
        try:
            batch = polling_svc.poll_project_batch(p_id, inverters=active_inverters)
            if batch and batch.ac_data:
                cache_db.commit_project_batch(batch)
                for ac in batch.ac_data:
                    inv_id = ac["inverter_id"]
                    results_summary["inverters"].append({
                        "id": inv_id, "status": "SUCCESS (HARDWARE)"
                    })
                logger.info(f"Đọc thành công {len(batch.ac_data)} Inverters từ thiết bị thực tế.")
            else:
                logger.warning("Không nhận được dữ liệu AC từ thiết bị phần cứng (Offline hoặc Timeout do cổng bận).")
                for inv in active_inverters:
                    cached_ac = cache_db.get_ac_cache(inv.id, max_age_seconds=None)
                    if cached_ac:
                        logger.info(f"Inverter {inv.id} ({inv.serial_number}): Tự động sử dụng dữ liệu CacheDB hiện có.")
                        results_summary["inverters"].append({
                            "id": inv.id, "sn": inv.serial_number, "model": inv.model, "status": "CACHED"
                        })
                    elif mock_if_offline:
                        logger.info(f"Inverter {inv.id} ({inv.serial_number}): Đang tạo mock data do --mock-if-offline...")
                        ac_d, mppt_list, str_list, err_d = generate_mock_inverter_data(inv)
                        cache_db.upsert_inverter_ac(inv.id, p_id, ac_d)
                        for m in mppt_list:
                            cache_db.upsert_mppt(inv.id, m["mppt_index"], p_id, m["data"])
                        for s in str_list:
                            cache_db.upsert_string(inv.id, s["string_id"], p_id, s["mppt_id"], s["i_string"])
                        cache_db.upsert_error(inv.id, p_id, err_d["status_code"], err_d["fault_code"],
                                              err_d["status_text"], err_d["fault_text"], err_d["fault_json"])
                        results_summary["inverters"].append({
                            "id": inv.id, "sn": inv.serial_number, "model": inv.model, "status": "MOCKED"
                        })
                    else:
                        results_summary["inverters"].append({
                            "id": inv.id, "sn": inv.serial_number, "model": inv.model, "status": "OFFLINE"
                        })
        except Exception as e:
            logger.error(f"Lỗi khi quét Inverter qua phần cứng: {e}. Thử fallback về dữ liệu CacheDB...")
            for inv in active_inverters:
                cached_ac = cache_db.get_ac_cache(inv.id, max_age_seconds=None)
                if cached_ac:
                    results_summary["inverters"].append({
                        "id": inv.id, "sn": inv.serial_number, "model": inv.model, "status": "CACHED_FALLBACK"
                    })

    # 4. Quét Meter
    logger.info("\n--- BƯỚC 2: ĐỌC DỮ LIỆU METER ---")
    active_meters = [m for m in meters if getattr(m, "is_active", True)]
    if not active_meters:
        logger.info("Không có Meter nào được cấu hình cho dự án này.")
    else:
        if from_cache:
            logger.info("[from-cache] Đọc dữ liệu Meter trực tiếp từ CacheDB...")
            for m in active_meters:
                c_m = cache_db.get_meter_cache(m.id, max_age_seconds=None)
                if c_m:
                    results_summary["meters"].append({
                        "id": m.id, "sn": m.serial_number, "model": m.model, "status": "CACHED_LIVE"
                    })
                    logger.info(f"Meter {m.id} ({m.serial_number}): Đã nạp thành công từ CacheDB (P_total={c_m.get('P_total') or c_m.get('p_total')} W).")
                else:
                    results_summary["meters"].append({
                        "id": m.id, "sn": m.serial_number, "model": m.model, "status": "NO_CACHE"
                    })
        elif force_mock:
            for m in active_meters:
                m_data = generate_mock_meter_data()
                cache_db.upsert_meter_cache(m.id, p_id, m_data)
                results_summary["meters"].append({
                    "id": m.id, "sn": m.serial_number, "model": m.model, "status": "MOCKED"
                })
        else:
            try:
                polling_svc.poll_meters(p_id, meters=active_meters)
                for m in active_meters:
                    c_m = cache_db.get_meter_cache(m.id, max_age_seconds=None)
                    if c_m:
                        results_summary["meters"].append({
                            "id": m.id, "sn": m.serial_number, "model": m.model, "status": "SUCCESS"
                        })
                    elif mock_if_offline:
                        logger.info(f"Meter {m.id} ({m.serial_number}): Đang tạo mock data do --mock-if-offline...")
                        m_data = generate_mock_meter_data()
                        cache_db.upsert_meter_cache(m.id, p_id, m_data)
                        results_summary["meters"].append({
                            "id": m.id, "sn": m.serial_number, "model": m.model, "status": "MOCKED"
                        })
                    else:
                        results_summary["meters"].append({
                            "id": m.id, "sn": m.serial_number, "model": m.model, "status": "OFFLINE"
                        })
            except Exception as e:
                logger.error(f"Lỗi khi đọc Meter: {e}", exc_info=True)

    # 5. Quét Battery
    logger.info("\n--- BƯỚC 3: ĐỌC DỮ LIỆU PIN LƯU TRỮ (BATTERY) ---")
    active_batteries = [b for b in batteries if getattr(b, "is_active", True)]
    if not active_batteries:
        logger.info("Không có Battery nào được cấu hình cho dự án này.")
    else:
        if from_cache:
            logger.info("[from-cache] Đọc dữ liệu Battery trực tiếp từ CacheDB...")
            c_b_list = cache_db.get_battery_cache_by_project(p_id, max_age_seconds=None)
            for b in active_batteries:
                matched = next((row for row in c_b_list if row.get("serial_number") == b.serial_number), None)
                if matched:
                    results_summary["batteries"].append({
                        "id": b.id, "sn": b.serial_number, "model": b.model, "status": "CACHED_LIVE"
                    })
                    logger.info(f"Battery {b.id} ({b.serial_number}): Đã nạp từ CacheDB (SOC={matched.get('bms_batt_soc')}%, SOH={matched.get('bms_batt_soh')}%).")
                else:
                    results_summary["batteries"].append({
                        "id": b.id, "sn": b.serial_number, "model": b.model, "status": "NO_CACHE"
                    })
        elif force_mock:
            for b in active_batteries:
                b_data = generate_mock_battery_data(b.serial_number)
                cache_db.upsert_battery_cache(b.serial_number, p_id, b_data)
                results_summary["batteries"].append({
                    "id": b.id, "sn": b.serial_number, "model": b.model, "status": "MOCKED"
                })
        else:
            try:
                polling_svc.poll_batteries(p_id, batteries=active_batteries)
                for b in active_batteries:
                    c_b = cache_db.get_battery_cache_by_project(p_id, max_age_seconds=None)
                    found = any(row.get("serial_number") == b.serial_number for row in c_b)
                    if found:
                        results_summary["batteries"].append({
                            "id": b.id, "sn": b.serial_number, "model": b.model, "status": "SUCCESS"
                        })
                    elif mock_if_offline:
                        logger.info(f"Battery {b.id} ({b.serial_number}): Đang tạo mock data do --mock-if-offline...")
                        b_data = generate_mock_battery_data(b.serial_number)
                        cache_db.upsert_battery_cache(b.serial_number, p_id, b_data)
                        results_summary["batteries"].append({
                            "id": b.id, "sn": b.serial_number, "model": b.model, "status": "MOCKED"
                        })
                    else:
                        results_summary["batteries"].append({
                            "id": b.id, "sn": b.serial_number, "model": b.model, "status": "OFFLINE"
                        })
            except Exception as e:
                logger.error(f"Lỗi khi đọc Battery: {e}", exc_info=True)

    # 6. Tính toán Grid & Load thông qua GridLoadService
    logger.info("\n--- BƯỚC 4: TÍNH TOÁN LƯỚI (GRID) VÀ PHỤ TẢI (LOAD) ---")
    grid_res, load_res = None, None
    try:
        calc_res = grid_load_svc.process_project(p_id)
        if calc_res:
            grid_res, load_res = calc_res
            logger.info("Tính toán Grid & Load thành công và đã lưu vào CacheDB.")
            logger.info(f"  * P_grid_total: {grid_res.get('p_grid_total')} W")
            logger.info(f"  * P_load:       {load_res.get('p_load')} W")
        else:
            logger.warning("Không thể tính toán Grid & Load (có thể do thiếu Meter Cache hoặc Inverter Cache).")
    except Exception as e:
        logger.error(f"Lỗi tính toán GridLoadService: {e}", exc_info=True)

    # 7. Đóng gói Payload Telemetry V2
    logger.info("\n--- BƯỚC 5: ĐÓNG GÓI PAYLOAD TELEMETRY V2 ---")
    payload_list = telemetry_svc.build_payload_from_cache(
        project_id=p_id,
        server_id=target_project.server_id or 1,
        inverters_meta=active_inverters,
        cache_db=cache_db,
        telemetry_version="v2"
    )

    if not payload_list:
        logger.error("Không tạo được Payload Telemetry! (Có thể do không có dữ liệu AC Inverter nào trong CacheDB)")
        logger.info("GỢI Ý: Chạy lại với cờ `--mock-if-offline` để tạo payload mẫu đầy đủ.")
        return {}

    telemetry_v2 = payload_list[0]

    # In tóm tắt các khối chính
    logger.info("\n" + "=" * 70)
    logger.info("   TÓM TẮT DỮ LIỆU TELEMETRY V2 VỪA ĐÓNG GÓI")
    logger.info("=" * 70)
    
    # Khối Project
    proj_block = telemetry_v2.get("project", {})
    logger.info(f"[PROJECT]")
    logger.info(f"  - Công suất P_ac:   {proj_block.get('P_ac')} W")
    logger.info(f"  - Công suất P_dc:   {proj_block.get('P_dc')} W")
    logger.info(f"  - Sản lượng ngày:   {proj_block.get('E_daily')} kWh")
    logger.info(f"  - Tổng sản lượng:   {proj_block.get('E_total')} kWh")
    logger.info(f"  - Nhiệt độ TB:      {proj_block.get('Temp_C')} °C")
    logger.info(f"  - Mức cảnh báo:     {proj_block.get('severity')}")

    # Khối Inverters
    invs_block = telemetry_v2.get("inverters", [])
    logger.info(f"[INVERTERS] ({len(invs_block)} thiết bị)")
    for i_item in invs_block:
        ac_info = i_item.get("ac", {})
        logger.info(f"  - SN: {i_item.get('serial_number')}, P_ac={ac_info.get('P_ac')} W, V_a={ac_info.get('V_a')} V, I_a={ac_info.get('I_a')} A, MPPTs={len(i_item.get('mppts', []))}")

    # Khối Grid
    grid_block = telemetry_v2.get("grid")
    if grid_block:
        logger.info(f"[GRID]")
        logger.info(f"  - P_grid_total:     {grid_block.get('p_grid_total')} W")
        logger.info(f"  - U_a / U_b / U_c:  {grid_block.get('u_a')} / {grid_block.get('u_b')} / {grid_block.get('u_c')} V")
        logger.info(f"  - I_a / I_b / I_c:  {grid_block.get('i_a')} / {grid_block.get('i_b')} / {grid_block.get('i_c')} A")
        logger.info(f"  - Hệ số PF:         {grid_block.get('pf')}")
        logger.info(f"  - Tần số F:         {grid_block.get('f')} Hz")
        logger.info(f"  - Xuất / Nhập ngày: {grid_block.get('e_export_daily')} / {grid_block.get('e_import_daily')} kWh")
    else:
        logger.info(f"[GRID]: None (Dự án không có Meter hoặc Meter chưa ghi nhận dữ liệu)")

    # Khối Load
    load_block = telemetry_v2.get("load")
    if load_block:
        logger.info(f"[LOAD]")
        logger.info(f"  - P_load:           {load_block.get('p_load')} W")
        logger.info(f"  - Tiêu thụ ngày:    {load_block.get('e_daily')} kWh")
        logger.info(f"  - Tổng tiêu thụ:    {load_block.get('e_total')} kWh")
    else:
        logger.info(f"[LOAD]: None")

    # Khối Batteries
    batt_block = telemetry_v2.get("batteries", [])
    logger.info(f"[BATTERIES] ({len(batt_block)} pin lưu trữ)")
    for b_item in batt_block:
        logger.info(f"  - SN: {b_item.get('serial_number')}, SOC={b_item.get('bms_batt_soc')}%, SOH={b_item.get('bms_batt_soh')}%, P_batt={b_item.get('inv_batt_p')} W, V={b_item.get('inv_batt_u')} V, I={b_item.get('inv_batt_i')} A")

    # Xuất file JSON nếu có chỉ định hoặc mặc định
    out_path = output_file or "telemetry_v2_output.json"
    try:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(telemetry_v2, f, ensure_ascii=False, indent=2)
        logger.info(f"\n-> Đã lưu Payload Telemetry V2 thành công vào file: {os.path.abspath(out_path)}")
    except Exception as e:
        logger.error(f"Không thể ghi file {out_path}: {e}")

    # In JSON đầy đủ
    print("\n" + "=" * 70)
    print("   JSON PAYLOAD TELEMETRY V2 HOÀN CHỈNH:")
    print("=" * 70)
    print(json.dumps(telemetry_v2, ensure_ascii=False, indent=2))
    print("=" * 70 + "\n")

    return telemetry_v2


# ==============================================================================
# HÀM KIỂM THỬ TƯƠNG THÍCH VỚI PYTEST
# ==============================================================================
def test_telemetry_v2_generation(tmp_path):
    """Test kiểm tra toàn bộ luồng tạo Telemetry V2 tự động qua pytest."""
    m_path = str(tmp_path / "meta_test.db")
    c_path = str(tmp_path / "cache_test.db")
    r_path = str(tmp_path / "rt_test.db")

    m_db = MetadataDB(m_path)
    from backend.models.project import ProjectCreate
    from backend.models.inverter import InverterCreate
    from backend.models.meter import MeterCreate
    from backend.models.battery import BatteryCreate

    # 1. Tạo project
    p_id = m_db.post_project(ProjectCreate(name="Test Plant", telemetry_version="v2"))

    # 2. Tạo inverter
    m_db.upsert_inverter(InverterCreate(
        project_id=p_id,
        brand="Solis",
        model="S6-EH3P99.9K10-NV-YD-H",
        serial_number="SOLIS99K001",
        slave_id=1,
        comm_id=1,
        capacity_kw=99.9,
        rate_dc_kwp=200.0,
        rate_ac_kw=99.9,
        mppt_count=10,
        string_count=10,
        strings_per_mppt=1,
        phase_count=3
    ))

    # 3. Tạo meter
    m_db.post_meter(MeterCreate(
        project_id=p_id,
        brand="Goodwe",
        model="DG_M330",
        serial_number="METER001",
        slave_id=120,
        comm_id=1,
        location="GRID",
        ct_direct="LOAD_TO_GRID"
    ))

    # 4. Tạo battery
    m_db.post_battery(BatteryCreate(
        project_id=p_id,
        brand="Solis",
        model="S6-EH3P99.9K10-NV-YD-H",
        serial_number="BATT001",
        capacity_kwh=100.0,
        capacity_ah=200.0
    ))

    # 5. Chạy test với force_mock=True
    payload = run_telemetry_v2_test(
        project_id=p_id,
        force_mock=True,
        metadata_db_path=m_path,
        cache_db_path=c_path,
        realtime_db_path=r_path,
        output_file=str(tmp_path / "output.json")
    )

    # 6. Kiểm tra các khối chuẩn của Telemetry V2
    assert "project" in payload, "Khối 'project' bị thiếu trong payload V2"
    assert "inverters" in payload, "Khối 'inverters' bị thiếu trong payload V2"
    assert "grid" in payload, "Khối 'grid' bị thiếu trong payload V2"
    assert "load" in payload, "Khối 'load' bị thiếu trong payload V2"
    assert "batteries" in payload, "Khối 'batteries' bị thiếu trong payload V2"

    assert len(payload["inverters"]) == 1
    assert payload["inverters"][0]["serial_number"] == "SOLIS99K001"
    assert len(payload["inverters"][0]["mppts"]) == 10

    assert payload["grid"] is not None
    assert payload["load"] is not None
    assert len(payload["batteries"]) == 1
    assert payload["batteries"][0]["serial_number"] == "BATT001"


# ==============================================================================
# ENTRY POINT CHO CLI VÀ DOCKER
# ==============================================================================
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Script kiểm thử đọc thiết bị Inverter, Battery, Meter và xuất Telemetry V2."
    )
    parser.add_argument(
        "--project-id", type=int, default=None,
        help="ID dự án cần kiểm tra (mặc định lấy dự án đầu tiên trong database)"
    )
    parser.add_argument(
        "--from-cache", action="store_true",
        help="Lấy trực tiếp dữ liệu đo đếm thực tế có sẵn từ CacheDB (không tranh chấp cổng Modbus TCP/RTU với tiến trình Polling nền)"
    )
    parser.add_argument(
        "--mock-if-offline", action="store_true",
        help="Tự động sinh mock data nếu thiết bị phần cứng offline/không phản hồi"
    )
    parser.add_argument(
        "--force-mock", action="store_true",
        help="Ép buộc dùng dữ liệu mẫu giả lập mà không kết nối phần cứng Modbus"
    )
    parser.add_argument(
        "--output", type=str, default="telemetry_v2_output.json",
        help="Đường dẫn file lưu kết quả JSON (mặc định: telemetry_v2_output.json)"
    )
    parser.add_argument(
        "--meta-db", type=str, default=None,
        help="Đường dẫn tùy chọn tới metadata.db"
    )
    parser.add_argument(
        "--cache-db", type=str, default=None,
        help="Đường dẫn tùy chọn tới cache.db"
    )
    parser.add_argument(
        "--realtime-db", type=str, default=None,
        help="Đường dẫn tùy chọn tới realtime.db"
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true",
        help="In log chi tiết quá trình quét và tính toán"
    )

    args = parser.parse_args()

    try:
        run_telemetry_v2_test(
            project_id=args.project_id,
            mock_if_offline=args.mock_if_offline,
            force_mock=args.force_mock,
            from_cache=args.from_cache,
            output_file=args.output,
            metadata_db_path=args.meta_db,
            cache_db_path=args.cache_db,
            realtime_db_path=args.realtime_db,
            verbose=args.verbose
        )
    except Exception as exc:
        print(f"\n[LỖI] Quá trình kiểm thử thất bại: {exc}", file=sys.stderr)
        sys.exit(1)
