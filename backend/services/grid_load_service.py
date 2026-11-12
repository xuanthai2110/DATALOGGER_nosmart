import logging
import threading
from datetime import datetime, date
from typing import Dict, Optional, Tuple, List, Any
import math

from backend.db_manager import CacheDB
from backend.models.meter import MeterResponse
from backend.models.realtime import GridRealtimeCreate, LoadRealtimeCreate
from backend.services.energy_service import get_inverter_fallback_energy

logger = logging.getLogger(__name__)


def _num(val: Any, default: float = 0.0) -> float:
    if val is None:
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _num_or_none(val: Any, round_digits: Optional[int] = None) -> Optional[float]:
    if val is None:
        return None
    try:
        f = float(val)
        return round(f, round_digits) if round_digits is not None else f
    except (TypeError, ValueError):
        return None


class GridLoadService:
    """Service tính toán chuẩn hóa công suất và sản lượng Lưới (Grid) & Phụ tải (Load)
    dựa trên thiết lập vị trí Meter (location) và chiều CT (ct_direct).
    Hỗ trợ giá trị None (NULL) khi thiết bị không đo hoặc không hỗ trợ cảm biến.
    """

    def __init__(self, cache_db: CacheDB, metadata_db=None, realtime_db=None):
        self.cache_db = cache_db
        self.metadata_db = metadata_db
        self.realtime_db = realtime_db
        self._base_lock = threading.RLock()

        # State lưu mốc đầu ngày trong RAM (kèm cơ chế chốt/khôi phục với RealtimeDB):
        # {project_id: {"date": date, "e_import_base": float, "e_export_base": float, "e_load_base": float, "needs_realtime_anchor": bool}}
        self._daily_bases: Dict[int, Dict[str, Any]] = {}

    @staticmethod
    def _today() -> date:
        return date.today()

    def _restore_base_from_realtime_db(
        self,
        project_id: int,
        today: date,
        e_import_total: float,
        e_export_total: float,
        e_load_total: float,
    ) -> Optional[Dict[str, Any]]:
        """Khôi phục mốc 00:00 từ bản ghi đầu ngày trong RealtimeDB khi service vừa khởi động lại."""
        if not self.realtime_db or not hasattr(self.realtime_db, "get_first_grid_realtime_of_day"):
            return None

        today_str = today.isoformat()
        try:
            first_grid = self.realtime_db.get_first_grid_realtime_of_day(project_id, today_str)
        except Exception as e:
            logger.warning(f"[GridLoadService] Failed to query first grid record for project {project_id}: {e}")
            return None

        if not first_grid:
            return None

        raw_imp_total = getattr(first_grid, "e_import_total", None)
        raw_exp_total = getattr(first_grid, "e_export_total", None)
        if not isinstance(raw_imp_total, (int, float)) or isinstance(raw_imp_total, bool):
            return None

        first_imp_daily = getattr(first_grid, "e_import_daily", None)
        first_imp_daily_val = float(first_imp_daily) if isinstance(first_imp_daily, (int, float)) and not isinstance(first_imp_daily, bool) else 0.0
        imp_base = max(0.0, round(float(raw_imp_total) - first_imp_daily_val, 2))

        if isinstance(raw_exp_total, (int, float)) and not isinstance(raw_exp_total, bool):
            first_exp_daily = getattr(first_grid, "e_export_daily", None)
            first_exp_daily_val = float(first_exp_daily) if isinstance(first_exp_daily, (int, float)) and not isinstance(first_exp_daily, bool) else 0.0
            exp_base = max(0.0, round(float(raw_exp_total) - first_exp_daily_val, 2))
        else:
            exp_base = e_export_total

        # Nếu công tơ bị reset/thay mới nhỏ hơn mốc đầu ngày thì neo lại theo giá trị dương hiện tại
        if e_import_total > 0 and imp_base > e_import_total:
            logger.warning(
                f"[GridLoadService] Meter import total ({e_import_total}) < restored base ({imp_base}) "
                f"for project {project_id}. Re-anchoring import_base."
            )
            imp_base = e_import_total
        if e_export_total > 0 and exp_base > e_export_total:
            logger.warning(
                f"[GridLoadService] Meter export total ({e_export_total}) < restored base ({exp_base}) "
                f"for project {project_id}. Re-anchoring export_base."
            )
            exp_base = e_export_total

        load_base = e_load_total
        if hasattr(self.realtime_db, "get_first_load_realtime_of_day"):
            try:
                first_load = self.realtime_db.get_first_load_realtime_of_day(project_id, today_str)
                raw_load_total = getattr(first_load, "e_total", None) if first_load else None
                if isinstance(raw_load_total, (int, float)) and not isinstance(raw_load_total, bool):
                    raw_load_daily = getattr(first_load, "e_daily", None)
                    load_daily_val = float(raw_load_daily) if isinstance(raw_load_daily, (int, float)) and not isinstance(raw_load_daily, bool) else 0.0
                    load_base = max(0.0, round(float(raw_load_total) - load_daily_val, 2))
            except Exception as e:
                logger.debug(f"[GridLoadService] Could not restore load base for project {project_id}: {e}")

        logger.info(
            f"[GridLoadService] Restored daily base from RealtimeDB for project {project_id} ({today_str}): "
            f"import_base={imp_base}, export_base={exp_base}"
        )
        return {
            "date": today,
            "e_import_base": imp_base,
            "e_export_base": exp_base,
            "e_load_base": load_base,
            "needs_realtime_anchor": False,
        }

    def _get_or_update_daily_base(self, project_id: int, e_import_total: float, e_export_total: float, e_load_total: float) -> Dict[str, Any]:
        today = self._today()
        with self._base_lock:
            base = self._daily_bases.get(project_id)

            if base and base.get("date") == today:
                if e_import_total < base["e_import_base"] and (e_import_total > 0 or base["e_import_base"] < 100.0):
                    logger.warning(
                        f"[GridLoadService] Counter rollback detected for project {project_id}: "
                        f"e_import_total={e_import_total} < import_base={base['e_import_base']}. Re-anchoring."
                    )
                    base["e_import_base"] = e_import_total
                if e_export_total < base["e_export_base"] and (e_export_total > 0 or base["e_export_base"] < 100.0):
                    logger.warning(
                        f"[GridLoadService] Counter rollback detected for project {project_id}: "
                        f"e_export_total={e_export_total} < export_base={base['e_export_base']}. Re-anchoring."
                    )
                    base["e_export_base"] = e_export_total
                return base

            restored = self._restore_base_from_realtime_db(
                project_id, today, e_import_total, e_export_total, e_load_total
            )
            if restored is not None:
                self._daily_bases[project_id] = restored
                return restored

            base = {
                "date": today,
                "e_import_base": e_import_total,
                "e_export_base": e_export_total,
                "e_load_base": e_load_total,
                "needs_realtime_anchor": (self.realtime_db is not None),
            }
            self._daily_bases[project_id] = base
            logger.info(
                f"[GridLoadService] Reset daily base for project {project_id} ({today.isoformat()}): "
                f"import_base={e_import_total}, export_base={e_export_total}"
            )
            return base

    def _persist_daily_anchor(self, project_id: int, grid_dict: dict, load_dict: dict) -> bool:
        """Lưu ngay bản ghi mốc 00:00 xuống RealtimeDB khi chuyển ngày mới."""
        if not self.realtime_db:
            return False

        saved_any = False
        try:
            if hasattr(self.realtime_db, "post_grid_realtime"):
                self.realtime_db.post_grid_realtime(GridRealtimeCreate(
                    project_id=project_id,
                    e_import_daily=grid_dict.get("e_import_daily"),
                    e_export_daily=grid_dict.get("e_export_daily"),
                    e_import_total=grid_dict.get("e_import_total"),
                    e_export_total=grid_dict.get("e_export_total"),
                    u_a=grid_dict.get("u_a"),
                    u_b=grid_dict.get("u_b"),
                    u_c=grid_dict.get("u_c"),
                    i_a=grid_dict.get("i_a"),
                    i_b=grid_dict.get("i_b"),
                    i_c=grid_dict.get("i_c"),
                    p_a=grid_dict.get("p_a"),
                    p_b=grid_dict.get("p_b"),
                    p_c=grid_dict.get("p_c"),
                    p_grid_total=grid_dict.get("p_grid_total"),
                    p_ac_grid_total=grid_dict.get("p_ac_grid_total"),
                    q_grid_total=grid_dict.get("q_grid_total"),
                    s_grid_total=grid_dict.get("s_grid_total"),
                    pf=grid_dict.get("pf"),
                    f=grid_dict.get("f"),
                    created_at=grid_dict.get("updated_at"),
                ))
                saved_any = True
            if hasattr(self.realtime_db, "post_load_realtime"):
                self.realtime_db.post_load_realtime(LoadRealtimeCreate(
                    project_id=project_id,
                    e_daily=load_dict.get("e_daily"),
                    e_total=load_dict.get("e_total"),
                    p_load=load_dict.get("p_load"),
                    e_backup_daily=load_dict.get("e_backup_daily"),
                    e_backup_total=load_dict.get("e_backup_total"),
                    u_backup_a=load_dict.get("u_backup_a"),
                    u_backup_b=load_dict.get("u_backup_b"),
                    u_backup_c=load_dict.get("u_backup_c"),
                    i_backup_a=load_dict.get("i_backup_a"),
                    i_backup_b=load_dict.get("i_backup_b"),
                    i_backup_c=load_dict.get("i_backup_c"),
                    p_backup_a=load_dict.get("p_backup_a"),
                    p_backup_b=load_dict.get("p_backup_b"),
                    p_backup_c=load_dict.get("p_backup_c"),
                    s_backup_load=load_dict.get("s_backup_load"),
                    e_smart_daily=load_dict.get("e_smart_daily"),
                    e_smart_total=load_dict.get("e_smart_total"),
                    u_smart_a=load_dict.get("u_smart_a"),
                    u_smart_b=load_dict.get("u_smart_b"),
                    u_smart_c=load_dict.get("u_smart_c"),
                    i_smart_a=load_dict.get("i_smart_a"),
                    i_smart_b=load_dict.get("i_smart_b"),
                    i_smart_c=load_dict.get("i_smart_c"),
                    p_smart_a=load_dict.get("p_smart_a"),
                    p_smart_b=load_dict.get("p_smart_b"),
                    p_smart_c=load_dict.get("p_smart_c"),
                    s_smart_load=load_dict.get("s_smart_load"),
                    created_at=load_dict.get("updated_at"),
                ))
                saved_any = True
            if saved_any:
                logger.info(
                    f"[GridLoadService] Saved daily anchor snapshot to RealtimeDB for project {project_id}: "
                    f"e_import_total={grid_dict.get('e_import_total')}, e_export_total={grid_dict.get('e_export_total')}"
                )
        except Exception as e:
            logger.error(f"[GridLoadService] Failed to save daily anchor snapshot for project {project_id}: {e}")
            return False
        return saved_any

    def calculate(
        self,
        project_id: int,
        meter_data: dict,
        meter_meta: Optional[Any],
        inverter_ac_rows: List[dict],
        master_inverter_id: Optional[int] = None,
        offline_energy: Optional[Dict[str, float]] = None,
    ) -> Tuple[dict, dict]:
        """Thực hiện tính toán chuẩn hóa cho khối grid và load.

        Returns:
            (grid_dict, load_dict)
        """
        now_str = datetime.now().isoformat()

        # 1. Tổng hợp công suất & sản lượng AC các Inverter thuộc dự án
        p_inv_total = 0.0
        p_a_inv = 0.0
        p_b_inv = 0.0
        p_c_inv = 0.0
        q_inv_total = 0.0
        e_inv_daily_total = 0.0
        e_inv_total = 0.0
        
        for ac in inverter_ac_rows:
            p_ac = _num(ac.get("P_ac"))
            p_inv_total += p_ac
            q_inv_total += _num(ac.get("Q_ac"))
            e_inv_daily_total += _num(ac.get("E_daily"))
            e_inv_total += _num(ac.get("E_total"))
            # Pha inverter (nếu có đo từng pha, P_a = V_a * I_a * PF hoặc chia đều)
            v_a, i_a = _num(ac.get("V_a")), _num(ac.get("I_a"))
            v_b, i_b = _num(ac.get("V_b")), _num(ac.get("I_b"))
            v_c, i_c = _num(ac.get("V_c")), _num(ac.get("I_c"))
            pf = _num(ac.get("PF"), 1.0)
            if v_a > 0 and i_a > 0:
                p_a_inv += v_a * i_a * pf
                p_b_inv += v_b * i_b * pf
                p_c_inv += v_c * i_c * pf
            else:
                p_a_inv += p_ac / 3.0
                p_b_inv += p_ac / 3.0
                p_c_inv += p_ac / 3.0

        if offline_energy:
            e_inv_daily_total += _num(offline_energy.get("E_daily"))
            e_inv_total += _num(offline_energy.get("E_total"))

        # 2. Đọc các thông số thô từ Meter Cache
        raw_p_meter = meter_data.get("P_total") if meter_data.get("P_total") is not None else meter_data.get("p_total")
        p_meter = _num(raw_p_meter)
        
        raw_p_a_m = meter_data.get("P_a") if meter_data.get("P_a") is not None else meter_data.get("p_a")
        raw_p_b_m = meter_data.get("P_b") if meter_data.get("P_b") is not None else meter_data.get("p_b")
        raw_p_c_m = meter_data.get("P_c") if meter_data.get("P_c") is not None else meter_data.get("p_c")
        
        p_a_m = _num(raw_p_a_m) if raw_p_a_m is not None else None
        p_b_m = _num(raw_p_b_m) if raw_p_b_m is not None else None
        p_c_m = _num(raw_p_c_m) if raw_p_c_m is not None else None

        raw_q_meter = meter_data.get("Q_total") if meter_data.get("Q_total") is not None else meter_data.get("q_total")
        q_meter = _num(raw_q_meter)

        raw_s_meter = meter_data.get("S_total") if meter_data.get("S_total") is not None else meter_data.get("s_total")
        s_meter = _num_or_none(raw_s_meter, 2)

        raw_pf = meter_data.get("PF") if meter_data.get("PF") is not None else meter_data.get("pf")
        pf_meter = _num_or_none(raw_pf, 3)

        raw_f = meter_data.get("F") if meter_data.get("F") is not None else meter_data.get("f")
        f_meter = _num_or_none(raw_f, 2)
        if f_meter is None:
            # Fallback lấy tần số lưới từ Inverter nếu Meter (VD: Huawei SmartLogger) không đo F
            for ac in inverter_ac_rows:
                raw_inv_f = (
                    ac.get("H")
                    if ac.get("H") is not None
                    else ac.get("grid_hz")
                    if ac.get("grid_hz") is not None
                    else ac.get("f")
                )
                inv_f = _num_or_none(raw_inv_f, 2)
                if inv_f is not None and inv_f > 0:
                    f_meter = inv_f
                    break
        
        raw_v_a = meter_data.get("V_a") if meter_data.get("V_a") is not None else meter_data.get("v_a")
        raw_v_b = meter_data.get("V_b") if meter_data.get("V_b") is not None else meter_data.get("v_b")
        raw_v_c = meter_data.get("V_c") if meter_data.get("V_c") is not None else meter_data.get("v_c")
        u_a = _num_or_none(raw_v_a, 2)
        u_b = _num_or_none(raw_v_b, 2)
        u_c = _num_or_none(raw_v_c, 2)

        raw_i_a = meter_data.get("I_a") if meter_data.get("I_a") is not None else meter_data.get("i_a")
        raw_i_b = meter_data.get("I_b") if meter_data.get("I_b") is not None else meter_data.get("i_b")
        raw_i_c = meter_data.get("I_c") if meter_data.get("I_c") is not None else meter_data.get("i_c")
        i_a = _num_or_none(raw_i_a, 2)
        i_b = _num_or_none(raw_i_b, 2)
        i_c = _num_or_none(raw_i_c, 2)
        
        e_pt_import = _num(meter_data.get("e_pt_import"))
        e_pt_export = _num(meter_data.get("e_pt_export"))

        # 3. Xác định vị trí và chiều CT từ metadata
        loc = getattr(meter_meta, "location", "GRID") if meter_meta else "GRID"
        ct_dir = getattr(meter_meta, "ct_direct", "GRID_TO_LOAD") if meter_meta else "GRID_TO_LOAD"
        
        loc = (loc or "GRID").upper()
        ct_dir = (ct_dir or "GRID_TO_LOAD").upper()

        # 4. Áp dụng ma trận 4 trường hợp
        if loc == "GRID":
            if ct_dir == "LOAD_TO_GRID":
                # Trường hợp 1: Meter LƯỚI, CT TẢI -> LƯỚI
                p_grid_total = - p_meter
                q_grid_total = - q_meter
                p_a_grid = (- p_a_m) if p_a_m is not None else None
                p_b_grid = (- p_b_m) if p_b_m is not None else None
                p_c_grid = (- p_c_m) if p_c_m is not None else None
                
                p_load = max(0.0, p_inv_total + p_grid_total)
                e_export_total = e_pt_export if e_pt_export > 0 else e_pt_import
                e_import_total = e_pt_import if e_pt_export > 0 else e_pt_export

            else:
                # Trường hợp 2: Meter LƯỚI, CT LƯỚI -> TẢI (Mặc định chuẩn)
                p_grid_total = p_meter
                q_grid_total = q_meter
                p_a_grid = p_a_m
                p_b_grid = p_b_m
                p_c_grid = p_c_m
                
                p_load = max(0.0, p_inv_total + p_grid_total)
                e_import_total = e_pt_import
                e_export_total = e_pt_export

        else: # loc == "LOAD"
            if ct_dir == "LOAD_TO_GRID":
                # Trường hợp 4: Meter TẢI, CT bị đấu ngược
                p_load = max(0.0, - p_meter)
                q_load = - q_meter
                p_grid_total = p_load - p_inv_total
                q_grid_total = q_load - q_inv_total
                p_a_grid = ((- p_a_m) - p_a_inv) if p_a_m is not None else None
                p_b_grid = ((- p_b_m) - p_b_inv) if p_b_m is not None else None
                p_c_grid = ((- p_c_m) - p_c_inv) if p_c_m is not None else None
                e_import_total = e_pt_import
                e_export_total = e_pt_export
            else:
                # Trường hợp 3: Meter TẢI, CT LƯỚI -> TẢI (Chuẩn đo tải)
                p_load = max(0.0, p_meter)
                q_load = q_meter
                p_grid_total = p_load - p_inv_total
                q_grid_total = q_load - q_inv_total
                p_a_grid = (p_a_m - p_a_inv) if p_a_m is not None else None
                p_b_grid = (p_b_m - p_b_inv) if p_b_m is not None else None
                p_c_grid = (p_c_m - p_c_inv) if p_c_m is not None else None
                e_import_total = e_pt_import
                e_export_total = e_pt_export

        # 5. Điện năng tích lũy tải & sản lượng ngày (Ưu tiên số liệu đo trực tiếp từ Meter Solis nếu có)
        raw_e_load_total = meter_data.get("e_load_total")
        raw_e_load_daily = meter_data.get("e_load_daily")
        raw_p_backup = meter_data.get("p_backup") or meter_data.get("p_backup_w")

        calc_e_load_total = max(0.0, round(e_inv_total + e_import_total - e_export_total, 2))
        final_e_load_total = round(_num(raw_e_load_total), 2) if (raw_e_load_total is not None and _num(raw_e_load_total) > 0) else calc_e_load_total
        
        # Quản lý mốc ngày cho lưới (tránh chốt mốc 0.0 giả khi meter chưa có dữ liệu e_pt_*)
        has_meter_energy = (
            meter_data.get("e_pt_import") is not None
            or meter_data.get("e_pt_export") is not None
            or e_import_total > 0
            or e_export_total > 0
        )
        if has_meter_energy:
            base = self._get_or_update_daily_base(project_id, e_import_total, e_export_total, final_e_load_total)
            e_import_daily = max(0.0, round(e_import_total - base["e_import_base"], 2))
            e_export_daily = max(0.0, round(e_export_total - base["e_export_base"], 2))
        else:
            e_import_daily = 0.0
            e_export_daily = 0.0
        
        calc_e_load_daily = max(0.0, round(e_inv_daily_total + e_import_daily - e_export_daily, 2))
        final_e_load_daily = round(_num(raw_e_load_daily), 2) if (raw_e_load_daily is not None and _num(raw_e_load_daily) > 0) else calc_e_load_daily

        # Backup Load (Nếu có đọc được từ Inverter/Meter, theo spec p_backup_a..c >= 0)
        p_bk_phase = None
        s_bk = None
        if raw_p_backup is not None:
            val_bk = max(0.0, _num(raw_p_backup))
            p_bk_phase = round(val_bk / 3.0, 2)
            s_bk = round(val_bk, 2)

        # Tính S_total nếu không có S từ meter
        if s_meter is not None and s_meter > 0:
            calc_s_total = s_meter
        elif p_grid_total != 0 or q_grid_total != 0:
            calc_s_total = round(math.sqrt(p_grid_total**2 + q_grid_total**2), 2)
        else:
            calc_s_total = None

        # Đóng gói dữ liệu Grid
        grid_dict = {
            "project_id": project_id,
            "e_import_daily": round(e_import_daily, 2),
            "e_export_daily": round(e_export_daily, 2),
            "e_import_total": round(e_import_total, 2),
            "e_export_total": round(e_export_total, 2),
            "u_a": u_a,
            "u_b": u_b,
            "u_c": u_c,
            "i_a": i_a,
            "i_b": i_b,
            "i_c": i_c,
            "p_a": round(p_a_grid, 2) if p_a_grid is not None else None,
            "p_b": round(p_b_grid, 2) if p_b_grid is not None else None,
            "p_c": round(p_c_grid, 2) if p_c_grid is not None else None,
            "p_grid_total": round(p_grid_total, 2),
            "p_ac_grid_total": round(p_grid_total, 2),
            "q_grid_total": round(q_grid_total, 2),
            "s_grid_total": calc_s_total,
            "pf": pf_meter,
            "f": f_meter,
            "updated_at": now_str
        }

        # Đóng gói dữ liệu Load (Các trường backup và smart load nếu không có cảm biến thì là None)
        load_dict = {
            "project_id": project_id,
            "e_daily": round(final_e_load_daily, 2),
            "e_total": round(final_e_load_total, 2),
            "p_load": round(p_load, 2),
            "e_backup_daily": None,
            "e_backup_total": None,
            "u_backup_a": None,
            "u_backup_b": None,
            "u_backup_c": None,
            "i_backup_a": None,
            "i_backup_b": None,
            "i_backup_c": None,
            "p_backup_a": p_bk_phase,
            "p_backup_b": p_bk_phase,
            "p_backup_c": p_bk_phase,
            "s_backup_load": s_bk,
            "e_smart_daily": None,
            "e_smart_total": None,
            "u_smart_a": None,
            "u_smart_b": None,
            "u_smart_c": None,
            "i_smart_a": None,
            "i_smart_b": None,
            "i_smart_c": None,
            "p_smart_a": None,
            "p_smart_b": None,
            "p_smart_c": None,
            "s_smart_load": None,
            "updated_at": now_str
        }

        return grid_dict, load_dict

    def process_project(self, project_id: int) -> Optional[Tuple[dict, dict]]:
        """Quy trình tự động: Đọc Cache & Metadata, tính toán và lưu vào CacheDB."""
        if not self.metadata_db:
            logger.warning("[GridLoadService] metadata_db is not provided.")
            return None

        # 1. Lấy thông tin Meter của project
        meters = self.metadata_db.get_meters_by_project(project_id)
        if not meters:
            return None
        
        meter_meta = meters[0] # Lấy meter chính của dự án

        # 2. Lấy dữ liệu raw mới nhất từ Meter Cache
        meter_cache = self.cache_db.get_meter_cache(meter_meta.id, max_age_seconds=300.0)
        if not meter_cache:
            return None

        # 3. Lấy dữ liệu AC Inverter của project
        inv_metas = self.metadata_db.get_inverters_by_project(project_id)
        ac_rows = []
        offline_energy = {"E_daily": 0.0, "E_total": 0.0}
        master_inv_id = None
        for inv in inv_metas:
            if not getattr(inv, "is_active", True):
                continue
            if getattr(inv, "is_master", False):
                master_inv_id = inv.id
            ac = self.cache_db.get_ac_cache(inv.id, max_age_seconds=300.0)
            if ac:
                ac_rows.append(ac)
            else:
                fb = get_inverter_fallback_energy(
                    inv.id,
                    cache_db=self.cache_db,
                    realtime_db=self.realtime_db,
                )
                offline_energy["E_daily"] += fb["E_daily"]
                offline_energy["E_total"] += fb["E_total"]

        # 4. Tính toán
        grid_dict, load_dict = self.calculate(
            project_id,
            meter_cache,
            meter_meta,
            ac_rows,
            master_inverter_id=master_inv_id,
            offline_energy=offline_energy,
        )

        # 5. Cập nhật vào CacheDB
        self.cache_db.upsert_grid_cache(project_id, grid_dict)
        self.cache_db.upsert_load_cache(project_id, load_dict)

        # 6. Chốt mốc đầu ngày mới (00:00) trực tiếp vào RealtimeDB để chống mất mốc khi restart sớm
        with self._base_lock:
            base = self._daily_bases.get(project_id)
            should_persist_anchor = bool(base and base.get("date") == self._today() and base.get("needs_realtime_anchor"))

        if should_persist_anchor and self._persist_daily_anchor(project_id, grid_dict, load_dict):
            with self._base_lock:
                if project_id in self._daily_bases:
                    self._daily_bases[project_id]["needs_realtime_anchor"] = False

        return grid_dict, load_dict
