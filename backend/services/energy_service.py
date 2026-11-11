import logging
import threading
from datetime import date, datetime
from typing import Any, Dict, Optional
from backend.db_manager import RealtimeDB

logger = logging.getLogger(__name__)


def _parse_local_dt(ts_str: Optional[str]) -> Optional[datetime]:
    """Chuyển chuỗi thời gian ISO về naive local datetime để so sánh ngày/tháng nhất quán."""
    if not ts_str:
        return None
    try:
        dt = datetime.fromisoformat(str(ts_str).replace(" ", "T"))
        if dt.tzinfo is not None:
            dt = dt.astimezone().replace(tzinfo=None)
        return dt
    except Exception:
        return None


def get_inverter_fallback_energy(
    inverter_id: int,
    cache_db: Optional[Any] = None,
    realtime_db: Optional[Any] = None,
    reference_dt: Optional[datetime] = None,
    energy_service: Optional["EnergyService"] = None,
) -> Dict[str, float]:
    """
    Lấy sản lượng tích lũy gần nhất của một Inverter đang tạm offline/mất kết nối.
    - E_total: luôn giữ giá trị tích lũy cuối cùng.
    - E_monthly: giữ nguyên nếu bản ghi cuối thuộc cùng tháng hiện tại.
    - E_daily: giữ nguyên nếu bản ghi cuối thuộc cùng ngày với reference_dt.
    """
    ref_dt = reference_dt or datetime.now()
    if ref_dt.tzinfo is not None:
        ref_dt = ref_dt.astimezone().replace(tzinfo=None)

    c_dt = None
    c_vals = None
    if cache_db is not None:
        try:
            c_ac = cache_db.get_ac_cache(inverter_id, max_age_seconds=None)
        except Exception:
            c_ac = None
        if c_ac:
            c_dt = _parse_local_dt(c_ac.get("updated_at"))
            c_vals = (
                float(c_ac.get("E_total") or 0.0),
                float(c_ac.get("E_monthly") or 0.0),
                float(c_ac.get("E_daily") or 0.0),
            )

    r_dt = None
    r_vals = None
    if realtime_db is not None:
        try:
            r_ac = realtime_db.get_latest_inverter_ac_realtime(inverter_id)
        except Exception:
            r_ac = None
        if r_ac:
            r_dt = _parse_local_dt(getattr(r_ac, "created_at", None))
            r_vals = (
                float(getattr(r_ac, "E_total", 0.0) or 0.0),
                float(getattr(r_ac, "E_monthly", 0.0) or 0.0),
                float(getattr(r_ac, "E_daily", 0.0) or 0.0),
            )

    candidates = []
    if c_vals is not None:
        candidates.append((c_dt, 0, *c_vals))
    if r_vals is not None:
        # Khi cùng timestamp, ưu tiên bản ghi đã chuẩn hóa trên RealtimeDB
        candidates.append((r_dt, 1, *r_vals))

    if not candidates:
        return {"E_daily": 0.0, "E_monthly": 0.0, "E_total": 0.0}

    src_dt, _, e_total, e_monthly, e_daily = max(
        candidates,
        key=lambda item: (item[0] or datetime.min, item[1]),
    )

    same_day = src_dt is not None and src_dt.date() == ref_dt.date()
    same_month = src_dt is not None and (src_dt.year, src_dt.month) == (ref_dt.year, ref_dt.month)

    if same_month:
        if energy_service is not None:
            e_monthly = energy_service.get_fallback_monthly(inverter_id, e_total, e_daily if same_day else 0.0, ref_dt)
        elif e_monthly == 0.0 and r_vals is not None and r_dt is not None and (r_dt.year, r_dt.month) == (ref_dt.year, ref_dt.month):
            r_total, r_monthly, _ = r_vals
            if r_monthly > 0.0 and e_total >= r_total:
                e_monthly = round(r_monthly + (e_total - r_total), 2)

    return {
        "E_daily": e_daily if same_day else 0.0,
        "E_monthly": e_monthly if same_month else 0.0,
        "E_total": e_total,
    }


class EnergyService:
    def __init__(self, realtime_db: RealtimeDB):
        self.realtime_db = realtime_db
        self._lock = threading.RLock()
        # RAM state: {inverter_id: {"base_monthly": float, "last_snap_total": float, "current_delta": float, "E_monthly": float, "needs_init_anchor": bool, "init_daily_bonus": float, "month": (year, month), "last_snap_at": datetime|None, "last_seen_total": float|None}}
        self.energy_state: Dict[int, Dict] = {}
        self.seed_date: Dict[int, date] = {}

    def _query_month_delta_sum(self, inverter_id: int, target_date: date) -> float:
        """Tính tổng delta_E_monthly trong tháng của target_date từ RealtimeDB."""
        start_month = target_date.replace(day=1).isoformat()
        with self.realtime_db._connect() as conn:
            row = conn.execute("""
                SELECT SUM(delta_E_monthly) as total 
                FROM inverter_ac_realtime 
                WHERE inverter_id = ? AND created_at >= ?
            """, (inverter_id, start_month)).fetchone()
            return round(float(row["total"] or 0.0), 2)

    def seed_if_needed(self, inverter_id: int):
        """Nạp mốc thế năng từ RealtimeDB (Disk) vào RAM khi khởi động hoặc chuyển tháng."""
        today = date.today()
        current_ym = (today.year, today.month)

        with self._lock:
            if self.seed_date.get(inverter_id) == today:
                return

            # Nếu inverter đã có state trên RAM và vẫn trong cùng tháng: không nạp đè từ Disk
            # (tránh làm mất delta chưa persist hoặc tụt E_monthly lúc qua 00:00).
            if inverter_id in self.energy_state:
                state = self.energy_state[inverter_id]
                state_ym = state.get("month")
                if state_ym is None or state_ym == current_ym:
                    state["month"] = current_ym
                    self.seed_date[inverter_id] = today
                    return

                month_sum = self._query_month_delta_sum(inverter_id, today)
                state["base_monthly"] = month_sum
                state["month"] = current_ym
                state["E_monthly"] = round(month_sum + float(state.get("current_delta") or 0.0), 2)
                self.seed_date[inverter_id] = today
                logger.info(f"Energy month rollover for inv {inverter_id}: New Base={month_sum}")
                return

            # 1. Lấy snapshot cuối cùng trên Disk
            last_snap = self.realtime_db.get_latest_inverter_ac_realtime(inverter_id)

            # 2. Tính tổng delta trong tháng hiện tại từ Disk
            current_month_delta_sum = self._query_month_delta_sum(inverter_id, today)

            self.energy_state[inverter_id] = {
                "base_monthly": current_month_delta_sum,
                "last_snap_total": last_snap.E_total if last_snap else 0.0,
                "current_delta": 0.0,
                "E_monthly": current_month_delta_sum,
                "needs_init_anchor": (last_snap is None),
                "init_daily_bonus": 0.0,
                "month": current_ym,
                "last_snap_at": _parse_local_dt(getattr(last_snap, "created_at", None)) if last_snap else None,
                "last_seen_total": None,
            }
            self.seed_date[inverter_id] = today
            logger.info(
                f"Energy seeded for inv {inverter_id}: Base={current_month_delta_sum}, "
                f"LastSnap={last_snap.E_total if last_snap else 0}"
            )

    def reset_daily(self):
        """Xử lý chuyển ngày mới lúc 00:00 (chỉ reset base_monthly khi bước sang tháng mới)."""
        today = date.today()
        current_ym = (today.year, today.month)
        with self._lock:
            for inv_id, state in self.energy_state.items():
                state_ym = state.get("month")
                if state_ym is not None and state_ym != current_ym:
                    month_sum = self._query_month_delta_sum(inv_id, today)
                    state["base_monthly"] = month_sum
                    state["E_monthly"] = round(month_sum + float(state.get("current_delta") or 0.0), 2)
                    logger.info(f"Energy monthly reset for inv {inv_id}: New Base={month_sum}")
                state["month"] = current_ym
                self.seed_date[inv_id] = today

    def _compute_step(
        self,
        inverter_id: int,
        state: Dict[str, Any],
        current_e_total: Optional[float],
        current_e_daily: Optional[float] = None,
    ) -> tuple[float, float]:
        """Tính (delta, E_monthly) dựa trên mốc snapshot cuối của state (yêu cầu gọi dưới _lock)."""
        if current_e_total is None:
            delta = round(float(state.get("init_daily_bonus", 0.0) or 0.0), 2)
            return delta, round(float(state["base_monthly"]) + delta, 2)

        try:
            e_total_val = float(current_e_total)
        except (TypeError, ValueError):
            delta = round(float(state.get("init_daily_bonus", 0.0) or 0.0), 2)
            return delta, round(float(state["base_monthly"]) + delta, 2)

        if state.get("needs_init_anchor"):
            init_daily = 0.0
            if current_e_daily is not None:
                try:
                    init_daily = max(0.0, round(float(current_e_daily), 2))
                except (TypeError, ValueError):
                    init_daily = 0.0
            state["last_snap_total"] = e_total_val
            state["last_snap_at"] = datetime.now()
            state["init_daily_bonus"] = init_daily
            state["needs_init_anchor"] = False
            return init_daily, round(float(state["base_monthly"]) + init_daily, 2)

        last_snap = float(state.get("last_snap_total") or 0.0)
        if last_snap > 0 and (last_snap - e_total_val) > 50.0:
            logger.info(
                f"EnergyService: Re-anchoring last_snap_total for inv {inverter_id} "
                f"from {last_snap} to {e_total_val} (mode change / reset)."
            )
            state["last_snap_total"] = e_total_val
            state["last_snap_at"] = datetime.now()
            step_delta = 0.0
        else:
            step_delta = max(0.0, round(e_total_val - last_snap, 2))
            last_snap_at = state.get("last_snap_at")
            if last_snap_at is not None:
                elapsed_hours = max(0.0, (datetime.now() - last_snap_at).total_seconds() / 3600.0)
                max_allowed = max(100.0, round(elapsed_hours * 500.0, 2))
            else:
                max_allowed = 100.0

            if step_delta > max_allowed:
                logger.warning(
                    f"Abnormal large delta on inv {inverter_id}: {step_delta} "
                    f"(limit={max_allowed}). Capping."
                )
                step_delta = 0.0

        delta = round(float(state.get("init_daily_bonus", 0.0) or 0.0) + step_delta, 2)
        e_monthly = round(float(state["base_monthly"]) + delta, 2)
        return delta, e_monthly

    def calculate(self, inverter_id: int, current_e_total: float, current_e_daily: Optional[float] = None) -> dict:
        """
        Tính toán E_monthly dựa trên hiệu số Delta từ mốc Snapshot cuối.
        Nếu database chưa có lịch sử (lần chạy đầu tiên), khởi tạo E_monthly = E_daily.
        Chỉ thực hiện trên RAM.
        """
        with self._lock:
            self.seed_if_needed(inverter_id)
            state = self.energy_state[inverter_id]
            delta, e_monthly = self._compute_step(inverter_id, state, current_e_total, current_e_daily)
            if current_e_total is not None:
                try:
                    state["last_seen_total"] = float(current_e_total)
                except (TypeError, ValueError):
                    pass
            state["current_delta"] = delta
            state["E_monthly"] = e_monthly
            return dict(state)

    def prepare_snapshot(
        self,
        inverter_id: int,
        snap_e_total: Optional[float],
        snap_e_daily: Optional[float] = None,
    ) -> Dict[str, float]:
        """Tính giá trị delta_E_monthly và E_monthly nhất quán cho bản ghi sắp lưu xuống Disk."""
        with self._lock:
            self.seed_if_needed(inverter_id)
            state = self.energy_state[inverter_id]
            delta, e_monthly = self._compute_step(inverter_id, state, snap_e_total, snap_e_daily)
            return {
                "delta_E_monthly": delta,
                "E_monthly": e_monthly,
            }

    def get_fallback_monthly(
        self,
        inverter_id: int,
        snap_e_total: Optional[float],
        snap_e_daily: Optional[float],
        reference_dt: datetime,
    ) -> float:
        """Lấy E_monthly trong tháng cho inverter đang offline dựa trên trạng thái chuẩn của EnergyService."""
        today = date.today()
        if (reference_dt.year, reference_dt.month) != (today.year, today.month):
            return 0.0
        return self.prepare_snapshot(inverter_id, snap_e_total, snap_e_daily)["E_monthly"]

    def commit_snapshot(
        self,
        inverter_id: int,
        current_total: Optional[float],
        committed_delta: Optional[float] = None,
    ):
        """Chốt mốc tham chiếu mới sau khi ghi Disk thành công."""
        with self._lock:
            if inverter_id not in self.energy_state:
                return

            state = self.energy_state[inverter_id]
            delta_to_commit = (
                float(committed_delta)
                if committed_delta is not None
                else float(state.get("current_delta") or 0.0)
            )
            state["base_monthly"] = round(float(state["base_monthly"]) + delta_to_commit, 2)

            committed_total_val: Optional[float] = None
            if current_total is not None:
                try:
                    committed_total_val = float(current_total)
                    state["last_snap_total"] = committed_total_val
                except (TypeError, ValueError):
                    committed_total_val = None

            state["last_snap_at"] = datetime.now()
            state["init_daily_bonus"] = 0.0

            # Bảo toàn phần delta vừa phát sinh trong tích tắc đang ghi đĩa (nếu có)
            last_seen = state.get("last_seen_total")
            if last_seen is not None and committed_total_val is not None and last_seen > committed_total_val:
                rem_delta = max(0.0, round(float(last_seen) - committed_total_val, 2))
                state["current_delta"] = rem_delta
                state["E_monthly"] = round(float(state["base_monthly"]) + rem_delta, 2)
            else:
                state["current_delta"] = 0.0
                state["E_monthly"] = state["base_monthly"]

            logger.debug(f"Energy committed for inv {inverter_id}: New Base={state['base_monthly']}")
