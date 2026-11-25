import time
import logging
import threading
from datetime import datetime

from backend.services.schedule_service import ScheduleService
from backend.services.control_service import ControlService


logger = logging.getLogger(__name__)


class ScheduleWorker(threading.Thread):
    def __init__(self, schedule_service: ScheduleService, control_service: ControlService, modbus_server=None, interval: float = 1.0):
        super().__init__()
        self.schedule_service = schedule_service
        self.control_service = control_service
        self.modbus_server = modbus_server  # ModbusServerService hoặc None
        self.interval = interval
        self.daemon = True
        self._stop_event = threading.Event()
        self._last_reconciled_date = None

    def stop(self):
        self._stop_event.set()

    @staticmethod
    def _parse_iso(dt_str: str) -> datetime:
        if dt_str.endswith("Z"):
            dt_str = dt_str[:-1] + "+00:00"
        return datetime.fromisoformat(dt_str)

    def run(self):
        logger.info(f"Schedule Worker started (Interval: {self.interval}s)")

        # 1. Khôi phục trạng thái khi khởi động (Self-Healing sau cúp điện)
        try:
            self.schedule_service.recover_on_startup()
        except Exception as e:
            logger.error(f"[ScheduleWorker] Startup recovery failed: {e}", exc_info=True)

        while not self._stop_event.is_set():
            t0 = time.time()
            try:
                now = datetime.now()

                # 2. Đối soát cuối ngày lúc 23:50 đêm (chạy 1 lần/ngày)
                today_str = now.strftime("%Y-%m-%d")
                if now.hour == 23 and now.minute >= 50 and self._last_reconciled_date != today_str:
                    try:
                        self.schedule_service.reconcile_end_of_day()
                        self._last_reconciled_date = today_str
                    except Exception as rec_err:
                        logger.error(f"[ScheduleWorker] End-of-day reconciliation error: {rec_err}")

                schedules = self.schedule_service.get_all()

                for s in schedules:
                    try:
                        start_time = self._parse_iso(s.start_at)
                        end_time = self._parse_iso(s.end_at)

                        if start_time.tzinfo and not now.tzinfo:
                            now = now.astimezone(start_time.tzinfo)
                        elif not start_time.tzinfo and now.tzinfo:
                            start_time = start_time.replace(tzinfo=now.tzinfo)
                            end_time = end_time.replace(tzinfo=now.tzinfo)

                        if start_time <= now <= end_time:
                            if s.status == "SCHEDULED":
                                # --- Kiểm tra ưu tiên EVN (Granular P/Q) ---
                                if self.modbus_server and self._is_evn_blocking(s):
                                    logger.warning(
                                        "[ScheduleWorker] EVN is controlling. Rejecting Cloud schedule %s (mode=%s)",
                                        s.id, s.mode,
                                    )
                                    self.schedule_service.update_status(s.id, "FAILED", sync_remote=True)
                                    continue

                                success = self.control_service.apply(s)
                                if success:
                                    self.schedule_service.update_status(s.id, "RUNNING", sync_remote=True)
                                else:
                                    self.schedule_service.update_status(s.id, "FAILED", sync_remote=True)
                            elif s.status == "STOPPED":
                                logger.info("[ScheduleWorker] Schedule %s is STOPPED. Resetting limits and updating end_at.", s.id)
                                self.control_service.reset(s)
                                now_iso = datetime.now().astimezone().isoformat()
                                # Cập nhật end_at lên server
                                self.schedule_service.patch_remote_fields(s.id, {"end_at": now_iso})
                                # Cập nhật end_at ở local, giữ nguyên status STOPPED
                                from backend.models.schedule import ControlScheduleUpdate
                                self.schedule_service.update(s.id, ControlScheduleUpdate(end_at=now_iso))
                        elif now > end_time:
                            if s.status == "RUNNING":
                                success = self.control_service.reset(s)
                                if success:
                                    self.schedule_service.update_status(s.id, "COMPLETED", sync_remote=True)
                                else:
                                    self.schedule_service.update_status(s.id, "FAILED", sync_remote=True)

                    except Exception as e:
                        logger.error(f"Error processing schedule {s.id}: {e}")

            except Exception as e:
                logger.error(f"Error in Schedule Worker cycle: {e}")

            elapsed = time.time() - t0
            sleep_time = max(0.1, self.interval - elapsed)
            time.sleep(sleep_time)

    def _is_evn_blocking(self, schedule) -> bool:
        """
        Kiểm tra EVN có đang chặn schedule này không (Granular P/Q).
        
        - Schedule P (MAXP, LIMIT_PERCENT) → blocked nếu EVN đang giữ P
        - Schedule Q → blocked nếu EVN đang giữ Q
        - Nếu EVN chỉ giữ P → Cloud Q vẫn OK, và ngược lại
        """
        if not self.modbus_server:
            return False

        for slave_id in self.modbus_server.get_all_slave_ids():
            mode = getattr(schedule, "mode", "")
            if mode in ("MAXP", "PERCENT"):
                if self.modbus_server.is_evn_controlling_p(slave_id):
                    return True
            # Mở rộng cho Q schedule modes (nếu có)
            # elif mode in ("Q_PERCENT", "Q_KVAR"):
            #     if self.modbus_server.is_evn_controlling_q(slave_id):
            #         return True

        return False
