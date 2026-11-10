import logging
import json
from datetime import datetime
from typing import Any, List, Optional, Dict
from backend.db_manager import CacheDB

logger = logging.getLogger(__name__)

class TelemetryService:
    """Xây dựng telemetry payload từ CacheDB (RAM) để gửi lên server."""
    def __init__(self, realtime_db):
        self.realtime_db = realtime_db

    def build_payload_from_cache(
        self,
        project_id: int,
        server_id: int,
        inverters_meta: list,
        cache_db: CacheDB,
        telemetry_version: str = "v1"
    ) -> list:
        now = datetime.now()
        payload_created_at = self._format_ts(now.isoformat())
        
        # Aggregate Project Data from Inverters in Cache
        total_p_ac = 0.0
        total_p_dc = 0.0
        total_e_daily = 0.0
        total_e_monthly = 0.0
        total_e_total = 0.0
        temp_list = []
        
        has_master = any(bool(getattr(inv, "is_master", False)) for inv in inverters_meta)
        master_e_daily = None
        master_e_monthly = None
        master_e_total = None
        
        inverters_json = []
        # Priority mapping for project severity
        severity_priority = {"DISCONNECT": 3, "ERROR": 4, "WARNING": 2, "STABLE": 1}
        project_severity = "STABLE"

        for inv in inverters_meta:
            inv_id = inv.id
            is_inv_master = bool(getattr(inv, "is_master", False))
            
            # AC Data (from Cache)
            ac = cache_db.get_ac_cache(inv_id)
            if not ac: continue
            
            # Totals
            total_p_ac += self._num(ac.get("P_ac"))
            
            if is_inv_master:
                master_e_daily = self._num(ac.get("E_daily"))
                master_e_monthly = self._num(ac.get("E_monthly"))
                master_e_total = self._num(ac.get("E_total"))
                
            total_e_daily += self._num(ac.get("E_daily"))
            total_e_monthly += self._num(ac.get("E_monthly"))
            total_e_total += self._num(ac.get("E_total"))
            if ac.get("Temp_C") is not None:
                temp_list.append(self._num(ac.get("Temp_C")))
            
            # MPPT & Strings (from Cache)
            mppts_cache = cache_db.get_mppt_cache_by_inverter(inv_id)
            strings_cache = cache_db.get_string_cache_by_inverter(inv_id)
            
            # Xác định số lượng chuỗi trên mỗi MPPT từ cấu hình thiết bị
            inv_mppt_count = getattr(inv, "mppt_count", 0) or len(mppts_cache) or 1
            inv_string_count = getattr(inv, "string_count", 0) or 0
            spm = getattr(inv, "strings_per_mppt", None)
            if spm is None or spm <= 0:
                if inv_mppt_count > 0 and inv_string_count > 0:
                    spm = max(1, inv_string_count // inv_mppt_count)
                else:
                    spm = 1

            inv_dc_sum = 0.0
            mppt_list = []
            for m in mppts_cache:
                m_idx = m["mppt_index"]
                inv_dc_sum += self._num(m.get("P_mppt"))
                
                # Lọc danh sách string thuộc MPPT m_idx
                raw_strings = [s for s in strings_cache if s.get("mppt_id") == m_idx]
                if spm == 1:
                    # Với hệ thống 1 string / 1 MPPT: Chỉ lấy đúng 1 chuỗi tương ứng MPPT m_idx
                    matched = next((s for s in raw_strings if s.get("string_id") == m_idx), None)
                    if not matched and raw_strings:
                        matched = raw_strings[0]
                    i_val = self._num(matched.get("I_string")) if matched else self._num(m.get("I_mppt"))
                    max_i_val = self._num(matched.get("max_I")) if matched else self._num(m.get("Max_I"))
                    m_strings = [{
                        "string_index": m_idx,
                        "I_mppt": i_val,
                        "Max_I": max_i_val,
                        "created_at": payload_created_at
                    }]
                else:
                    # Với hệ thống nhiều string / MPPT
                    m_strings = [
                        {
                            "string_index": s["string_id"],
                            "I_mppt": self._num(s.get("I_string")),
                            "Max_I": self._num(s.get("max_I")),
                            "created_at": payload_created_at
                        }
                        for s in raw_strings[:spm]
                    ]
                
                mppt_list.append({
                    "mppt_index": m_idx,
                    "string_on_mppt": spm,
                    "V_mppt": self._num(m.get("V_mppt")),
                    "I_mppt": self._num(m.get("I_mppt")),
                    "P_mppt": self._num(m.get("P_mppt")),
                    "Max_I": self._num(m.get("Max_I")),
                    "Max_V": self._num(m.get("Max_V")),
                    "Max_P": self._num(m.get("Max_P")),
                    "created_at": payload_created_at,
                    "strings": m_strings
                })
            
            p_dc_val = ac.get("p_dc_w")
            if p_dc_val is not None:
                inverter_dc_power = self._num(p_dc_val)
            else:
                inverter_dc_power = inv_dc_sum

            total_p_dc += inverter_dc_power

            # Error Payload
            err_row = cache_db.get_error_cache(inv_id)
            errors = []
            if err_row:
                if err_row.get("fault_json"):
                    try:
                        raw_errs = json.loads(err_row["fault_json"])
                        # Bỏ qua lỗi PV bất thường của Sungrow khi đẩy lên server
                        if (getattr(inv, "brand", "") or "").upper() == "SUNGROW":
                            from backend.services.fault_mappings import is_sungrow_pv_abnormal_fault
                            filtered = []
                            for item in raw_errs:
                                f_desc = (item.get("fault_description") or "").lower()
                                r_inst = item.get("repair_instruction") or ""
                                is_abnormal = False
                                if "pv" in f_desc and ("bất thường" in f_desc or "abnormal" in f_desc):
                                    is_abnormal = True
                                elif "mã lỗi sungrow:" in r_inst.lower():
                                    import re
                                    m = re.search(r"mã lỗi sungrow:\s*\+(\d+)\+", r_inst, re.IGNORECASE)
                                    if m and is_sungrow_pv_abnormal_fault(int(m.group(1))):
                                        is_abnormal = True
                                if not is_abnormal:
                                    filtered.append(item)
                            raw_errs = filtered
                        errors = self._normalize_error_items(raw_errs, payload_created_at)
                    except Exception:
                        logger.warning(f"Invalid fault_json in cache for inverter {inv_id}. Using fallback error payload.")
                        errors = []
                else:
                    errors = self._normalize_error_items([{
                        "fault_code": err_row.get("fault_code", 0),
                        "fault_description": err_row.get("status_text") or err_row.get("fault_text") or "UNKNOWN",
                        "repair_instruction": "",
                        "severity": "STABLE",
                        "created_at": payload_created_at
                    }], payload_created_at)
            if not errors:
                if (getattr(inv, "brand", "") or "").upper() == "SUNGROW":
                    errors = [{
                        "fault_code": 1,
                        "fault_description": "ĐANG VẬN HÀNH",
                        "repair_instruction": "Đang vận hành bình thường",
                        "severity": "STABLE",
                        "created_at": payload_created_at
                    }]
                else:
                    errors = [self._default_error_item(err_row, ac, payload_created_at)]
            
            # Track Project Severity (highest among inverters)
            inv_severity = errors[0].get("severity", "STABLE") if errors else "STABLE"
            if severity_priority.get(inv_severity, 0) > severity_priority.get(project_severity, 0):
                project_severity = inv_severity

            inv_data = {
                "serial_number": inv.serial_number,
                "ac": {
                    "IR": self._num(ac.get("IR")),
                    "Temp_C": self._num(ac.get("Temp_C")),
                    "P_ac": self._num(ac.get("P_ac")),
                    "Q_ac": self._num(ac.get("Q_ac")),
                    "V_a": self._num(ac.get("V_a")),
                    "V_b": self._num(ac.get("V_b")),
                    "V_c": self._num(ac.get("V_c")),
                    "I_a": self._num(ac.get("I_a")),
                    "I_b": self._num(ac.get("I_b")),
                    "I_c": self._num(ac.get("I_c")),
                    "PF": self._num(ac.get("PF")),
                    "H": self._num(ac.get("H")),
                    "E_daily": self._num(ac.get("E_daily")),
                    "E_monthly": self._num(ac.get("E_monthly")),
                    "E_total": self._num(ac.get("E_total")),
                    "created_at": payload_created_at
                },
                "mppts": mppt_list,
                "errors": errors
            }
            inverters_json.append(inv_data)
        
        if not inverters_json: return []

        # Final Project Summary
        avg_temp = round(sum(temp_list) / len(temp_list), 1) if temp_list else 0.0

        # Nếu dự án cấu hình Inverter Master (hệ song song Parallel Master / Slave),
        # sản lượng tích lũy của dự án lấy trực tiếp từ con Master, tránh cộng đúp
        if has_master and master_e_daily is not None:
            proj_e_daily = master_e_daily
            proj_e_monthly = master_e_monthly if master_e_monthly is not None else total_e_monthly
            proj_e_total = master_e_total if master_e_total is not None else total_e_total
        else:
            proj_e_daily = total_e_daily
            proj_e_monthly = total_e_monthly
            proj_e_total = total_e_total

        project_json = {
            "Temp_C": avg_temp,
            "P_ac": round(total_p_ac, 2),
            "P_dc": round(total_p_dc, 2),
            "E_daily": round(proj_e_daily, 2),
            "E_monthly": round(proj_e_monthly, 2),
            "E_total": round(proj_e_total, 2),
            "severity": project_severity,
            "created_at": payload_created_at
        }
            
        # Build payload according to telemetry_version
        if (telemetry_version or "v1").lower() == "v2":
            # 1. Grid Block
            grid_row = cache_db.get_grid_cache(project_id, max_age_seconds=None)
            grid_json = None
            if grid_row:
                grid_json = {
                    "e_import_daily": self._num_or_none(grid_row.get("e_import_daily")),
                    "e_export_daily": self._num_or_none(grid_row.get("e_export_daily")),
                    "e_import_total": self._num_or_none(grid_row.get("e_import_total")),
                    "e_export_total": self._num_or_none(grid_row.get("e_export_total")),
                    "u_a": self._num_or_none(grid_row.get("u_a")),
                    "u_b": self._num_or_none(grid_row.get("u_b")),
                    "u_c": self._num_or_none(grid_row.get("u_c")),
                    "i_a": self._num_or_none(grid_row.get("i_a")),
                    "i_b": self._num_or_none(grid_row.get("i_b")),
                    "i_c": self._num_or_none(grid_row.get("i_c")),
                    "p_a": self._num_or_none(grid_row.get("p_a")),
                    "p_b": self._num_or_none(grid_row.get("p_b")),
                    "p_c": self._num_or_none(grid_row.get("p_c")),
                    "p_grid_total": self._num_or_none(grid_row.get("p_grid_total")),
                    "p_ac_grid_total": self._num_or_none(grid_row.get("p_ac_grid_total", grid_row.get("p_grid_total"))),
                    "q_grid_total": self._num_or_none(grid_row.get("q_grid_total")),
                    "s_grid_total": self._num_or_none(grid_row.get("s_grid_total")),
                    "pf": self._num_or_none(grid_row.get("pf"), 3),
                    "f": self._num_or_none(grid_row.get("f")),
                    "created_at": payload_created_at
                }

            # 2. Load Block
            load_row = cache_db.get_load_cache(project_id, max_age_seconds=None)
            load_json = None
            if load_row:
                load_json = {
                    "e_daily": self._num_or_none(load_row.get("e_daily")),
                    "e_total": self._num_or_none(load_row.get("e_total")),
                    "p_load": self._num_or_none(load_row.get("p_load")),
                    "e_backup_daily": self._num_or_none(load_row.get("e_backup_daily")),
                    "e_backup_total": self._num_or_none(load_row.get("e_backup_total")),
                    "u_backup_a": self._num_or_none(load_row.get("u_backup_a")),
                    "u_backup_b": self._num_or_none(load_row.get("u_backup_b")),
                    "u_backup_c": self._num_or_none(load_row.get("u_backup_c")),
                    "i_backup_a": self._num_or_none(load_row.get("i_backup_a")),
                    "i_backup_b": self._num_or_none(load_row.get("i_backup_b")),
                    "i_backup_c": self._num_or_none(load_row.get("i_backup_c")),
                    "p_backup_a": self._num_or_none(load_row.get("p_backup_a")),
                    "p_backup_b": self._num_or_none(load_row.get("p_backup_b")),
                    "p_backup_c": self._num_or_none(load_row.get("p_backup_c")),
                    "s_backup_load": self._num_or_none(load_row.get("s_backup_load")),
                    "e_smart_daily": self._num_or_none(load_row.get("e_smart_daily")),
                    "e_smart_total": self._num_or_none(load_row.get("e_smart_total")),
                    "u_smart_a": self._num_or_none(load_row.get("u_smart_a")),
                    "u_smart_b": self._num_or_none(load_row.get("u_smart_b")),
                    "u_smart_c": self._num_or_none(load_row.get("u_smart_c")),
                    "i_smart_a": self._num_or_none(load_row.get("i_smart_a")),
                    "i_smart_b": self._num_or_none(load_row.get("i_smart_b")),
                    "i_smart_c": self._num_or_none(load_row.get("i_smart_c")),
                    "p_smart_a": self._num_or_none(load_row.get("p_smart_a")),
                    "p_smart_b": self._num_or_none(load_row.get("p_smart_b")),
                    "p_smart_c": self._num_or_none(load_row.get("p_smart_c")),
                    "s_smart_load": self._num_or_none(load_row.get("s_smart_load")),
                    "created_at": payload_created_at
                }

            # 3. Batteries Block
            battery_rows = cache_db.get_battery_cache_by_project(project_id, max_age_seconds=None)
            batteries_json = []
            for b in battery_rows:
                batteries_json.append({
                    "serial_number": str(b.get("serial_number") or ""),
                    "cycle_count": int(b["cycle_count"]) if b.get("cycle_count") is not None else None,
                    "e_charge_daily": self._num_or_none(b.get("e_charge_daily")),
                    "e_discharge_daily": self._num_or_none(b.get("e_discharge_daily")),
                    "e_charge_total": self._num_or_none(b.get("e_charge_total")),
                    "e_discharge_total": self._num_or_none(b.get("e_discharge_total")),
                    "inv_batt_u": self._num_or_none(b.get("inv_batt_u")),
                    "inv_batt_i": self._num_or_none(b.get("inv_batt_i")),
                    "inv_batt_p": self._num_or_none(b.get("inv_batt_p")),
                    "bms_batt_u": self._num_or_none(b.get("bms_batt_u")),
                    "bms_batt_i": self._num_or_none(b.get("bms_batt_i")),
                    "bms_batt_p": self._num_or_none(b.get("bms_batt_p")),
                    "bms_batt_soc": self._num_or_none(b.get("bms_batt_soc")),
                    "bms_batt_soh": self._num_or_none(b.get("bms_batt_soh")),
                    "bms_max_charge_i": self._num_or_none(b.get("bms_max_charge_i")),
                    "bms_max_discharge_i": self._num_or_none(b.get("bms_max_discharge_i")),
                    "bms_discharge_volt_limit": self._num_or_none(b.get("bms_discharge_volt_limit")),
                    "bms_state": b.get("bms_state"),
                    "bms_min_cell_volt": self._num_or_none(b.get("bms_min_cell_volt")),
                    "bms_max_cell_volt": self._num_or_none(b.get("bms_max_cell_volt")),
                    "bms_min_cell_temp": self._num_or_none(b.get("bms_min_cell_temp")),
                    "bms_max_cell_temp": self._num_or_none(b.get("bms_max_cell_temp")),
                    "created_at": payload_created_at
                })

            payload = {
                "project": project_json,
                "inverters": inverters_json,
                "grid": grid_json,
                "load": load_json,
                "batteries": batteries_json
            }
        else:
            # Telemetry V1
            payload = {
                "project": project_json,
                "inverters": inverters_json
            }

        return [self._normalize_payload(payload)]

    def is_all_inverters_sleep(self, inverter_ids: list[int], cache_db: CacheDB) -> bool:
        if not inverter_ids:
            return False

        for inv_id in inverter_ids:
            ac_row = cache_db.get_ac_cache(inv_id)
            err_row = cache_db.get_error_cache(inv_id)
            if ac_row is None or err_row is None:
                return False

            status_text = (err_row.get("status_text") or "").strip().upper()
            if status_text != "SLEEP":
                return False

        return True

    def is_all_inverters_disconnect(self, inverter_ids: list[int], cache_db: CacheDB) -> bool:
        if not inverter_ids:
            return False

        for inv_id in inverter_ids:
            ac_row = cache_db.get_ac_cache(inv_id)
            err_row = cache_db.get_error_cache(inv_id)
            if ac_row is None or err_row is None:
                return False

            if self._get_error_severity(err_row) != "DISCONNECT":
                return False

        return True

    def _normalize_payload(self, data: Any) -> Any:
        if isinstance(data, dict):
            for k, v in data.items():
                if isinstance(v, float): data[k] = round(v, 2)
                elif isinstance(v, (dict, list)): self._normalize_payload(v)
        elif isinstance(data, list):
            for item in data: self._normalize_payload(item)
        return data

    @staticmethod
    def _format_ts(ts: str) -> str:
        if not ts: return datetime.now().strftime("%Y-%m-%dT%H:%M:%S.%f") + "+07:00"
        if "T" not in ts: ts = ts.replace(" ", "T")
        if "+" not in ts and not ts.endswith("Z"): ts += "+07:00"
        return ts

    def _normalize_error_items(self, errors: list, payload_created_at: str | None = None) -> list:
        normalized = []
        for item in errors or []:
            if not isinstance(item, dict):
                continue
            normalized.append({
                "fault_code": item.get("fault_code", 0),
                "fault_description": item.get("fault_description", "UNKNOWN"),
                "repair_instruction": item.get("repair_instruction", ""),
                "severity": item.get("severity", "STABLE"),
                "created_at": payload_created_at or self._format_ts(item.get("created_at"))
            })
        return normalized

    def _default_error_item(self, err_row: dict | None, ac_row: dict | None, payload_created_at: str | None = None) -> dict:
        ts = None
        if err_row:
            ts = err_row.get("updated_at")
        if not ts and ac_row:
            ts = ac_row.get("updated_at")
        return {
            "fault_code": 0,
            "fault_description": (err_row or {}).get("status_text") or "UNKNOWN",
            "repair_instruction": "",
            "severity": "STABLE",
            "created_at": payload_created_at or self._format_ts(ts)
        }

    @staticmethod
    def _get_error_severity(err_row: dict | None) -> str:
        if not err_row:
            return ""

        fault_json = err_row.get("fault_json")
        if not fault_json:
            return ""

        try:
            items = json.loads(fault_json)
        except (TypeError, ValueError, json.JSONDecodeError):
            return ""

        if not isinstance(items, list):
            return ""

        for item in items:
            if not isinstance(item, dict):
                continue
            severity = str(item.get("severity", "")).strip().upper()
            if severity:
                return severity

        return ""

    @staticmethod
    def _num(value: Any, default: float = 0.0) -> float:
        if value is None:
            return default
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _num_or_none(value: Any, round_digits: Optional[int] = 2) -> Optional[float]:
        if value is None:
            return None
        try:
            f = float(value)
            return round(f, round_digits) if round_digits is not None else f
        except (TypeError, ValueError):
            return None
