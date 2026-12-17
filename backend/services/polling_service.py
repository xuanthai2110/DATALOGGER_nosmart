import time
import json
import logging
import threading
from datetime import datetime, timezone, date
from typing import Dict, Any, List, Optional

import importlib
from backend.db_manager import CacheDB
from backend.services.project_service import ProjectService
from backend.communication.modbus_tcp import ModbusTCP
from backend.communication.modbus_rtu import ModbusRTU
from backend.services.normalization_service import NormalizationService
from backend.services.fault_service import FaultService
from backend.services.grid_load_service import GridLoadService
from backend.services.string_monitoring_service import StringMonitoringService
from backend.models.polling import ProjectPollBatch
from backend.db_manager import CacheDB, RealtimeDB
from backend.core import settings

logger = logging.getLogger(__name__)

class PollingService:
    def __init__(self, project_svc: ProjectService, cache_db: CacheDB, realtime_db: RealtimeDB = None):
        self.project_svc = project_svc
        self.cache_db = cache_db
        self.realtime_db = realtime_db
        self.normalization = NormalizationService()
        self.fault_service = FaultService()
        self.string_monitor = StringMonitoringService(cache_db)
        self.grid_load_service = GridLoadService(
            cache_db,
            project_svc.metadata_db if hasattr(project_svc, 'metadata_db') else None,
            realtime_db=realtime_db,
        )
        self.transports = {}
        self._transport_lock = threading.Lock()
        
        # Bộ đếm lỗi kết nối cho từng Inverter (6 lần mới báo lỗi truyền thông)
        self._inv_fail_counts: Dict[int, int] = {}
        self._daily_total_bases: Dict[int, Dict[str, Any]] = {}
        
        # Caching logic
        self._config_cache = []
        self._last_refresh = 0

    def _get_transport(self, comm_id: Optional[Any]):
        with self._transport_lock:
            # 1. Thử chuyển comm_id về int nếu là chuỗi số (ví dụ "1" -> 1)
            target_id = None
            if isinstance(comm_id, int):
                target_id = comm_id
            elif isinstance(comm_id, str) and comm_id.isdigit():
                target_id = int(comm_id)

            # 2. Tra cứu duy nhất từ bảng comm_config trong metadata.db
            config = None
            if target_id is not None and self.project_svc and self.project_svc.metadata_db:
                config = self.project_svc.metadata_db.get_comm_id(target_id)

            # Nếu comm_id truyền vào không phải int hoặc không tồn tại trong comm_config DB,
            # lấy dòng comm_config đầu tiên từ metadata.db
            if not config:
                all_configs = self.project_svc.metadata_db.get_comm_config() if (self.project_svc and self.project_svc.metadata_db) else []
                if all_configs:
                    config = all_configs[0]
                    target_id = config.id
                    logger.warning(f"[PollingService] Invalid comm_id={comm_id}. Fallback to comm_config ID {target_id} from metadata.db")
                else:
                    logger.critical("[PollingService] Database comm_config table is completely empty!")
                    target_id = 1

            # 3. Kiểm tra cache transport theo target_id số nguyên từ DB
            if target_id in self.transports:
                if comm_id != target_id:
                    self.transports[comm_id] = self.transports[target_id]
                return self.transports[target_id]

            if not config:
                # Fallback khẩn cấp nếu DB rỗng
                t = ModbusRTU(
                    port=settings.MODBUS_PORT,
                    baudrate=settings.MODBUS_BAUDRATE,
                    retries=settings.RETRIES,
                    multi_master=settings.MODBUS_MULTI_MASTER
                )
                self.transports[target_id] = t
                if comm_id != target_id:
                    self.transports[comm_id] = t
                return t

            # 4. Kiểm tra xem com_port/host của config trong DB đã được mở transport nào chưa
            if config.comm_type == "HTTP":
                from backend.communication.http import HTTPTransport
                host = config.host or "192.168.1.3"
                port = config.port or 80
                for existing_t in self.transports.values():
                    if isinstance(existing_t, HTTPTransport) and existing_t.host == host and existing_t.port == port:
                        self.transports[target_id] = existing_t
                        self.transports[comm_id] = existing_t
                        return existing_t

                timeout = config.timeout or 3.0
                t = HTTPTransport(host=host, port=port, timeout=timeout)
                t.connect()
                self.transports[target_id] = t
                self.transports[comm_id] = t
                logger.info(f"[PollingService] Connected HTTPTransport for comm_config ID={target_id} ({host}:{port})")
                return t
            elif config.comm_type == "TCP":
                host = config.host or "127.0.0.1"
                port = config.port or 502
                for existing_t in self.transports.values():
                    if getattr(existing_t, "host", None) == host and getattr(existing_t, "port", None) == port:
                        self.transports[target_id] = existing_t
                        self.transports[comm_id] = existing_t
                        return existing_t

                timeout = config.timeout or 1.0
                t = ModbusTCP(host=host, port=port, timeout=timeout)
                t.connect()
                self.transports[target_id] = t
                self.transports[comm_id] = t
                logger.info(f"[PollingService] Connected ModbusTCP for comm_config ID={target_id} ({host}:{port})")
                return t
            else:
                com_port = (config.com_port or "/dev/ttyUSB0").strip()
                for existing_t in self.transports.values():
                    if getattr(existing_t, "port", None) == com_port:
                        logger.info(f"[PollingService] Reusing existing ModbusRTU transport on {com_port} for comm_config ID={target_id}")
                        self.transports[target_id] = existing_t
                        self.transports[comm_id] = existing_t
                        return existing_t

                baudrate = config.baudrate or 9600
                databits = config.databits or 8
                parity = config.parity or "N"
                stopbits = config.stopbits or 1
                is_multi_master = bool(getattr(config, 'multi_master', settings.MODBUS_MULTI_MASTER))
                # Khi chạy Multi-Master: timeout 500ms (0.5s), retry 3 lần, bus_wait_timeout 2.0s
                timeout = 0.5 if is_multi_master else (config.timeout or 1.0)
                t = ModbusRTU(
                    port=com_port,
                    baudrate=baudrate,
                    bytesize=databits,
                    parity=parity,
                    stopbits=stopbits,
                    timeout=timeout,
                    retries=3 if is_multi_master else settings.RETRIES,
                    multi_master=is_multi_master,
                    bus_wait_timeout=2.0
                )
                self.transports[target_id] = t
                self.transports[comm_id] = t
                logger.info(f"[PollingService] Connected ModbusRTU for comm_config ID={target_id} ({com_port} @ {baudrate})")
                return t

    def get_polling_config(self, force_refresh: bool = False) -> List[Dict[str, Any]]:
        """Lấy cấu hình polling (Projects & Inverters) từ RAM Cache hoặc Database"""
        now = time.time()
        try:
            if self.project_svc and self.project_svc.metadata_db:
                need_clear = self.project_svc.metadata_db.get_setting("clear_polling_cache", "false") == "true"
                if need_clear:
                    force_refresh = True
                    self.project_svc.metadata_db.set_setting("clear_polling_cache", "false")
        except Exception as e:
            logger.warning(f"[PollingService] Could not check clear_polling_cache setting: {e}")

        if force_refresh or not self._config_cache or (now - self._last_refresh > settings.CONFIG_REFRESH_INTERVAL):
            logger.info("Refreshing Polling Configuration Cache from DB through Service...")
            projects = self.project_svc.get_projects()
            new_cache = []
            
            for project in projects:
                inverters = self.project_svc.get_inverters_by_project(project.id)
                active_inverters = [inv for inv in inverters if inv.is_active]
                
                # EVN: Lấy danh sách meters của project
                meters = self.project_svc.get_meters_by_project(project.id)
                active_meters = [m for m in meters if m.is_active]

                # Lấy danh sách pin lưu trữ (Batteries) của project
                batteries = []
                if hasattr(self.project_svc, "get_batteries_by_project"):
                    try:
                        all_batt = self.project_svc.get_batteries_by_project(project.id)
                        batteries = [b for b in all_batt if getattr(b, "is_active", True)]
                    except Exception as e:
                        logger.debug(f"[PollingService] Could not fetch batteries for project {project.id}: {e}")

                new_cache.append({
                    "project": project,
                    "inverters": active_inverters,
                    "meters": active_meters,
                    "batteries": batteries
                })
            
            self._config_cache = new_cache
            self._last_refresh = now
        
        return self._config_cache

    def clear_config_cache(self):
        """Xóa RAM cache để làm mới danh sách thiết bị đọc Polling lập tức."""
        logger.info("[PollingService] Clearing Polling Configuration RAM Cache.")
        self._config_cache = []
        self._last_refresh = 0

    def _resolve_missing_e_daily(self, inverter_id: int, raw_data: Dict[str, Any]) -> None:
        """Fallback tính E_daily từ E_total trong ngày khi driver (như FoxESS HTTP) không có thanh ghi E_daily."""
        if raw_data.get("e_daily") is not None or raw_data.get("e_total") is None:
            return
        try:
            e_total = float(raw_data["e_total"])
        except (TypeError, ValueError):
            return

        today_str = datetime.now().strftime("%Y-%m-%d")
        meta_db = getattr(self.project_svc, "metadata_db", None)
        setting_key = f"inv_daily_base_{inverter_id}"

        base_info = self._daily_total_bases.get(inverter_id)
        if not base_info and meta_db is not None:
            try:
                raw_saved = meta_db.get_setting(setting_key)
                if raw_saved:
                    base_info = json.loads(raw_saved)
            except Exception:
                base_info = None

        if not base_info or base_info.get("date") != today_str:
            base_total = e_total
            # Nếu restart giữa ngày, khôi phục từ bản ghi sớm nhất trong ngày ở RealtimeDB nếu có
            if self.realtime_db is not None:
                try:
                    with self.realtime_db._connect() as conn:
                        row = conn.execute(
                            "SELECT E_total, E_daily FROM inverter_ac_realtime "
                            "WHERE inverter_id = ? AND created_at LIKE ? ORDER BY id ASC LIMIT 1",
                            (inverter_id, f"{today_str}%"),
                        ).fetchone()
                    if row and row[0] is not None:
                        base_total = max(0.0, float(row[0]) - float(row[1] or 0.0))
                except Exception:
                    pass
            base_info = {"date": today_str, "base_total": round(base_total, 2)}
            self._daily_total_bases[inverter_id] = base_info
            if meta_db is not None:
                try:
                    meta_db.set_setting(setting_key, json.dumps(base_info))
                except Exception:
                    pass
        else:
            self._daily_total_bases[inverter_id] = base_info

        raw_data["e_daily"] = max(0.0, round(e_total - float(base_info["base_total"]), 2))

    def _get_driver(self, brand: str, transport, slave_id: int, model: str = None):
        if not brand or not model:
            return None
        
        # Sanitize for filename: brand_model.py (Sungrow_SG110CX -> sungrow_sg110cx.py)
        clean_brand = brand.lower().replace(" ", "_").replace("-", "_").replace(".", "_")
        clean_model = model.lower().replace(" ", "_").replace("-", "_").replace(".", "_")
        module_name = f"backend.drivers.inverters.{clean_brand}_{clean_model}"
        
        # Sanitize for classname: Brandmodel (Sungrow_SG110CX -> Sungrowsg110cx)
        clean_model_class = model.lower().replace(" ", "").replace("-", "").replace("_", "").replace(".", "")
        class_name = f"{brand.capitalize()}{clean_model_class}"
        
        try:
            module = importlib.import_module(module_name)
            driver_class = getattr(module, class_name)
            return driver_class(transport, slave_id=slave_id)
        except (ImportError, AttributeError) as e:
            if brand.lower() == "sungrow":
                from backend.drivers.inverters.sungrow_sg110cx import Sungrowsg110cx
                logger.warning(
                    f"[PollingService] Chưa có driver riêng cho Sungrow '{model}', dùng fallback Sungrowsg110cx."
                )
                return Sungrowsg110cx(transport, slave_id=slave_id)
            if brand.lower() == "foxess":
                from backend.drivers.inverters.foxess_r110_g2 import Foxessr110g2
                logger.warning(
                    f"[PollingService] Chưa có driver riêng cho FoxESS '{model}', dùng fallback Foxessr110g2."
                )
                return Foxessr110g2(transport, slave_id=slave_id)
            logger.error(
                f"[PollingService] Thiếu driver cho {brand} model '{model}' "
                f"(không tìm thấy {class_name} trong {module_name}): {e}"
            )
            return None

    def poll_project_batch(self, project_id: int, inverters: List[Any] = None) -> ProjectPollBatch:
        """Đọc dữ liệu từ tất cả Inverter của Project, gom vào một Batch object."""
        if inverters is None:
            all_invs = self.project_svc.get_inverters_by_project(project_id)
            active_inverters = [inv for inv in all_invs if inv.is_active]
        else:
            active_inverters = inverters
        
        batch = ProjectPollBatch(project_id=project_id, timestamp=datetime.now().astimezone().isoformat())
        
        for inv in active_inverters:
            # Kiểm tra xem cổng truyền thông của inverter có đang bị quét tự động không
            is_scanning = self.project_svc.metadata_db.get_setting(f"scanning_comm_{inv.comm_id}", "false") == "true"
            if is_scanning:
                logger.info(f"[PollingService] Inverter {inv.id} (comm_id={inv.comm_id}) is busy due to scanning. Skipping polling for this device.")
                continue

            # Kiểm tra xem cổng truyền thông có được cấu hình là Master hay không
            comm_config = self.project_svc.metadata_db.get_comm_id(inv.comm_id)
            if comm_config and not getattr(comm_config, 'is_master', True):
                logger.info(f"[PollingService] Inverter {inv.id} is on a Slave comm port (comm_id={inv.comm_id}). Skipping polling.")
                continue

            try:
                transport = self._get_transport(inv.comm_id)
                driver = self._get_driver(inv.brand, transport, inv.slave_id, inv.model)
                
                raw_data = None
                if driver:
                    try:
                        with transport.arbiter.operation("polling"):
                            raw_data = driver.read_all()
                    except Exception as e:
                        logger.warning(f"Driver read error for Inverter {inv.id}: {e}")

                if not raw_data:
                    # --- LOGIC XỬ LÝ KHI KHÔNG NHẬN ĐƯỢC PHẢN HỒI (TIMEOUT / MULTI-MASTER COLLISION) ---
                    self._inv_fail_counts[inv.id] = self._inv_fail_counts.get(inv.id, 0) + 1
                    fail_cnt = self._inv_fail_counts[inv.id]
                    logger.warning(f"Inverter {inv.id} (Slave {inv.slave_id}) failed to respond (fail count: {fail_cnt}).")

                    # Nếu thất bại liên tục >= 30 lần (tương đương 5 phút không có tín hiệu):
                    # Lúc này chính thức coi là MẤT KẾT NỐI (DISCONNECT)
                    if fail_cnt >= 30:
                        logger.error(f"Inverter {inv.id} failed {fail_cnt} times (>= 5 mins). Reporting COMMUNICATION_FAULT.")
                        status_code = 9
                        fault_code = 1501
                        errors_payload = [{
                            "fault_code": 1501,
                            "fault_description": "LỖI TRUYỀN THÔNG",
                            "repair_instruction": "Kiểm tra cáp RS485/Ethernet và địa chỉ Slave ID",
                            "severity": "DISCONNECT",
                            "created_at": batch.timestamp
                        }]
                        batch.error_data.append({
                            "inverter_id": inv.id, "status_code": status_code, "fault_code": fault_code,
                            "status_text": "LỖI TRUYỀN THÔNG", "fault_json": json.dumps(errors_payload, ensure_ascii=False)
                        })
                    else:
                        # Dưới 5 phút (tránh chập chờn khi có nhiều Master cùng quét bus):
                        # KHÔNG ghi đè bản ghi zero vào cache để bảo toàn bản ghi đọc thành công gần nhất
                        logger.info(f"Inverter {inv.id} temporary miss ({fail_cnt}/30). Preserving previous valid cache record.")
                    continue

                # --- LOGIC XỬ LÝ KHI CÓ DỮ LIỆU THÀNH CÔNG ---
                # Reset bộ đếm lỗi khi có dữ liệu thành công
                self._inv_fail_counts[inv.id] = 0
                
                last_ac = self.cache_db.get_ac_cache(inv.id)
                
                # Kiểm tra lệch múi giờ (Time Drift)
                if last_ac and last_ac.get("updated_at"):
                    try:
                        last_ts = datetime.fromisoformat(last_ac["updated_at"].replace(" ", "T"))
                        new_ts = datetime.fromisoformat(batch.timestamp.replace(" ", "T"))
                        if last_ts.tzinfo is not None:
                            last_ts = last_ts.astimezone().replace(tzinfo=None)
                        if new_ts.tzinfo is not None:
                            new_ts = new_ts.astimezone().replace(tzinfo=None)
                        if new_ts <= last_ts:
                            logger.warning(f"[PollingService] Time drift detected for inverter {inv.id}: new timestamp {batch.timestamp} <= last timestamp {last_ac['updated_at']}. Skipping this sample.")
                            continue
                    except Exception as e:
                        logger.warning(f"[PollingService] Error checking time drift for inverter {inv.id}: {e}")

                self._resolve_missing_e_daily(inv.id, raw_data)
                clean = self.normalization.normalize(raw_data, last_data=last_ac, device_id=inv.id)
                batch.ac_data.append({"inverter_id": inv.id, "data": clean})

                # MPPT & String linh hoạt theo cấu hình inverter
                mppt_count = getattr(inv, "mppt_count", 0) or 0
                string_count = getattr(inv, "string_count", 0) or 0
                spm = getattr(inv, "strings_per_mppt", None)
                if spm is None or spm <= 0:
                    if mppt_count > 0 and string_count > 0:
                        spm = max(1, string_count // mppt_count)
                    else:
                        spm = 1

                str_global_idx = 1
                for i in range(1, mppt_count + 1):
                    v_mppt = clean.get(f"mppt_{i}_voltage", 0.0)
                    i_mppt = clean.get(f"mppt_{i}_current", 0.0)
                    batch.mppt_data.append({
                        "inverter_id": inv.id, "mppt_index": i, 
                        "data": {"v_mppt": v_mppt, "i_mppt": i_mppt, "p_mppt": round(v_mppt * i_mppt, 2)}
                    })
                    if spm == 1:
                        # Trường hợp 1 string / 1 MPPT (như Solis 99.9K 10 MPPT / 10 Strings)
                        i_str = clean.get(f"string_{i}_current")
                        if i_str is None or (i_str == 0.0 and i_mppt > 0):
                            i_str = i_mppt
                        batch.string_data.append({"inverter_id": inv.id, "string_id": i, "mppt_id": i, "i_string": i_str})
                    else:
                        # Trường hợp nhiều string / 1 MPPT (VD: 2 strings / MPPT)
                        for _ in range(spm):
                            if string_count <= 0 or str_global_idx <= string_count:
                                i_str = clean.get(f"string_{str_global_idx}_current", 0.0)
                                batch.string_data.append({"inverter_id": inv.id, "string_id": str_global_idx, "mppt_id": i, "i_string": i_str})
                                str_global_idx += 1

                # Error Logic
                status_code = raw_data.get("state_id", 0)
                fault_code = raw_data.get("fault_code", 0)

                # Bỏ qua lỗi PV bất thường của Sungrow, báo là bình thường
                if inv.brand.upper() == "SUNGROW":
                    from backend.services.fault_mappings import is_sungrow_pv_abnormal_fault
                    if is_sungrow_pv_abnormal_fault(fault_code):
                        fault_code = 0
                        if status_code in (0x9100, 0x5500):
                            status_code = 0
                
                if inv.brand.upper() == "SOLIS":
                    # Fallback bảo vệ nếu state_id vô tình nhận bitmask 33121 mà fault_code lại chứa giá trị thanh ghi 33095
                    if status_code not in (0, 1, 2, 3, 4) and status_code < 0x1000:
                        raw_fc = raw_data.get("fault_code", 0)
                        if raw_fc in (0, 1, 2, 3, 4) or raw_fc >= 0x1000:
                            status_code = raw_fc

                    errors_payload = []
                    state_snapshot = self.fault_service.get_state_snapshot(inv.brand, status_code)
                    errors_payload.append({
                        "fault_code": state_snapshot["code"],
                        "fault_description": state_snapshot["name"],
                        "repair_instruction": state_snapshot.get("description", ""),
                        "severity": state_snapshot["severity"],
                        "created_at": batch.timestamp
                    })
                    
                    # 1. Quét các thanh ghi lỗi cổ điển (3067-3071) nếu có
                    from backend.services.fault_mappings import FAULT_MAPS, UNIFIED_FAULTS
                    fault_regs = ["fault_code_1", "fault_code_2", "fault_code_3", "fault_code_4", "fault_code_5"]
                    solis_map = FAULT_MAPS.get("SOLIS", {})
                    
                    for idx, reg_key in enumerate(fault_regs):
                        reg_val = raw_data.get(reg_key, 0)
                        if reg_val > 0:
                            for bit in range(16):
                                if (reg_val & (1 << bit)) > 0:
                                    fault_id = (3067 + idx) * 100 + bit
                                    fault_info = solis_map.get(fault_id)
                                    if fault_info:
                                        unified_code = fault_info["id_unified"]
                                        raw_inst = fault_info.get("repair_instruction", "")
                                        errors_payload.append({
                                            "fault_code": unified_code,
                                            "fault_description": fault_info.get("name") or UNIFIED_FAULTS.get(unified_code, "UNKNOWN"),
                                            "repair_instruction": self.fault_service.format_repair_instruction(inv.brand, fault_id, raw_inst),
                                            "severity": fault_info["severity"],
                                            "created_at": batch.timestamp
                                        })

                    # 2. Quét cảnh báo từ thanh ghi 33339 (Inverter Warning) và 33121 (Operating Status) của Solis Hybrid
                    warn_val = raw_data.get("inverter_warning", 0)
                    if warn_val:
                        warn_bits = {
                            0: (6, "Dao động lưới (Grid surge)", "Theo dõi chất lượng lưới điện"),
                            1: (6, "Cảnh báo quạt trong (Internal Fan)", "Kiểm tra quạt làm mát bên trong"),
                            3: (6, "Lỗi chống sét AC (AC SPD)", "Kiểm tra module chống sét AC"),
                            4: (6, "Lỗi chống sét DC (DC SPD)", "Kiểm tra module chống sét DC"),
                            5: (6, "Cảnh báo quạt ngoài (External Fan)", "Kiểm tra quạt làm mát bên ngoài"),
                        }
                        for b_idx, (u_code, w_name, w_inst) in warn_bits.items():
                            if warn_val & (1 << b_idx):
                                errors_payload.append({
                                    "fault_code": u_code,
                                    "fault_description": w_name,
                                    "repair_instruction": self.fault_service.format_repair_instruction(inv.brand, 0xF010 + b_idx, w_inst),
                                    "severity": "WARNING",
                                    "created_at": batch.timestamp
                                })

                    op_val = raw_data.get("operating_status", 0)
                    if op_val:
                        if (op_val & (1 << 13)) and not (warn_val & (1 << 1)):
                            errors_payload.append({
                                "fault_code": 6,
                                "fault_description": "Cảnh báo quạt trong (Internal Fan)",
                                "repair_instruction": self.fault_service.format_repair_instruction(inv.brand, 61457, "Kiểm tra quạt làm mát bên trong"),
                                "severity": "WARNING",
                                "created_at": batch.timestamp
                            })
                        if (op_val & (1 << 14)) and not (warn_val & (1 << 5)):
                            errors_payload.append({
                                "fault_code": 6,
                                "fault_description": "Cảnh báo quạt ngoài (External Fan)",
                                "repair_instruction": self.fault_service.format_repair_instruction(inv.brand, 61461, "Kiểm tra quạt làm mát bên ngoài"),
                                "severity": "WARNING",
                                "created_at": batch.timestamp
                            })
                elif inv.brand.upper() == "GOODWE":
                    errors_payload = []
                    state_snapshot = self.fault_service.get_state_snapshot(inv.brand, status_code)
                    errors_payload.append({
                        "fault_code": state_snapshot["code"],
                        "fault_description": state_snapshot["name"],
                        "repair_instruction": state_snapshot["description"],
                        "severity": state_snapshot["severity"],
                        "created_at": batch.timestamp
                    })
                    
                    from backend.services.fault_mappings import FAULT_MAPS, UNIFIED_FAULTS
                    goodwe_map = FAULT_MAPS.get("GOODWE", {})
                    if fault_code > 0:
                        for bit in range(32):
                            if (fault_code & (1 << bit)) > 0:
                                fault_id = 1 << bit
                                fault_info = goodwe_map.get(fault_id)
                                if fault_info:
                                    unified_code = fault_info["id_unified"]
                                    raw_inst = fault_info.get("repair_instruction", "")
                                    errors_payload.append({
                                        "fault_code": unified_code,
                                        "fault_description": fault_info.get("name") or UNIFIED_FAULTS.get(unified_code, "UNKNOWN"),
                                        "repair_instruction": self.fault_service.format_repair_instruction(inv.brand, fault_id, raw_inst),
                                        "severity": fault_info["severity"],
                                        "created_at": batch.timestamp
                                    })
                elif inv.brand.upper() == "HUAWEI":
                    errors_payload = []
                    state_snapshot = self.fault_service.get_state_snapshot(inv.brand, status_code)
                    errors_payload.append({
                        "fault_code": state_snapshot["code"],
                        "fault_description": state_snapshot["name"],
                        "repair_instruction": state_snapshot["description"],
                        "severity": state_snapshot["severity"],
                        "created_at": batch.timestamp
                    })
                    
                    from backend.services.fault_mappings import FAULT_MAPS, UNIFIED_FAULTS
                    huawei_map = FAULT_MAPS.get("HUAWEI", {})
                    active_faults = raw_data.get("active_faults", [])
                    
                    for raw_fault in active_faults:
                        fault_info = huawei_map.get(raw_fault)
                        if fault_info:
                            unified_code = fault_info["id_unified"]
                            raw_inst = fault_info.get("repair_instruction", "")
                            errors_payload.append({
                                "fault_code": unified_code,
                                "fault_description": fault_info.get("name") or UNIFIED_FAULTS.get(unified_code, "UNKNOWN"),
                                "repair_instruction": self.fault_service.format_repair_instruction(inv.brand, raw_fault, raw_inst),
                                "severity": fault_info["severity"],
                                "created_at": batch.timestamp
                            })
                elif inv.brand.upper() == "RENAC":
                    errors_payload = []
                    state_snapshot = self.fault_service.get_state_snapshot(inv.brand, status_code)
                    errors_payload.append({
                        "fault_code": state_snapshot["code"],
                        "fault_description": state_snapshot["name"],
                        "repair_instruction": state_snapshot["description"],
                        "severity": state_snapshot["severity"],
                        "created_at": batch.timestamp
                    })

                    from backend.services.fault_mappings import FAULT_MAPS, UNIFIED_FAULTS
                    renac_map = FAULT_MAPS.get("RENAC", {})
                    for table_idx in range(1, 9):
                        table_val = raw_data.get(f"fault_table_{table_idx}", 0) or 0
                        if table_val > 0:
                            for bit in range(32):
                                if table_val & (1 << bit):
                                    fault_id = table_idx * 100 + bit
                                    fault_info = renac_map.get(fault_id)
                                    if fault_info:
                                        unified_code = fault_info["id_unified"]
                                        raw_inst = fault_info.get("repair_instruction", "")
                                        errors_payload.append({
                                            "fault_code": unified_code,
                                            "fault_description": fault_info.get("name") or UNIFIED_FAULTS.get(unified_code, "UNKNOWN"),
                                            "repair_instruction": self.fault_service.format_repair_instruction(inv.brand, fault_id, raw_inst),
                                            "severity": fault_info["severity"],
                                            "created_at": batch.timestamp
                                        })
                else:
                    errors_payload = self.fault_service.get_inverter_status_payload(inv.brand, status_code, fault_code, batch.timestamp)
                # Check String Open Circuit
                current_strings_data = [{"string_index": s["string_id"], "I_string": s["i_string"]} for s in batch.string_data if s["inverter_id"] == inv.id]
                string_faults = self.string_monitor.process_strings(inv.id, current_strings_data, batch.timestamp)
                if string_faults:
                    errors_payload.extend(string_faults)

                # Lọc lỗi theo yêu cầu:
                # 1. Nếu có lỗi 23 (String mất dòng đột ngột), loại bỏ mã lỗi 1 ("ĐANG VẬN HÀNH") ra khỏi payload
                has_fault_23 = any(item.get("fault_code") == 23 for item in errors_payload)
                if has_fault_23:
                    errors_payload = [item for item in errors_payload if item.get("fault_code") != 1]
                else:
                    # 2. Nếu không có lỗi 23 nhưng có lỗi thực sự khác, lọc bỏ trạng thái STABLE (ví dụ: ĐANG VẬN HÀNH)
                    has_real_fault = any(item.get("severity") in ("WARNING", "ERROR", "DISCONNECT") for item in errors_payload)
                    if has_real_fault:
                        errors_payload = [item for item in errors_payload if item.get("severity") != "STABLE"]

                state_snapshot = self.fault_service.get_state_snapshot(inv.brand, status_code)
                batch.error_data.append({
                    "inverter_id": inv.id, "status_code": status_code, "fault_code": fault_code,
                    "status_text": state_snapshot["name"], "fault_json": json.dumps(errors_payload, ensure_ascii=False)
                })
                
            except Exception as e:
                logger.error(f"Critical error polling inverter {inv.id}: {e}", exc_info=True)

            # --- Kiểm tra interrupt: Control đang chờ bus → nhường ngay ---
            try:
                transport = self._get_transport(inv.comm_id)
                if transport and hasattr(transport, 'arbiter') and transport.arbiter.is_interrupted():
                    logger.info(
                        "[PollingService] Control interrupt detected after inverter %s. "
                        "Aborting remaining %d inverters in this cycle to yield bus.",
                        inv.id,
                        len(active_inverters) - active_inverters.index(inv) - 1,
                    )
                    break
            except Exception:
                pass
        
        self._adjust_master_inverter_energy(project_id, active_inverters, batch)

        inv_map = {inv.id: (inv.serial_number or str(inv.id)) for inv in active_inverters}
        polled_sns = [inv_map[ac["inverter_id"]] for ac in batch.ac_data if ac["inverter_id"] in inv_map]
        sns_str = "{" + ", ".join(polled_sns) + "}"
        logger.info(f"Project {project_id}: Polled {len(batch.ac_data)} inverters in this batch.{sns_str}")
        return batch

    @staticmethod
    def _is_same_day(ts_str: Optional[str], target_date: date) -> bool:
        """Kiểm tra timestamp ISO có thuộc ngày target_date hay không."""
        if not ts_str:
            return False
        try:
            dt = datetime.fromisoformat(str(ts_str).replace(" ", "T"))
            return dt.date() == target_date
        except Exception:
            return False

    def _adjust_master_inverter_energy(self, project_id: int, active_inverters: List[Any], batch: ProjectPollBatch):
        """
        Tách riêng sản lượng của Inverter Master (hệ song song Parallel Master/Slave):
        Master_E = Master_raw_E - sum(Slaves_E)
        """
        master_invs = [inv for inv in active_inverters if getattr(inv, "is_master", False)]
        slave_invs = [inv for inv in active_inverters if not getattr(inv, "is_master", False)]

        if not master_invs or not slave_invs:
            return

        master_inv = master_invs[0]
        master_ac_item = next((ac for ac in batch.ac_data if ac["inverter_id"] == master_inv.id), None)
        if not master_ac_item:
            return

        batch_ac_map = {ac["inverter_id"]: ac["data"] for ac in batch.ac_data}
        today = date.today()

        slaves_e_daily = 0.0
        slaves_e_total = 0.0

        for s_inv in slave_invs:
            if s_inv.id in batch_ac_map:
                s_data = batch_ac_map[s_inv.id]
                slaves_e_daily += float(s_data.get("e_daily") or 0.0)
                slaves_e_total += float(s_data.get("e_total") or 0.0)
            else:
                # Fallback nếu Slave mất kết nối tạm thời trong chu kỳ hiện tại
                c_ac = self.cache_db.get_ac_cache(s_inv.id, max_age_seconds=None) if self.cache_db else None
                if c_ac:
                    slaves_e_total += float(c_ac.get("E_total") or 0.0)
                    if self._is_same_day(c_ac.get("updated_at"), today):
                        slaves_e_daily += float(c_ac.get("E_daily") or 0.0)
                elif self.realtime_db:
                    try:
                        r_ac = self.realtime_db.get_latest_inverter_ac_realtime(s_inv.id)
                        if r_ac:
                            slaves_e_total += float(r_ac.E_total or 0.0)
                            if self._is_same_day(r_ac.created_at, today):
                                slaves_e_daily += float(r_ac.E_daily or 0.0)
                    except Exception as e:
                        logger.debug(f"[PollingService] Fallback realtime error for slave {s_inv.id}: {e}")

        m_data = master_ac_item["data"]
        raw_m_daily = m_data.get("e_daily")
        raw_m_total = m_data.get("e_total")

        prev_m_ac = self.cache_db.get_ac_cache(master_inv.id, max_age_seconds=None) if self.cache_db else None

        if raw_m_total is not None:
            calc_m_total = max(0.0, round(float(raw_m_total) - slaves_e_total, 2))
            if prev_m_ac and prev_m_ac.get("E_total") is not None:
                prev_total = float(prev_m_ac["E_total"])
                # Tránh dao động nhỏ <= 5 kWh do lệch nhịp thanh ghi 1kWh giữa Master và Slave
                if 0.0 < (prev_total - calc_m_total) <= 5.0:
                    calc_m_total = prev_total
            m_data["e_total"] = calc_m_total

        if raw_m_daily is not None:
            calc_m_daily = max(0.0, round(float(raw_m_daily) - slaves_e_daily, 2))
            if prev_m_ac and prev_m_ac.get("E_daily") is not None and self._is_same_day(prev_m_ac.get("updated_at"), today):
                prev_daily = float(prev_m_ac["E_daily"])
                # Tránh dao động nhỏ <= 2 kWh trong ngày do lệch nhịp cập nhật 0.1kWh giữa Master và Slave
                if 0.0 < (prev_daily - calc_m_daily) <= 2.0:
                    calc_m_daily = prev_daily
            m_data["e_daily"] = calc_m_daily

        logger.debug(
            f"[PollingService] Adjusted Master inv {master_inv.id} energy (Project {project_id}): "
            f"raw_daily={raw_m_daily} - slaves={slaves_e_daily} => e_daily={m_data.get('e_daily')}; "
            f"raw_total={raw_m_total} - slaves={slaves_e_total} => e_total={m_data.get('e_total')}"
        )

    def poll_meters(self, project_id: int, meters: List[Any]):
        """Đọc dữ liệu từ Meter (điểm đấu nối lưới) và lưu vào CacheDB."""
        for m in meters:
            # Kiểm tra xem cổng truyền thông của meter có đang bị quét tự động không
            is_scanning = self.project_svc.metadata_db.get_setting(f"scanning_comm_{m.comm_id}", "false") == "true"
            if is_scanning:
                logger.info(f"[PollingService] Meter {m.id} (comm_id={m.comm_id}) is busy due to scanning. Skipping polling for this device.")
                continue

            # Kiểm tra xem cổng truyền thông có được cấu hình là Master hay không
            comm_config = self.project_svc.metadata_db.get_comm_id(m.comm_id)
            if comm_config and not getattr(comm_config, 'is_master', True):
                logger.info(f"[PollingService] Meter {m.id} is on a Slave comm port (comm_id={m.comm_id}). Skipping polling.")
                continue

            try:
                # Meter thường dùng RTU
                transport = self._get_transport(m.comm_id)
                driver = self._get_meter_driver(m.brand, transport, m.slave_id, m.model)
                if not driver:
                    continue

                with transport.arbiter.operation("polling_meter"):
                    raw_data = driver.read_all()
                
                if not raw_data:
                    logger.warning(f"Meter {m.id} (Slave {m.slave_id}) failed to respond.")
                    continue

                # Lưu vào CacheDB
                self.cache_db.upsert_meter_cache(m.id, project_id, raw_data)
                logger.info(f"Poll & Cache Success - Meter {m.id}")

            except Exception as e:
                logger.error(f"Error polling meter {m.id}: {e}")

        # Sau khi đọc meter xong, tính toán chuẩn hóa Grid & Load cập nhật Cache
        if meters and hasattr(self, 'grid_load_service') and self.grid_load_service:
            try:
                self.grid_load_service.process_project(project_id)
            except Exception as e:
                logger.error(f"[PollingService] Error calculating grid/load for project {project_id}: {e}")

    def poll_batteries(self, project_id: int, batteries: List[Any]):
        """Đọc dữ liệu từ Pin lưu trữ (Battery / BMS) và lưu vào CacheDB."""
        if not batteries:
            return

        for b in batteries:
            # Xác định cổng truyền thông và slave_id từ Inverter liên kết
            comm_id = None
            slave_id = 1
            if getattr(b, "inverter_id", None):
                inv = self.project_svc.metadata_db.get_inverter_by_id(b.inverter_id)
                if inv:
                    comm_id = inv.comm_id
                    slave_id = inv.slave_id

            # Fallback nếu không gắn inverter_id: tìm inverter active đầu tiên trong project
            if not comm_id:
                all_invs = self.project_svc.get_inverters_by_project(project_id)
                if all_invs:
                    comm_id = all_invs[0].comm_id
                    slave_id = all_invs[0].slave_id

            if not comm_id:
                continue

            # Kiểm tra xem cổng truyền thông có đang bị quét tự động không
            is_scanning = self.project_svc.metadata_db.get_setting(f"scanning_comm_{comm_id}", "false") == "true"
            if is_scanning:
                logger.info(f"[PollingService] Battery {b.id} (comm_id={comm_id}) is busy due to scanning. Skipping.")
                continue

            comm_config = self.project_svc.metadata_db.get_comm_id(comm_id)
            if comm_config and not getattr(comm_config, "is_master", True):
                continue

            try:
                transport = self._get_transport(comm_id)
                driver = self._get_battery_driver(b.brand, transport, slave_id, b.model)
                if not driver:
                    continue

                with transport.arbiter.operation("polling_battery"):
                    raw_data = driver.read_all()

                if not raw_data:
                    logger.warning(f"Battery {b.id} (SN: {b.serial_number}) failed to respond.")
                    continue

                # Lưu vào CacheDB
                self.cache_db.upsert_battery_cache(b.serial_number, project_id, raw_data)
                logger.info(f"Poll & Cache Success - Battery {b.id} ({b.serial_number})")

            except Exception as e:
                logger.error(f"Error polling battery {b.id}: {e}")

    def scan_meters(
        self, 
        brand: str, 
        model: str, 
        comm_type: str, 
        host: Optional[str] = None, 
        port: Optional[int] = None,
        com_port: Optional[str] = None,
        baudrate: int = 9600,
        slave_start: int = 1,
        slave_end: int = 247
    ) -> List[Dict]:
        """
        Quét các thiết bị Meter trong một dải Slave ID.
        Trả về danh sách các meter tìm thấy.
        """
        from backend.communication.modbus_tcp import ModbusTCP
        from backend.communication.modbus_rtu import ModbusRTU
        
        transport = None
        if comm_type.upper() == "TCP":
            transport = ModbusTCP(host, port)
        else:
            transport = ModbusRTU(com_port, baudrate)
            
        if isinstance(transport, ModbusTCP) and not transport.connect():
            logger.error("[Polling] Scan meters: Failed to connect to %s:%s", host or com_port, port or baudrate)
            return []
            
        found_meters = []
        try:
            for sid in range(slave_start, slave_end + 1):
                logger.info("[Polling] Scanning meter brand=%s model=%s sid=%s", brand, model, sid)
                driver = self._get_meter_driver(brand, transport, sid, model)
                if not driver:
                    continue
                    
                # Thử đọc một tập dữ liệu cơ bản
                data = driver.read_all()
                if data:
                    # Đọc Serial Number (nếu driver hỗ trợ)
                    sn = driver.read_serial_number()
                    found_meters.append({
                        "brand": brand,
                        "model": model,
                        "slave_id": sid,
                        "serial_number": sn, # Có thể là None
                        "data_preview": {
                            "V_a": data.get("v_a"),
                            "P_total": data.get("p_total")
                        }
                    })
        finally:
            transport.close()
            
        return found_meters

    def _get_meter_driver(self, brand: str, transport, slave_id: int, model: str):
        """Tải driver cho Meter."""
        if not brand or not model:
            return None
        
        # Mapping: brand_model.py (Acrel_DTSD1352 -> acrel_dtsd1352.py)
        clean_brand = brand.lower().replace(" ", "_").replace("-", "_").replace(".", "_")
        clean_model = model.lower().replace(" ", "_").replace("-", "_").replace(".", "_")
        module_name = f"backend.drivers.meters.{clean_brand}_{clean_model}"
        
        clean_model_class = model.lower().replace(" ", "").replace("-", "").replace("_", "").replace(".", "")
        class_name = f"Meter{brand.capitalize()}{clean_model_class}"
        
        try:
            module = importlib.import_module(module_name)
            driver_class = getattr(module, class_name)
            return driver_class(transport, slave_id=slave_id)
        except (ImportError, AttributeError):
            # Fallback về Base class nếu chưa có driver cụ thể (dùng cho testing)
            logger.warning(f"Meter driver {class_name} not found, using MeterDriverBase")
            from backend.drivers.meters.base import MeterDriverBase
            return MeterDriverBase(transport, slave_id=slave_id)

    def _get_battery_driver(self, brand: str, transport, slave_id: int, model: str):
        """Tải driver cho Pin lưu trữ (Battery / BMS)."""
        if not brand or not model:
            return None
        
        clean_brand = brand.lower().replace(" ", "_").replace("-", "_").replace(".", "_")
        clean_model = model.lower().replace(" ", "_").replace("-", "_").replace(".", "_")
        module_name = f"backend.drivers.batteries.{clean_brand}_{clean_model}"
        
        clean_model_class = model.lower().replace(" ", "").replace("-", "").replace("_", "").replace(".", "")
        class_name = f"Battery{brand.capitalize()}{clean_model_class}"
        
        try:
            module = importlib.import_module(module_name)
            driver_class = getattr(module, class_name)
            return driver_class(transport, slave_id=slave_id)
        except (ImportError, AttributeError):
            logger.debug(f"Battery driver {class_name} not found in {module_name}")
            return None
