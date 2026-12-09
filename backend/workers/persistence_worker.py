import logging
import threading
import time
from datetime import datetime, timedelta
from typing import Optional, Any

from backend.db_manager import CacheDB, RealtimeDB
from backend.services.energy_service import EnergyService, get_inverter_fallback_energy, _parse_local_dt
from backend.services.telemetry_service import TelemetryService
from backend.models.realtime import (
    InverterACRealtimeCreate,
    mpptRealtimeCreate,
    stringRealtimeCreate,
    ProjectRealtimeCreate,
    GridRealtimeCreate,
    LoadRealtimeCreate,
    BatteryRealtimeCreate
)

logger = logging.getLogger(__name__)


def _num(value, default: float = 0.0) -> float:
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _num_or_none(value: Any, round_digits: Optional[int] = None) -> Optional[float]:
    if value is None:
        return None
    try:
        f = float(value)
        return round(f, round_digits) if round_digits is not None else f
    except (TypeError, ValueError):
        return None


class PersistenceWorker(threading.Thread):
    def __init__(
        self,
        cache_db: CacheDB,
        realtime_db: RealtimeDB,
        energy_service: EnergyService,
        interval: float = 300.0,
        string_monitor=None,
        metadata_db: Optional[Any] = None
    ):
        super().__init__()
        self.cache_db = cache_db
        self.realtime_db = realtime_db
        self.energy_service = energy_service
        self.string_monitor = string_monitor # Tham chiếu đến service theo dõi string
        self.metadata_db = metadata_db
        if self.metadata_db is None:
            try:
                from backend.db_manager import MetadataDB
                from backend.core.config import settings
                self.metadata_db = MetadataDB(settings.METADATA_DB)
            except Exception as e:
                logger.warning(f"Persistence Worker: Could not initialize MetadataDB fallback: {e}")
        self.telemetry = TelemetryService(realtime_db)
        self.interval = interval
        self.daemon = True
        self._stop_event = threading.Event()
        self._last_purge_date = None
        self.last_heartbeat = time.monotonic()

    def run(self):
        logger.info(f"Persistence Worker started (Interval: {self.interval}s)")
        self.last_heartbeat = time.monotonic()
        while not self._stop_event.is_set():
            try:
                self._save_snapshot()
            except Exception as e:
                logger.error(f"Error in Persistence Worker snapshot: {e}")
            self.last_heartbeat = time.monotonic()
            time.sleep(self.interval)

    def stop(self):
        self._stop_event.set()

    def _save_snapshot(self):
        logger.info("Persistence Worker: Saving snapshot to disk...")
        now = datetime.now()
        
        # Reset mốc năng lượng hàng ngày khi sang ngày mới (không giới hạn cứng < 10 phút)
        today_date = now.date()
        if self._last_purge_date != today_date:
            if self._last_purge_date is not None or (now.hour == 0 and now.minute < 10):
                logger.info("Persistence Worker: Midnight reset triggered.")
                if self.energy_service is not None and hasattr(self.energy_service, "reset_daily"):
                    self.energy_service.reset_daily()
            self._last_purge_date = today_date

        try:
            # 1. Fetch dữ liệu từ CacheDB (RAM) với try...except cô lập từng bảng
            ac_rows = []
            mppt_rows = []
            string_rows = []
            grid_rows = []
            load_rows = []
            battery_rows = []

            try:
                ac_rows = self.cache_db.get_all_ac_cache(max_age_seconds=self.interval)
            except Exception as e:
                logger.error(f"Persistence Worker: Error fetching inverter_ac_cache: {e}")

            try:
                mppt_rows = self.cache_db.get_all_mppt_cache(max_age_seconds=self.interval)
            except Exception as e:
                logger.error(f"Persistence Worker: Error fetching mppt_cache: {e}")

            try:
                string_rows = self.cache_db.get_all_string_cache(max_age_seconds=self.interval)
            except Exception as e:
                logger.error(f"Persistence Worker: Error fetching string_cache: {e}")

            try:
                grid_rows = self.cache_db.get_all_grid_cache(max_age_seconds=self.interval)
            except Exception as e:
                logger.error(f"Persistence Worker: Error fetching grid_cache: {e}")

            try:
                load_rows = self.cache_db.get_all_load_cache(max_age_seconds=self.interval)
            except Exception as e:
                logger.error(f"Persistence Worker: Error fetching load_cache: {e}")

            try:
                battery_rows = self.cache_db.get_all_battery_cache(max_age_seconds=self.interval)
            except Exception as e:
                logger.error(f"Persistence Worker: Error fetching battery_cache: {e}")

            if not ac_rows and not grid_rows:
                logger.info("Persistence Worker: No AC or Grid data in cache. Skipping snapshot.")
                return

            project_inverter_ids = {}
            for ac in ac_rows:
                project_inverter_ids.setdefault(ac["project_id"], set()).add(ac["inverter_id"])

            sleep_projects = {
                project_id
                for project_id, inverter_ids in project_inverter_ids.items()
                if self.telemetry.is_all_inverters_sleep(inverter_ids, self.cache_db)
            }

            if sleep_projects:
                logger.info(f"Persistence Worker: Skipping snapshot for all-sleep projects: {sorted(sleep_projects)}")

            project_aggs = {} # project_id -> {metrics}
            online_invs_by_proj = {} # project_id -> set(inverter_id)
            pending_energy_commits = [] # [(inverter_id, e_total, delta_e)]

            # 2. Process Inverter AC & Start Project Aggregation
            ac_records = []
            for ac in ac_rows:
                inv_id = ac["inverter_id"]
                proj_id = ac["project_id"]
                if proj_id in sleep_projects:
                    continue
                polling_time = ac["updated_at"]

                e_total = _num_or_none(ac.get("E_total"))
                e_daily = _num_or_none(ac.get("E_daily"))
                temp_c = _num_or_none(ac.get("Temp_C"))

                if self.energy_service is not None:
                    snap_energy = self.energy_service.prepare_snapshot(inv_id, e_total, e_daily)
                    delta_e = snap_energy["delta_E_monthly"]
                    e_month = snap_energy["E_monthly"]
                    pending_energy_commits.append((inv_id, e_total, delta_e))
                else:
                    delta_e = _num_or_none(ac.get("delta_E_monthly"))
                    e_month = _num_or_none(ac.get("E_monthly"))

                raw_p_ac = ac.get("P_ac")
                p_ac_kw = round(float(raw_p_ac) / 1000.0, 3) if raw_p_ac is not None else None
                
                raw_q_ac = ac.get("Q_ac")
                q_ac_kvar = round(float(raw_q_ac) / 1000.0, 3) if raw_q_ac is not None else None

                ac_records.append(InverterACRealtimeCreate(
                    project_id=proj_id, inverter_id=inv_id,
                    IR=_num_or_none(ac.get("IR")), Temp_C=temp_c,
                    P_ac=p_ac_kw, Q_ac=q_ac_kvar,
                    V_a=_num_or_none(ac.get("V_a")), V_b=_num_or_none(ac.get("V_b")), V_c=_num_or_none(ac.get("V_c")),
                    I_a=_num_or_none(ac.get("I_a")), I_b=_num_or_none(ac.get("I_b")), I_c=_num_or_none(ac.get("I_c")),
                    PF=_num_or_none(ac.get("PF")), H=_num_or_none(ac.get("H")),
                    E_daily=e_daily,
                    delta_E_monthly=delta_e,
                    E_monthly=e_month,
                    E_total=e_total,
                    created_at=polling_time
                ))

                if proj_id not in project_aggs:
                    project_aggs[proj_id] = {
                        "Temp_C": 0.0, "temp_count": 0,
                        "P_ac": 0.0, "P_dc": 0.0,
                        "E_daily": 0.0, "delta_E_monthly": 0.0, "E_monthly": 0.0, "E_total": 0.0,
                        "count": 0, "time": polling_time
                    }
                agg = project_aggs[proj_id]
                if polling_time and (not agg["time"] or polling_time > agg["time"]):
                    agg["time"] = polling_time
                if temp_c is not None:
                    agg["Temp_C"] += temp_c
                    agg["temp_count"] += 1
                if p_ac_kw is not None:
                    agg["P_ac"] += p_ac_kw
                if e_daily is not None:
                    agg["E_daily"] += e_daily
                if delta_e is not None:
                    agg["delta_E_monthly"] += delta_e
                if e_month is not None:
                    agg["E_monthly"] += e_month
                if e_total is not None:
                    agg["E_total"] += e_total

                agg["count"] += 1
                online_invs_by_proj.setdefault(proj_id, set()).add(inv_id)

            # 3. Process MPPT & Aggregate P_dc
            mppt_records = []
            for item in mppt_rows:
                raw_p_mppt = item.get("P_mppt")
                p_mppt_kw = round(float(raw_p_mppt) / 1000.0, 3) if raw_p_mppt is not None else None
                
                raw_max_p = item.get("Max_P")
                max_p_kw = round(float(raw_max_p) / 1000.0, 3) if raw_max_p is not None else None
                proj_id = item["project_id"]
                if proj_id in sleep_projects:
                    continue

                mppt_records.append(mpptRealtimeCreate(
                    project_id=proj_id,
                    inverter_id=item["inverter_id"],
                    mppt_index=item["mppt_index"],
                    string_on_mppt=item.get("string_on_mppt"),
                    V_mppt=_num_or_none(item.get("V_mppt")),
                    I_mppt=_num_or_none(item.get("I_mppt")),
                    P_mppt=p_mppt_kw,
                    Max_I=_num_or_none(item.get("Max_I")),
                    Max_V=_num_or_none(item.get("Max_V")),
                    Max_P=max_p_kw,
                    created_at=item.get("updated_at", "")
                ))

                if proj_id in project_aggs and p_mppt_kw is not None:
                    project_aggs[proj_id]["P_dc"] += p_mppt_kw

            # 4. Process String
            string_records = []
            for item in string_rows:
                if item["project_id"] in sleep_projects:
                    continue
                string_records.append(stringRealtimeCreate(
                    project_id=item["project_id"],
                    inverter_id=item["inverter_id"],
                    mppt_id=item["mppt_id"],
                    string_id=item["string_id"],
                    I_string=_num_or_none(item.get("I_string")),
                    max_I=_num_or_none(item.get("max_I")),
                    created_at=item.get("updated_at", "")
                ))

            # 5. Final Persist Inverters to RealtimeDB
            if ac_records:
                try:
                    self.realtime_db.post_inverter_ac_batch(ac_records)
                    logger.info(f"Persistence Worker: Saved {len(ac_records)} inverter AC records.")
                    for inv_id, e_tot, d_e in pending_energy_commits:
                        if e_tot is not None and self.energy_service is not None:
                            self.energy_service.commit_snapshot(inv_id, e_tot, committed_delta=d_e)
                except Exception as e:
                    logger.error(f"Persistence Worker: Error saving inverter AC: {e}")

            if mppt_records:
                try:
                    self.realtime_db.post_mppt_batch(mppt_records)
                    logger.info(f"Persistence Worker: Saved {len(mppt_records)} MPPT records.")
                except Exception as e:
                    logger.error(f"Persistence Worker: Error saving MPPT: {e}")

            if string_records:
                try:
                    self.realtime_db.post_string_batch(string_records)
                    logger.info(f"Persistence Worker: Saved {len(string_records)} String records.")
                except Exception as e:
                    logger.error(f"Persistence Worker: Error saving String: {e}")

            # Cộng bù sản lượng tích lũy của các inverter active đang offline/ngủ để Project không bị sụt số
            if self.metadata_db is not None:
                for pid, agg in project_aggs.items():
                    online_ids = online_invs_by_proj.get(pid, set())
                    try:
                        proj_invs = self.metadata_db.get_inverters_by_project(pid)
                    except Exception as e:
                        logger.warning(f"Persistence Worker: Error fetching inverters for project {pid}: {e}")
                        proj_invs = []

                    ref_dt = _parse_local_dt(agg["time"]) or now
                    for inv in proj_invs:
                        if not getattr(inv, "is_active", True) or inv.id in online_ids:
                            continue
                        fb = get_inverter_fallback_energy(
                            inv.id,
                            cache_db=self.cache_db,
                            realtime_db=self.realtime_db,
                            reference_dt=ref_dt,
                            energy_service=self.energy_service,
                        )
                        agg["E_daily"] += fb["E_daily"]
                        agg["E_monthly"] += fb["E_monthly"]
                        agg["E_total"] += fb["E_total"]

            for pid, agg in project_aggs.items():
                if agg["count"] > 0:
                    try:
                        avg_temp = round(agg["Temp_C"] / agg["temp_count"], 2) if agg["temp_count"] > 0 else None
                        p_rec = ProjectRealtimeCreate(
                            project_id=pid,
                            Temp_C=avg_temp,
                            P_ac=round(agg["P_ac"], 2),
                            P_dc=round(agg["P_dc"], 2),
                            E_daily=round(agg["E_daily"], 2),
                            delta_E_monthly=round(agg["delta_E_monthly"], 2),
                            E_monthly=round(agg["E_monthly"], 2),
                            E_total=round(agg["E_total"], 2),
                            severity="STABLE",
                            created_at=agg["time"]
                        )
                        self.realtime_db.post_project_realtime(p_rec)
                    except Exception as e:
                        logger.error(f"Persistence Worker: Error saving Project {pid}: {e}")

            if project_aggs:
                logger.info(f"Persistence Worker: Saved {len(project_aggs)} project aggregates.")

            # 6. Process & Persist Grid
            grid_records = []
            for g in grid_rows:
                grid_records.append(GridRealtimeCreate(
                    project_id=g["project_id"],
                    e_import_daily=_num_or_none(g.get("e_import_daily")),
                    e_export_daily=_num_or_none(g.get("e_export_daily")),
                    e_import_total=_num_or_none(g.get("e_import_total")),
                    e_export_total=_num_or_none(g.get("e_export_total")),
                    u_a=_num_or_none(g.get("u_a")), u_b=_num_or_none(g.get("u_b")), u_c=_num_or_none(g.get("u_c")),
                    i_a=_num_or_none(g.get("i_a")), i_b=_num_or_none(g.get("i_b")), i_c=_num_or_none(g.get("i_c")),
                    p_a=_num_or_none(g.get("p_a")), p_b=_num_or_none(g.get("p_b")), p_c=_num_or_none(g.get("p_c")),
                    p_grid_total=_num_or_none(g.get("p_grid_total")),
                    p_ac_grid_total=_num_or_none(g.get("p_ac_grid_total")),
                    q_grid_total=_num_or_none(g.get("q_grid_total")),
                    s_grid_total=_num_or_none(g.get("s_grid_total")),
                    pf=_num_or_none(g.get("pf")), f=_num_or_none(g.get("f")),
                    created_at=g.get("updated_at", "")
                ))
            if grid_records:
                try:
                    self.realtime_db.post_grid_realtime_batch(grid_records)
                    logger.info(f"Persistence Worker: Saved {len(grid_records)} Grid records.")
                except Exception as e:
                    logger.error(f"Persistence Worker: Error saving Grid records: {e}")

            # 7. Process & Persist Load
            load_records = []
            for l in load_rows:
                load_records.append(LoadRealtimeCreate(
                    project_id=l["project_id"],
                    e_daily=_num_or_none(l.get("e_daily")),
                    e_total=_num_or_none(l.get("e_total")),
                    p_load=_num_or_none(l.get("p_load")),
                    e_backup_daily=_num_or_none(l.get("e_backup_daily")),
                    e_backup_total=_num_or_none(l.get("e_backup_total")),
                    u_backup_a=_num_or_none(l.get("u_backup_a")), u_backup_b=_num_or_none(l.get("u_backup_b")), u_backup_c=_num_or_none(l.get("u_backup_c")),
                    i_backup_a=_num_or_none(l.get("i_backup_a")), i_backup_b=_num_or_none(l.get("i_backup_b")), i_backup_c=_num_or_none(l.get("i_backup_c")),
                    p_backup_a=_num_or_none(l.get("p_backup_a")), p_backup_b=_num_or_none(l.get("p_backup_b")), p_backup_c=_num_or_none(l.get("p_backup_c")),
                    s_backup_load=_num_or_none(l.get("s_backup_load")),
                    e_smart_daily=_num_or_none(l.get("e_smart_daily")),
                    e_smart_total=_num_or_none(l.get("e_smart_total")),
                    u_smart_a=_num_or_none(l.get("u_smart_a")), u_smart_b=_num_or_none(l.get("u_smart_b")), u_smart_c=_num_or_none(l.get("u_smart_c")),
                    i_smart_a=_num_or_none(l.get("i_smart_a")), i_smart_b=_num_or_none(l.get("i_smart_b")), i_smart_c=_num_or_none(l.get("i_smart_c")),
                    p_smart_a=_num_or_none(l.get("p_smart_a")), p_smart_b=_num_or_none(l.get("p_smart_b")), p_smart_c=_num_or_none(l.get("p_smart_c")),
                    s_smart_load=_num_or_none(l.get("s_smart_load")),
                    created_at=l.get("updated_at", "")
                ))
            if load_records:
                try:
                    self.realtime_db.post_load_realtime_batch(load_records)
                    logger.info(f"Persistence Worker: Saved {len(load_records)} Load records.")
                except Exception as e:
                    logger.error(f"Persistence Worker: Error saving Load records: {e}")

            # 8. Process & Persist Battery
            battery_records = []
            for b in battery_rows:
                battery_records.append(BatteryRealtimeCreate(
                    project_id=b["project_id"],
                    serial_number=b.get("serial_number", ""),
                    cycle_count=_num_or_none(b.get("cycle_count")),
                    e_charge_daily=_num_or_none(b.get("e_charge_daily")),
                    e_discharge_daily=_num_or_none(b.get("e_discharge_daily")),
                    e_charge_total=_num_or_none(b.get("e_charge_total")),
                    e_discharge_total=_num_or_none(b.get("e_discharge_total")),
                    inv_batt_u=_num_or_none(b.get("inv_batt_u")), inv_batt_i=_num_or_none(b.get("inv_batt_i")), inv_batt_p=_num_or_none(b.get("inv_batt_p")),
                    bms_batt_u=_num_or_none(b.get("bms_batt_u")), bms_batt_i=_num_or_none(b.get("bms_batt_i")), bms_batt_p=_num_or_none(b.get("bms_batt_p")),
                    bms_batt_soc=_num_or_none(b.get("bms_batt_soc")), bms_batt_soh=_num_or_none(b.get("bms_batt_soh")),
                    bms_max_charge_i=_num_or_none(b.get("bms_max_charge_i")), bms_max_discharge_i=_num_or_none(b.get("bms_max_discharge_i")),
                    bms_discharge_volt_limit=_num_or_none(b.get("bms_discharge_volt_limit")),
                    bms_state=b.get("bms_state"),
                    bms_min_cell_volt=_num_or_none(b.get("bms_min_cell_volt")), bms_max_cell_volt=_num_or_none(b.get("bms_max_cell_volt")),
                    bms_min_cell_temp=_num_or_none(b.get("bms_min_cell_temp")), bms_max_cell_temp=_num_or_none(b.get("bms_max_cell_temp")),
                    created_at=b.get("updated_at", "")
                ))
            if battery_records:
                try:
                    self.realtime_db.post_battery_realtime_batch(battery_records)
                    logger.info(f"Persistence Worker: Saved {len(battery_records)} Battery records.")
                except Exception as e:
                    logger.error(f"Persistence Worker: Error saving Battery records: {e}")

        finally:
            # Dọn dẹp cache cũ hơn 5 phút LUÔN LUÔN ĐƯỢC CHẠY trong finally!
            try:
                purge_age = max(360.0, self.interval + 60.0)
                self.cache_db.purge_old_cache(max_age_seconds=purge_age)
                logger.info(f"Persistence Worker: Purged cache older than {purge_age}s.")
            except Exception as e:
                logger.error(f"Persistence Worker: Error purging old cache: {e}")
