"""
web/routes/scan_route.py — POST /api/scan
Refactored to support background scanning and cancellation.
"""
from fastapi import APIRouter, Body, BackgroundTasks, Depends
from fastapi.responses import JSONResponse
from typing import Optional
from backend.services.setup_service import SetupService
from dataclasses import asdict
from backend.models.inverter import InverterCreate
import logging
import time
import threading
import os
import importlib
from backend.core import settings as app_config

def get_project_service():
    from backend.db_manager import MetadataDB, RealtimeDB
    from backend.services.project_service import ProjectService
    return ProjectService(MetadataDB(app_config.METADATA_DB), RealtimeDB(app_config.REALTIME_DB))

router = APIRouter(tags=["scan"])
logger = logging.getLogger(__name__)

def _get_driver_filename(brand: str, model: str) -> str:
    clean_model = model.lower().replace("-", "_").replace(".", "_")
    return f"{brand.lower()}_{clean_model}.py"

def _find_comm_id(comm: dict) -> Optional[int]:
    from typing import Optional
    comm_id = comm.get("id")
    if comm_id:
        return int(comm_id)
    try:
        from backend.db_manager import MetadataDB
        db = MetadataDB(app_config.METADATA_DB)
        comms = db.get_comm_config()
        for c in comms:
            if c.comm_type == comm.get("comm_type"):
                if c.comm_type in ("TCP", "HTTP"):
                    default_port = 80 if c.comm_type == "HTTP" else 502
                    if c.host == comm.get("host") and int(c.port or default_port) == int(comm.get("port") or default_port):
                        return c.id
                else:
                    if c.com_port and comm.get("com_port") and c.com_port.strip() == comm.get("com_port").strip():
                        return c.id
    except Exception as e:
        logger.error(f"[Scan] Fallback comm lookup failed: {e}")
    return None

def _is_multi_master(comm: dict) -> bool:
    """Xác định cổng RS485 có đang chạy chế độ Multi Master hay không."""
    if "multi_master" in comm and comm["multi_master"] is not None:
        return bool(comm["multi_master"])
    comm_id = _find_comm_id(comm)
    if comm_id:
        try:
            from backend.db_manager import MetadataDB
            db = MetadataDB(app_config.METADATA_DB)
            comms = db.get_comm_config()
            for c in comms:
                if c.id == comm_id:
                    return bool(getattr(c, "multi_master", False))
        except Exception as e:
            logger.warning(f"[Scan] Failed to lookup multi_master for comm {comm_id}: {e}")
    from backend.core import settings
    return getattr(settings, "MODBUS_MULTI_MASTER", False)

def normalize_type_code(tc):
    if tc is None:
        return set()
    if isinstance(tc, int):
        return {tc}
    if isinstance(tc, set):
        return tc
    if isinstance(tc, list):
        res = set()
        for x in tc:
            res.update(normalize_type_code(x))
        return res
    if isinstance(tc, str):
        tc = tc.strip()
        if not tc:
            return set()
        if "," in tc:
            res = set()
            for part in tc.split(","):
                res.update(normalize_type_code(part.strip()))
            return res
        if tc.lower().startswith("0x"):
            try:
                return {int(tc, 16)}
            except:
                pass
        else:
            try:
                return {int(tc)}
            except:
                pass
        return {tc}
    return {tc}

@router.get("/models")
def get_models():
    try:
        from backend.services.detect_service import SUNGROW_MODEL, HUAWEI_MODEL
        drivers_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "drivers", "inverters")
        existing_files = set(os.listdir(drivers_dir))

        valid_sungrow = [m["model"] for m in SUNGROW_MODEL if _get_driver_filename("Sungrow", m["model"]) in existing_files]
        valid_huawei = [m["model"] for m in HUAWEI_MODEL if _get_driver_filename("Huawei", m["model"]) in existing_files]

        return {
            "Sungrow": sorted(list(set(valid_sungrow))),
            "Huawei": sorted(list(set(valid_huawei))),
            "GoodWe": ["GW80KMT", "GW100K-GT", "GW150K-GT-G10"],
            "Solis": ["100K", "110K", "S6_EH3P", "S6_EH3P10K", "S6_EH3P99_9K10_NV_YD_H"],
            "Renac": ["NAC80K"],
        }
    except Exception as e:
        logger.error(f"[scan/models] Error: {e}")
        return {"Sungrow": [], "Huawei": [], "GoodWe": [], "Solis": [], "Renac": []}

# Global state for scanning
class ScanState:
    def __init__(self):
        self.is_running = False
        self.stop_requested = False
        self.progress = 0  # Current Slave ID
        self.total = 0     # End Slave ID
        self.results = []
        self.error = None
        self.lock = threading.Lock()

scan_state = ScanState()
meter_scan_state = ScanState()

# ... (Existing inverter scan functions) ...

def background_meter_scan(comm: dict):
    global meter_scan_state
    
    brand = comm.get("brand")
    model = comm.get("model")
    slave_start = int(comm.get("slave_id_start", 1))
    slave_end = int(comm.get("slave_id_end", 30))
    comm_id = _find_comm_id(comm)
    
    if comm_id:
        try:
            from backend.db_manager import MetadataDB
            db = MetadataDB(app_config.METADATA_DB)
            db.set_setting(f"scanning_comm_{comm_id}", "true")
        except Exception as e:
            logger.error(f"[MeterScan] Failed to set scanning status for comm {comm_id}: {e}")
    
    with meter_scan_state.lock:
        meter_scan_state.is_running = True
        meter_scan_state.stop_requested = False
        meter_scan_state.progress = slave_start
        meter_scan_state.total = slave_end
        meter_scan_state.results = []
        meter_scan_state.error = None

    transport = None
    try:
        from backend.services.polling_service import PollingService
        from backend.db_manager import MetadataDB, RealtimeDB, CacheDB
        from backend.services.project_service import ProjectService
        
        # Cần một polling service tạm thời để thực hiện quét thiết bị
        m_db = MetadataDB(app_config.METADATA_DB)
        r_db = RealtimeDB(app_config.REALTIME_DB)
        c_db = CacheDB(app_config.CACHE_DB)
        p_svc = ProjectService(m_db, r_db)
        
        ps = PollingService(p_svc, c_db, r_db)
        
        transport = _get_transport(comm)
        
        for slave_id in range(slave_start, slave_end + 1):
            with meter_scan_state.lock:
                if meter_scan_state.stop_requested: break
                meter_scan_state.progress = slave_id

            try:
                # Dùng logic scan_meters đã viết trong PollingService
                driver = ps._get_meter_driver(brand, transport, slave_id, model)
                if driver:
                    data = driver.read_all()
                    if data:
                        sn = driver.read_serial_number()
                        res = {
                            "brand": brand,
                            "model": model,
                            "slave_id": slave_id,
                            "serial_number": sn,
                            "v_a": data.get("v_a"),
                            "p_total": data.get("p_total")
                        }
                        with meter_scan_state.lock:
                            meter_scan_state.results.append(res)
            except Exception as e:
                logger.debug(f"[MeterScan] Error at sid {slave_id}: {e}")

    except Exception as e:
        logger.error(f"[MeterScan] Critical error: {e}")
        with meter_scan_state.lock:
            meter_scan_state.error = str(e)
    finally:
        if transport: transport.close()
        with meter_scan_state.lock:
            meter_scan_state.is_running = False
        if comm_id:
            try:
                from backend.db_manager import MetadataDB
                db = MetadataDB(app_config.METADATA_DB)
                db.set_setting(f"scanning_comm_{comm_id}", "false")
            except Exception as e:
                logger.error(f"[MeterScan] Failed to clear scanning status for comm {comm_id}: {e}")

@router.get("/meters/models")
def get_meter_models():
    # Danh sách các meter driver hiện có
    return {
        "Chint": ["DTSU666"],
        "Acrel": ["DTSD1352"],
        "Goodwe": ["DG_M330"],
        "Eastron": ["SDM630CT"],
        "Huawei": ["SmartLogger_Meter"],
        "Solis": ["S6_METER", "S6_EH3P", "S6_EH3P10K", "S6_EH3P99_9K10_NV_YD_H"]
    }

@router.post("/meters/start")
def start_meter_scan(background_tasks: BackgroundTasks, body: dict = Body(...)):
    global meter_scan_state
    with meter_scan_state.lock:
        if meter_scan_state.is_running:
            return JSONResponse(status_code=400, content={"ok": False, "error": "Meter scan already running"})
    
    comm = body.get("comm", {})
    background_tasks.add_task(background_meter_scan, comm)
    return {"ok": True, "message": "Meter scan started"}

@router.get("/meters/status")
def get_meter_scan_status():
    with meter_scan_state.lock:
        return {
            "is_running": meter_scan_state.is_running,
            "progress": meter_scan_state.progress,
            "total": meter_scan_state.total,
            "results": meter_scan_state.results,
            "error": meter_scan_state.error
        }

@router.post("/meters/stop")
def stop_meter_scan():
    with meter_scan_state.lock:
        meter_scan_state.stop_requested = True
    return {"ok": True}

@router.post("/meters/save")
def save_meters(body: dict = Body(...)):
    from backend.models.meter import MeterCreate
    svc = get_project_service()
    meters_in = body.get("meters", [])
    project_id = body.get("project_id")
    if not project_id:
        return JSONResponse(status_code=400, content={"ok": False, "error": "project_id is required"})
        
    saved = 0
    for m in meters_in:
        m["project_id"] = project_id
        # Nếu không có serial_number (read_serial_number trả về None), user phải nhập tay từ frontend
        # Ở đây ta giả định data đã hợp lệ
        svc.create_meter(MeterCreate(**m))
        saved += 1
    return {"ok": True, "saved": saved}

def _get_driver_class(driver_name: str, brand: str = None, model: str = None):
    if brand and model:
        # Dynamic import: e.g. sungrow_sg110cx.py -> Sungrowsg110cx
        clean_model_mod = model.lower().replace("-", "_").replace(".", "_")
        module_name = f"backend.drivers.inverters.{brand.lower()}_{clean_model_mod}"
        clean_model_class = model.replace("-", "").replace(".", "").lower()
        candidates = [
            f"{brand.capitalize()}{clean_model_class}",
            f"{brand.capitalize()}{clean_model_class.replace('_', '')}",
            f"{brand.upper()}{clean_model_class.replace('_', '')}",
            f"{brand.capitalize()}_{model}",
        ]
        try:
            module = importlib.import_module(module_name)
            for c_name in candidates:
                if hasattr(module, c_name):
                    return getattr(module, c_name)
            # Quét các class kế thừa BaseDriver trong module
            from backend.drivers.inverters.base import BaseDriver
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if isinstance(attr, type) and issubclass(attr, BaseDriver) and attr is not BaseDriver:
                    return attr
        except Exception as e:
            logger.error(f"[Scan] Thiếu driver cho {brand} model '{model}' (không tìm thấy module {module_name}): {e}")
            raise ValueError(f"Driver logic class not found for {brand} {model}")

    # Fallback to old behavior
    if driver_name == "Huawei":
        from backend.drivers.inverters.huawei_sun2000_110ktl import Huaweisun2000110ktl
        return Huaweisun2000110ktl
    elif driver_name == "Sungrow":
        from backend.drivers.inverters.sungrow_sg110cx import Sungrowsg110cx
        return Sungrowsg110cx
    elif driver_name == "Solis":
        from backend.drivers.inverters.solis_s6_eh3p import Soliss6eh3p
        return Soliss6eh3p
    elif driver_name == "Canadian":
        from backend.drivers.inverters.canadian_csi110KTL1400GL02E import Canadiancsi110KTL1400GL02E
        return Canadiancsi110KTL1400GL02E
    elif driver_name == "GoodWe":
        from backend.drivers.inverters.goodwe_gw80kmt import Goodwegw80kmt
        return Goodwegw80kmt
    elif driver_name == "Renac":
        from backend.drivers.inverters.renac_nac80k import Renacnac80k
        return Renacnac80k
    elif driver_name == "FoxESS":
        from backend.drivers.inverters.foxess_r110_g2 import Foxessr110g2
        return Foxessr110g2
    raise ValueError(f"Unknown driver: {driver_name}")

def _get_transport(comm: dict):
    if comm["comm_type"] == "HTTP":
        from backend.communication.http import HTTPTransport
        t = HTTPTransport(
            host=comm["host"],
            port=comm.get("port", 80),
            timeout=comm.get("timeout", 3.0),
        )
        t.connect()
        return t
    if comm["comm_type"] == "TCP":
        from backend.communication.modbus_tcp import ModbusTCP
        t = ModbusTCP(
            host=comm["host"], 
            port=comm.get("port", 502),
            timeout=comm.get("timeout", 1.0)
        )
        t.connect()
        return t
    else:
        from backend.communication.modbus_rtu import ModbusRTU
        is_mm = _is_multi_master(comm)
        logger.info(f"[Scan] Initializing ModbusRTU on {comm.get('com_port')} with multi_master={is_mm}")
        t = ModbusRTU(
            port=comm["com_port"].strip(),
            baudrate=comm.get("baudrate", 9600),
            bytesize=comm.get("databits", 8),
            parity=comm.get("parity", "N"),
            stopbits=comm.get("stopbits", 1),
            timeout=comm.get("timeout", 1.0),
            retries=2, # Tối ưu khi Scan: chỉ thử tối đa 2 lần để không kẹt lâu ở Slave trống
            multi_master=is_mm,
            bus_wait_timeout=2.5, # Tối ưu khi Scan: chỉ chờ im lặng tối đa 2.5s thay vì 6s
        )
        t.connect()
        return t

def background_scan(comm: dict):
    global scan_state
    
    driver_name = comm.get("driver", "Huawei")
    brand_selected = comm.get("brand")
    model_selected = comm.get("model")
    slave_start = int(comm.get("slave_id_start", 1))
    slave_end = int(comm.get("slave_id_end", 30))
    comm_id = _find_comm_id(comm)
    
    if comm_id:
        try:
            from backend.db_manager import MetadataDB
            db = MetadataDB(app_config.METADATA_DB)
            db.set_setting(f"scanning_comm_{comm_id}", "true")
        except Exception as e:
            logger.error(f"[Scan] Failed to set scanning status for comm {comm_id}: {e}")
    
    # Retrieve detect info if specified
    detect_info = None
    if brand_selected and model_selected:
        try:
            from backend.services.detect_service import SUNGROW_MODEL, HUAWEI_MODEL, GOODWE_MODEL, SOLIS_MODEL, RENAC_MODEL
            if brand_selected.lower() == "sungrow":
                detect_info = next((m for m in SUNGROW_MODEL if m["model"] == model_selected), None)
            elif brand_selected.lower() == "huawei":
                detect_info = next((m for m in HUAWEI_MODEL if m["model"] == model_selected), None)
            elif brand_selected.lower() == "goodwe":
                detect_info = next((m for m in GOODWE_MODEL if m["model"] == model_selected), None)
            elif brand_selected.lower() == "solis":
                detect_info = next((m for m in SOLIS_MODEL if m["model"] == model_selected), None)
            elif brand_selected.lower() == "renac":
                detect_info = next((m for m in RENAC_MODEL if m["model"] == model_selected), None)
        except Exception as e:
            logger.error(f"Error loading models from detect_service: {e}")

    with scan_state.lock:
        scan_state.is_running = True
        scan_state.stop_requested = False
        scan_state.progress = slave_start
        scan_state.total = slave_end
        scan_state.results = []
        scan_state.error = None

    transport = None
    try:
        DriverClass = _get_driver_class(driver_name, brand_selected, model_selected)
        transport = _get_transport(comm)
        
        for slave_id in range(slave_start, slave_end + 1):
            with scan_state.lock:
                if scan_state.stop_requested:
                    logger.info("[Scan] Cancellation requested by user.")
                    break
                scan_state.progress = slave_id

            success = False
            for attempt in range(2):
                try:
                    driver = DriverClass(transport, slave_id=slave_id)
                    info = driver.read_info()
                    # Check serial_number AND is_active (Huawei driver returns is_active=False on error)
                    if info and info.get("serial_number") and info.get("is_active", True):
                        
                        # If detect info exists, match type_code before appending
                        if detect_info:
                            hw_tcs = normalize_type_code(info.get("type_code"))
                            ex_tcs = normalize_type_code(detect_info.get("type_code"))
                            
                            if hw_tcs and ex_tcs and not (hw_tcs & ex_tcs):
                                logger.warning(f"[Scan] Slave {slave_id} rejected: Hardware TypeCode {info.get('type_code')} != Expected {detect_info.get('type_code')}")
                                break  # Reject immediately and move to next slave
                            
                            try:
                                str_mppt = str(detect_info.get("string_mppt", "1"))
                                mppt_count = detect_info.get("mppt", 1)
                                if ";" in str_mppt:
                                    total_strings = sum(int(x) for x in str_mppt.split(";") if x.isdigit())
                                    info["strings_per_mppt"] = None  # Phức tạp nên không gán chung
                                  
                                else:
                                    spm = int(str_mppt)
                                    total_strings = spm * mppt_count
                                    info["strings_per_mppt"] = spm
                            except Exception:
                                mppt_count = detect_info.get("mppt", 1)
                                total_strings = 1
                                info["strings_per_mppt"] = 1
                            
                            info["mppt_count"] = mppt_count
                            info["string_count"] = total_strings
                            info["capacity_kw"] = detect_info.get("p_ac")
                            info["rate_ac_kw"] = detect_info.get("p_ac")
                            info["rate_dc_kwp"] = detect_info.get("p_dc")
                            # override brand and model if user manually selected them
                            info["brand"] = brand_selected
                            info["model"] = model_selected
                            
                            logger.info(f"[Scan] TypeCode valid: {info.get('type_code')} in {detect_info.get('type_code')}")

                        detected_brand = info.get("brand")
                        detected_model = info.get("model")
                        if detected_brand and detected_model:
                            drivers_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "drivers", "inverters")
                            expected_driver_file = _get_driver_filename(detected_brand, detected_model)
                            if not os.path.isfile(os.path.join(drivers_dir, expected_driver_file)):
                                logger.warning(
                                    f"[Scan] Thiếu driver cho {detected_brand} model '{detected_model}' "
                                    f"tại Slave {slave_id} (chưa có file {expected_driver_file})"
                                )

                        info["slave_id"] = slave_id
                        with scan_state.lock:
                            scan_state.results.append(info)
                        logger.info(f"[Scan] Found inverter at slave {slave_id}: {info.get('serial_number')} ({detected_model})")
                        success = True
                        break
                except Exception as e:
                    logger.debug(f"[Scan] No inverter at slave {slave_id} (Attempt {attempt+1}): {e}")
                
                if not success and attempt == 0:
                    time.sleep(0.3)

    except Exception as e:
        logger.error(f"[Scan] Critical error: {e}", exc_info=True)
        with scan_state.lock:
            scan_state.error = str(e)
    finally:
        if transport:
            try: transport.close()
            except: pass
        with scan_state.lock:
            scan_state.is_running = False
            logger.info(f"[Scan] Finished. Found {len(scan_state.results)} inverters.")
        if comm_id:
            try:
                from backend.db_manager import MetadataDB
                db = MetadataDB(app_config.METADATA_DB)
                db.set_setting(f"scanning_comm_{comm_id}", "false")
            except Exception as e:
                logger.error(f"[Scan] Failed to clear scanning status for comm {comm_id}: {e}")

@router.post("/start")
def start_scan(background_tasks: BackgroundTasks, body: dict = Body(default=None)):
    global scan_state
    
    with scan_state.lock:
        if scan_state.is_running:
            return JSONResponse(status_code=400, content={"ok": False, "error": "A scan is already in progress."})
    
    from backend.api.comm_api import get_comm_service
    svc = get_comm_service()
    comms = svc.get_comm_config()
    comm = asdict(comms[-1]) if comms else {
        "comm_type": "TCP", "host": "127.0.0.1", "port": 502, "driver": "Huawei",
        "slave_id_start": 1, "slave_id_end": 30
    }
    
    if body and "comm" in body:
        b_comm = body["comm"]
        comm_id = b_comm.get("id")
        if comm_id and comms:
            matched = next((asdict(c) for c in comms if c.id == int(comm_id)), None)
            if matched:
                comm = matched
        comm.update(b_comm)

    if not (comm.get("brand") and comm.get("model")) and not comm.get("driver"):
        return JSONResponse(
            status_code=400,
            content={"ok": False, "error": "Driver/Brand/Model trống. Vui lòng tải lại trang (Ctrl+F5) để cập nhật frontend."}
        )

    background_tasks.add_task(background_scan, comm)
    return {"ok": True, "message": "Scan started in background."}

@router.get("/status")
def get_scan_status():
    global scan_state
    with scan_state.lock:
        return {
            "is_running": scan_state.is_running,
            "progress": scan_state.progress,
            "total": scan_state.total,
            "found_count": len(scan_state.results),
            "inverters": scan_state.results,
            "error": scan_state.error,
            "stop_requested": scan_state.stop_requested
        }

@router.post("/stop")
def stop_scan():
    global scan_state
    with scan_state.lock:
        if scan_state.is_running:
            scan_state.stop_requested = True
            return {"ok": True, "message": "Stop requested."}
        return {"ok": False, "message": "No scan running."}

@router.post("/save")
def save_inverters(body: dict = Body(...)):
    try:
        svc = get_project_service()
        inverters_in = body.get("inverters", [])
        saved = 0
        for inv in inverters_in:
            project_id = inv.get("project_id")
            if not project_id: continue
            
            # Gán inverter_index tự động nếu chưa có
            if not inv.get("inverter_index"):
                existing = svc.metadata_db.get_inverters_by_project(project_id)
                next_idx = max((x.inverter_index for x in existing if x.inverter_index is not None), default=0) + 1
                inv["inverter_index"] = next_idx
                logger.info(f"[Scan] Auto-assigned inverter_index={next_idx} for inverter SN={inv.get('serial_number')}")

            # Loại bỏ các trường thừa sinh ra trong lúc scan không có trong DB Schema
            inv.pop("type_code", None)

            svc.metadata_db.upsert_inverter(InverterCreate(**inv))
            saved += 1
        return {"ok": True, "saved": saved}
    except Exception as e:
        logger.error(f"[save-inverters] Error: {e}")
        return JSONResponse(status_code=500, content={"ok": False, "error": str(e)})

def get_setup_service() -> SetupService:
    from backend.services.auth_service import AuthService
    svc = get_project_service()
    auth = AuthService(svc.metadata_db)
    return SetupService(auth, svc)

@router.post("/sync")
def sync_to_server(setup_svc: SetupService = Depends(get_setup_service)):
    try:
        svc = get_project_service()
        all_projects = svc.get_projects()
        total_inverters = 0
        for project in all_projects:
            # Sử dụng các hàm tương thích mới thêm vào SetupService
            setup_svc.sync_project_to_server(project.id)
            total_inverters += setup_svc.sync_inverters_to_server(project.id)
        return {"ok": True, "synced_projects": len(all_projects), "synced_inverters": total_inverters}
    except Exception as e:
        logger.error(f"[Sync] Error: {e}", exc_info=True)
        return JSONResponse(status_code=500, content={"ok": False, "error": str(e)})

@router.get("/setup/status")
def get_setup_status():
    try:
        from dataclasses import asdict
        svc = get_project_service()
        all_projects = svc.get_projects()
        all_inverters = []
        for p in all_projects:
            invs = svc.metadata_db.get_inverters_by_project(p.id)
            for inv in invs:
                d = asdict(inv)
                d["project_id"] = p.id
                all_inverters.append(d)
        return {"projects": [asdict(p) for p in all_projects], "inverters": all_inverters}
    except Exception as e:
        return JSONResponse(status_code=500, content={"ok": False, "error": str(e)})
