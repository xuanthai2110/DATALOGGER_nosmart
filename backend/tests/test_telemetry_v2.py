#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
backend/tests/test_telemetry_v2.py — Script trích xuất dữ liệu đo đếm từ CacheDB (do tiến trình Polling thu thập),
tính toán Lưới/Tải và đóng gói xuất Payload Telemetry V2 chuẩn của hệ thống Datalogger.

Tính năng:
1. Đọc thông tin dự án và danh sách thiết bị (Inverters, Meters, Batteries) từ MetadataDB.
2. Trích xuất trực tiếp dữ liệu đo đếm thực tế đang lưu trong RAM CacheDB (không tranh chấp cổng Modbus TCP/RTU).
3. Tự động tính toán Lưới (Grid) và Phụ tải (Load) thông qua GridLoadService theo vị trí và chiều CT.
4. Đóng gói Payload Telemetry V2 hoàn chỉnh gồm 5 khối: project, inverters, grid, load, batteries.
5. Hiển thị báo cáo tóm tắt trực quan, in đẹp JSON (pretty print) và xuất ra file.
6. Tương thích hoàn toàn với pytest (pytest backend/tests/test_telemetry_v2.py).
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


def generate_mock_inverter_data(inv) -> Tuple[Dict[str, Any], List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    """Tạo dữ liệu mẫu đại diện cho một Inverter khi chạy kiểm thử tự động."""
    now_iso = datetime.now().astimezone().isoformat()
    mppt_count = getattr(inv, "mppt_count", None) or 10
    strings_per_mppt = getattr(inv, "strings_per_mppt", None) or 1
    string_count = getattr(inv, "string_count", None) or (mppt_count * strings_per_mppt)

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
        "p_load_w": 12500.0,
        "p_backup_w": 0.0,
        "e_load_daily": 85.5,
        "e_load_total": 24500.0,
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


def build_and_print_telemetry_v2(
    project_id: Optional[int] = None,
    force_mock: bool = False,
    output_file: Optional[str] = None,
    metadata_db_path: Optional[str] = None,
    cache_db_path: Optional[str] = None,
    realtime_db_path: Optional[str] = None,
    verbose: bool = False
) -> Dict[str, Any]:
    """Đọc dữ liệu từ CacheDB, tính toán và xuất Telemetry V2 Payload.
    
    Returns:
        Dict chứa payload Telemetry V2 hoàn chỉnh.
    """
    setup_logger(verbose)
    logger = logging.getLogger("TelemetryV2Builder")

    meta_path = metadata_db_path or settings.METADATA_DB
    cache_path = cache_db_path or settings.CACHE_DB
    rt_path = realtime_db_path or settings.REALTIME_DB

    logger.info("=" * 70)
    logger.info("   ĐÓNG GÓI VÀ XUẤT PAYLOAD TELEMETRY V2 TỪ CACHEDB")
    logger.info("=" * 70)
    logger.info(f"Metadata DB: {meta_path}")
    logger.info(f"Cache DB:    {cache_path}")
    logger.info(f"Realtime DB: {rt_path}")

    meta_db = MetadataDB(meta_path)
    cache_db = CacheDB(cache_path)
    realtime_db = RealtimeDB(rt_path)
    grid_load_svc = GridLoadService(cache_db=cache_db, metadata_db=meta_db)
    telemetry_svc = TelemetryService(realtime_db=realtime_db)

    # 1. Tìm dự án cần xuất Telemetry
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
    logger.info(f"-> Dự án: ID={p_id} | Tên: '{target_project.name}' | Server ID: {target_project.server_id}")

    # 2. Lấy danh sách thiết bị thuộc dự án
    inverters = meta_db.get_inverters_by_project(p_id)
    meters = meta_db.get_meters_by_project(p_id)
    batteries = meta_db.get_batteries_by_project(p_id)
    active_inverters = [inv for inv in inverters if getattr(inv, "is_active", True)]

    logger.info(f"-> Thiết bị cấu hình:")
    logger.info(f"   * Inverters: {len(active_inverters)}/{len(inverters)} đang hoạt động")
    logger.info(f"   * Meters:    {len(meters)} thiết bị")
    logger.info(f"   * Batteries: {len(batteries)} thiết bị")

    # 3. Trích xuất dữ liệu Inverter từ CacheDB
    logger.info("\n--- BƯỚC 1: TRÍCH XUẤT DỮ LIỆU INVERTER TỪ CACHEDB ---")
    cached_inv_count = 0
    for inv in active_inverters:
        if force_mock:
            ac_d, mppt_list, str_list, err_d = generate_mock_inverter_data(inv)
            cache_db.upsert_inverter_ac(inv.id, p_id, ac_d)
            for m in mppt_list:
                cache_db.upsert_mppt(inv.id, m["mppt_index"], p_id, m["data"])
            for s in str_list:
                cache_db.upsert_string(inv.id, s["string_id"], p_id, s["mppt_id"], s["i_string"])
            cache_db.upsert_error(inv.id, p_id, err_d["status_code"], err_d["fault_code"],
                                  err_d["status_text"], err_d["fault_text"], err_d["fault_json"])
            cached_inv_count += 1
            logger.info(f"  [MOCK] Inverter {inv.id} (SN: {inv.serial_number})")
        else:
            cached_ac = cache_db.get_ac_cache(inv.id, max_age_seconds=None)
            if cached_ac:
                cached_inv_count += 1
                logger.info(f"  [CACHE THỰC TẾ] Inverter {inv.id} (SN: {inv.serial_number}): P_ac={cached_ac.get('P_ac')} W, E_daily={cached_ac.get('E_daily')} kWh, V_a={cached_ac.get('V_a')} V, I_a={cached_ac.get('I_a')} A")
            else:
                logger.warning(f"  [CHƯA CÓ CACHE] Inverter {inv.id} (SN: {inv.serial_number}): Đang chờ Polling đọc dữ liệu.")

    # 4. Trích xuất dữ liệu Meter từ CacheDB
    logger.info("\n--- BƯỚC 2: TRÍCH XUẤT DỮ LIỆU METER TỪ CACHEDB ---")
    for m in meters:
        if force_mock:
            m_data = generate_mock_meter_data()
            cache_db.upsert_meter_cache(m.id, p_id, m_data)
            logger.info(f"  [MOCK] Meter {m.id} (SN: {m.serial_number})")
        else:
            c_m = cache_db.get_meter_cache(m.id, max_age_seconds=None)
            if c_m:
                p_disp = c_m.get('P_total') if c_m.get('P_total') is not None else c_m.get('p_total')
                u_disp = c_m.get('V_a') if c_m.get('V_a') is not None else c_m.get('v_a')
                f_disp = c_m.get('F') if c_m.get('F') is not None else c_m.get('f')
                logger.info(f"  [CACHE THỰC TẾ] Meter {m.id} (SN: {m.serial_number}): P_total={p_disp} W, U_a={u_disp} V, F={f_disp} Hz")
            else:
                logger.warning(f"  [CHƯA CÓ CACHE] Meter {m.id} (SN: {m.serial_number})")

    # 5. Trích xuất dữ liệu Battery từ CacheDB
    logger.info("\n--- BƯỚC 3: TRÍCH XUẤT DỮ LIỆU BATTERY TỪ CACHEDB ---")
    c_b_list = cache_db.get_battery_cache_by_project(p_id, max_age_seconds=None)
    for b in batteries:
        if force_mock:
            b_data = generate_mock_battery_data(b.serial_number)
            cache_db.upsert_battery_cache(b.serial_number, p_id, b_data)
            logger.info(f"  [MOCK] Battery {b.id} (SN: {b.serial_number})")
        else:
            matched = next((row for row in c_b_list if row.get("serial_number") == b.serial_number), None)
            if matched:
                logger.info(f"  [CACHE THỰC TẾ] Battery {b.id} (SN: {b.serial_number}): SOC={matched.get('bms_batt_soc')}%, SOH={matched.get('bms_batt_soh')}%, P_batt={matched.get('inv_batt_p')} W, V={matched.get('inv_batt_u')} V")
            else:
                logger.warning(f"  [CHƯA CÓ CACHE] Battery {b.id} (SN: {b.serial_number})")

    # 6. Tính toán Lưới (Grid) và Phụ tải (Load)
    logger.info("\n--- BƯỚC 4: TÍNH TOÁN LƯỚI (GRID) VÀ PHỤ TẢI (LOAD) ---")
    calc_res = grid_load_svc.process_project(p_id)
    if calc_res:
        grid_res, load_res = calc_res
        logger.info(f"  * P_grid_total: {grid_res.get('p_grid_total')} W")
        logger.info(f"  * P_load:       {load_res.get('p_load')} W")
        logger.info(f"  * E_load_daily: {load_res.get('e_daily')} kWh")
    else:
        logger.info("  (Giữ nguyên trạng thái Grid/Load hiện có trong CacheDB)")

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
        logger.error("Không tạo được Payload Telemetry! (Chưa có bản ghi Inverter AC nào trong CacheDB)")
        logger.info("GỢI Ý: Chờ tiến trình polling quét ít nhất 1 chu kỳ, hoặc chạy với cờ `--mock`.")
        return {}

    telemetry_v2 = payload_list[0]

    # In tóm tắt 5 khối dữ liệu
    logger.info("\n" + "=" * 70)
    logger.info("   TÓM TẮT DỮ LIỆU TELEMETRY V2")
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
        logger.info(f"[GRID]: None")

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

    # Ghi file JSON nếu có
    out_path = output_file or "telemetry_v2_output.json"
    try:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(telemetry_v2, f, ensure_ascii=False, indent=2)
        logger.info(f"\n-> Đã lưu Payload Telemetry V2 vào file: {os.path.abspath(out_path)}")
    except Exception as e:
        logger.error(f"Không thể ghi file {out_path}: {e}")

    # In toàn văn JSON đẹp mắt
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
        brand="Solis",
        model="S6_EH3P_Meter",
        serial_number="METER001",
        slave_id=1,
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

    # 5. Chạy hàm với force_mock=True
    payload = build_and_print_telemetry_v2(
        project_id=p_id,
        force_mock=True,
        metadata_db_path=m_path,
        cache_db_path=c_path,
        realtime_db_path=r_path,
        output_file=str(tmp_path / "output.json")
    )

    # 6. Kiểm tra các khối chuẩn
    assert "project" in payload, "Khối 'project' bị thiếu"
    assert "inverters" in payload, "Khối 'inverters' bị thiếu"
    assert "grid" in payload, "Khối 'grid' bị thiếu"
    assert "load" in payload, "Khối 'load' bị thiếu"
    assert "batteries" in payload, "Khối 'batteries' bị thiếu"
    assert len(payload["inverters"]) == 1
    assert payload["inverters"][0]["serial_number"] == "SOLIS99K001"
    assert len(payload["inverters"][0]["mppts"]) == 10
    assert payload["grid"] is not None
    assert payload["load"] is not None
    assert len(payload["batteries"]) == 1


# ==============================================================================
# ENTRY POINT CHO DOCKER VÀ CLI
# ==============================================================================
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Script đóng gói và in Payload Telemetry V2 từ CacheDB (không tranh chấp cổng Modbus)."
    )
    parser.add_argument(
        "--project-id", type=int, default=None,
        help="ID dự án cần kiểm tra (mặc định: lấy dự án đầu tiên trong database)"
    )
    parser.add_argument(
        "--mock", action="store_true",
        help="Ép buộc nạp dữ liệu mẫu giả lập thay vì lấy từ CacheDB"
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
        help="In log chi tiết"
    )

    args = parser.parse_args()

    try:
        build_and_print_telemetry_v2(
            project_id=args.project_id,
            force_mock=args.mock,
            output_file=args.output,
            metadata_db_path=args.meta_db,
            cache_db_path=args.cache_db,
            realtime_db_path=args.realtime_db,
            verbose=args.verbose
        )
    except Exception as exc:
        print(f"\n[LỖI] Quá trình xuất Telemetry V2 thất bại: {exc}", file=sys.stderr)
        sys.exit(1)
