from typing import List, Optional
import logging
import time

import requests

from backend.core.settings import API_BASE_URL
from backend.db_manager.realtime import RealtimeDB
from backend.models.schedule import ControlScheduleCreate, ControlScheduleUpdate, ControlScheduleResponse
from backend.services.auth_service import AuthService


logger = logging.getLogger(__name__)


class ScheduleService:
    def __init__(self, db: RealtimeDB, metadata_db):
        self.db = db
        self.metadata_db = metadata_db
        self.auth = AuthService(metadata_db)
        self.fetch_retry_count = 5
        self.fetch_retry_delay_sec = 0.5
        # Bộ nhớ đệm RAM cho danh sách schedules để tránh đọc thẻ SD liên tục mỗi giây
        self._cache_all_schedules: Optional[List[ControlScheduleResponse]] = None
        self._cache_all_schedules_time: float = 0.0
        self._cache_ttl_sec: float = 5.0

    def _remote_schedule_url(self, schedule_id: int) -> str:
        base = API_BASE_URL.rstrip("/")
        # Fix: sử dụng gạch ngang (-) thay vì gạch dưới (_) theo yêu cầu server
        return f"{base}/api/control-schedules/{schedule_id}"

    def _short_body(self, value, limit: int = 500) -> str:
        text = value if isinstance(value, str) else str(value)
        return text if len(text) <= limit else text[:limit] + "...<truncated>"

    def _resolve_account_id_from_project_ref(self, project_ref: Optional[int]) -> Optional[int]:
        if not project_ref:
            return None

        proj = self.metadata_db.get_project(project_ref)
        if proj and proj.server_account_id:
            return proj.server_account_id

        projects = self.metadata_db.get_projects()
        proj = next((p for p in projects if p.server_id == project_ref), None)
        if proj and proj.server_account_id:
            logger.info(
                "[ScheduleService] Resolved project_ref=%s via server_id -> local project_id=%s for auth",
                project_ref,
                proj.id,
            )
            return proj.server_account_id

        return None

    def _get_headers(self, project_id: Optional[int] = None, schedule_id: Optional[int] = None, project_server_id: Optional[int] = None) -> Optional[dict]:
        account_id = None
        if project_id:
            account_id = self._resolve_account_id_from_project_ref(project_id)
        elif project_server_id:
            account_id = self._resolve_account_id_from_project_ref(project_server_id)
        elif schedule_id:
            sched = self.db.get_schedule(schedule_id)
            if sched and sched.project_id:
                account_id = self._resolve_account_id_from_project_ref(sched.project_id)

        # Fallback to default account (1) if not found, but ideally it should be explicit
        if not account_id:
            logger.warning(
                "[ScheduleService] Could not resolve server account for project_id=%s schedule_id=%s project_server_id=%s. Falling back to account_id=1",
                project_id,
                schedule_id,
                project_server_id,
            )
            
        token = self.auth.get_access_token(account_id)
        if not token:
            logger.error(f"[ScheduleService] Cannot call server schedule API for account {account_id} because auth token is unavailable.")
            return None
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    def _build_local_schedule(self, remote_schedule: dict) -> ControlScheduleCreate:
        maxp_kw = remote_schedule.get("maxp_kw")
        limit_watts = remote_schedule.get("limit_watts")
        if limit_watts is None and maxp_kw is not None:
            limit_watts = float(maxp_kw) * 1000.0

        limit_percent = remote_schedule.get("limit_percent")
        if limit_percent is None:
            limit_percent = remote_schedule.get("percent")

        # GROUP scope: lấy mảng inverter_ids và inverter_indices từ server response
        inverter_ids_raw = remote_schedule.get("inverter_ids")       # Đã là list từ JSON server
        inverter_indices_raw = remote_schedule.get("inverter_indices")  # Đã là list từ JSON server

        return ControlScheduleCreate(
            id=remote_schedule.get("id"),
            project_id=remote_schedule.get("project_id"),
            project_name=remote_schedule.get("project_name"),
            scope=remote_schedule.get("scope"),
            mode=remote_schedule.get("mode"),
            start_at=remote_schedule.get("start_at"),
            end_at=remote_schedule.get("end_at"),
            status=remote_schedule.get("status", "SCHEDULED"),
            inverter_id=remote_schedule.get("inverter_id"),
            serial_number=remote_schedule.get("serial_number"),
            inverter_ids=inverter_ids_raw if isinstance(inverter_ids_raw, list) else None,
            inverter_indices=inverter_indices_raw if isinstance(inverter_indices_raw, list) else None,
            limit_watts=limit_watts,
            limit_percent=limit_percent,
            hours=remote_schedule.get("hours"),
            day=remote_schedule.get("day"),
            created_at=remote_schedule.get("created_at"),
            updated_at=remote_schedule.get("updated_at"),
        )

    def invalidate_cache(self):
        self._cache_all_schedules = None
        self._cache_all_schedules_time = 0.0

    def get_active_schedules(self, use_cache: bool = True) -> List[ControlScheduleResponse]:
        """Chỉ lấy các schedule 'còn hạn' để lưu trên RAM cache (TTL 5s):
        - Đang chờ chạy (SCHEDULED) hoặc đang chạy (RUNNING) hoặc vừa dừng (STOPPED)
        - HOẶC thời gian kết thúc end_at thuộc ngày hôm nay trở đi.
        """
        now = time.time()
        if use_cache and self._cache_all_schedules is not None and (now - self._cache_all_schedules_time) < self._cache_ttl_sec:
            return self._cache_all_schedules
        schedules = self.db.get_active_schedules()
        self._cache_all_schedules = schedules
        self._cache_all_schedules_time = now
        return schedules

    def get_all(self, use_cache: bool = True, only_active: bool = True) -> List[ControlScheduleResponse]:
        """Mặc định chỉ lấy các schedule còn hạn để tiết kiệm RAM. Truyền only_active=False nếu cần lấy toàn bộ lịch sử."""
        if only_active:
            return self.get_active_schedules(use_cache=use_cache)
        return self.db.get_all_schedules()

    def get(self, schedule_id: int) -> Optional[ControlScheduleResponse]:
        return self.db.get_schedule(schedule_id)

    def push_status_to_outbox(self, schedule_id: int, status: str, fields: Optional[dict] = None):
        """Đẩy bản tin trạng thái lịch vào uploader_outbox để đảm bảo gửi bù khi mất mạng / mất điện."""
        try:
            sched = self.get(schedule_id)
            if not sched:
                logger.warning(f"[ScheduleService] Cannot push outbox: schedule {schedule_id} not found")
                return
            project_id = sched.project_id
            proj = self.metadata_db.get_project(project_id) if project_id else None
            server_id = getattr(proj, "server_id", None) or project_id

            data = {
                "schedule_id": schedule_id,
                "status": status,
            }
            if fields:
                data["fields"] = fields

            self.db.post_to_outbox(
                project_id=project_id,
                server_id=server_id,
                data=data,
                data_type="Schedule_Status"
            )
            logger.info(f"[ScheduleService] Queued Schedule_Status in outbox for schedule {schedule_id} -> {status}")
        except Exception as e:
            logger.error(f"[ScheduleService] Failed to push schedule status to outbox: {e}")

    def create(self, data: ControlScheduleCreate) -> ControlScheduleResponse:
        logger.info(f"[ScheduleService] Creating schedule: {data}")
        res = self.db.upsert_schedule(data, schedule_id=data.id)
        self.invalidate_cache()
        return res

    def update(self, schedule_id: int, data: ControlScheduleUpdate):
        logger.info(f"[ScheduleService] Updating schedule {schedule_id}")
        self.db.patch_schedule(schedule_id, data)
        self.invalidate_cache()

    def update_status(self, schedule_id: int, status: str, sync_remote: bool = False):
        logger.info(f"[ScheduleService] Updating status of schedule {schedule_id} to {status}")
        self.db.patch_schedule(schedule_id, ControlScheduleUpdate(status=status))
        self.invalidate_cache()
        if sync_remote:
            # 1. Đưa vào outbox để đảm bảo gửi bù khi mất mạng / cúp điện
            self.push_status_to_outbox(schedule_id, status)
            # 2. Thử gửi ngay lập tức qua fast-path (nếu có mạng thì đồng bộ tức thì)
            try:
                self.patch_remote_status(schedule_id, status)
            except Exception as e:
                logger.warning(f"[ScheduleService] Direct patch remote status failed: {e}. Will be retried by uploader.")

    def delete(self, schedule_id: int):
        logger.info(f"[ScheduleService] Deleting schedule {schedule_id}")
        self.db.delete_schedule(schedule_id)
        self.invalidate_cache()

    def recover_on_startup(self):
        """Khôi phục trạng thái khi khởi động lại sau cúp điện hoặc restart container:
        - Nạp các lịch còn hạn lên RAM
        - Phát hiện các lịch bị gián đoạn (RUNNING hoặc SCHEDULED nhưng đã quá hạn end_at) để chốt trạng thái COMPLETED
        """
        logger.info("[ScheduleService] Checking for interrupted/expired schedules on startup...")
        try:
            expired = self.db.get_unreconciled_expired_schedules()
            for s in expired:
                logger.warning(
                    f"[ScheduleService] Recovering interrupted schedule {s.id} (status={s.status}, end_at={s.end_at}) -> marking COMPLETED"
                )
                self.update_status(s.id, "COMPLETED", sync_remote=True)
            self.invalidate_cache()
            active = self.get_active_schedules(use_cache=False)
            logger.info(f"[ScheduleService] Startup recovery completed. {len(active)} active schedules loaded into RAM.")
        except Exception as e:
            logger.error(f"[ScheduleService] Startup recovery error: {e}", exc_info=True)

    def reconcile_end_of_day(self):
        """Đối soát cuối ngày (chạy định kỳ lúc 23:50 đêm):
        - Quét các schedule đã quá hạn nhưng chưa đồng bộ trạng thái cuối
        - Kiểm tra trạng thái trên Server và chốt dứt điểm
        - Làm sạch RAM cache
        """
        logger.info("[ScheduleService] Running end-of-day schedule reconciliation...")
        try:
            unreconciled = self.db.get_unreconciled_expired_schedules()
            for s in unreconciled:
                logger.info(f"[ScheduleService] Reconciling expired schedule {s.id}...")
                remote = self.fetch_remote_schedule(s.id)
                if remote:
                    remote_status = remote.get("status")
                    if remote_status in ("COMPLETED", "STOPPED", "FAILED", "CANCELLED"):
                        self.db.patch_schedule(s.id, ControlScheduleUpdate(status=remote_status))
                        continue
                # Nếu remote chưa đổi hoặc không liên lạc được -> chốt COMPLETED và xếp hàng gửi bù vào outbox
                self.update_status(s.id, "COMPLETED", sync_remote=True)
            self.invalidate_cache()
            logger.info("[ScheduleService] End-of-day reconciliation completed.")
        except Exception as e:
            logger.error(f"[ScheduleService] End-of-day reconciliation error: {e}", exc_info=True)

    def fetch_remote_schedule(self, schedule_id: int, project_server_id: Optional[int] = None) -> Optional[dict]:
        headers = self._get_headers(schedule_id=schedule_id, project_server_id=project_server_id)
        if not headers:
            return None

        url = self._remote_schedule_url(schedule_id)
        for attempt in range(1, self.fetch_retry_count + 1):
            logger.info("[ScheduleService] GET %s attempt=%s/%s", url, attempt, self.fetch_retry_count)
            try:
                response = requests.get(url, headers=headers, timeout=10)
                logger.info(
                    "[ScheduleService] GET %s -> status=%s body=%s",
                    url,
                    response.status_code,
                    self._short_body(response.text),
                )
                if response.status_code == 200:
                    return response.json()

                is_retryable_404 = response.status_code == 404 and attempt < self.fetch_retry_count
                if is_retryable_404:
                    logger.warning(
                        "[ScheduleService] Remote schedule %s not visible yet. Retrying in %.1fs...",
                        schedule_id,
                        self.fetch_retry_delay_sec,
                    )
                    time.sleep(self.fetch_retry_delay_sec)
                    continue

                logger.error(
                    "[ScheduleService] Fetch remote schedule %s failed (status=%s): %s",
                    schedule_id,
                    response.status_code,
                    response.text,
                )
                return None
            except Exception as e:
                if attempt < self.fetch_retry_count:
                    logger.warning(
                        "[ScheduleService] Fetch remote schedule %s attempt %s error: %s. Retrying in %.1fs...",
                        schedule_id,
                        attempt,
                        e,
                        self.fetch_retry_delay_sec,
                    )
                    time.sleep(self.fetch_retry_delay_sec)
                    continue
                logger.error(f"[ScheduleService] Fetch remote schedule {schedule_id} error: {e}")
                return None

    def sync_schedule_from_server(self, schedule_id: int, project_server_id: Optional[int] = None) -> Optional[ControlScheduleResponse]:
        remote_schedule = self.fetch_remote_schedule(schedule_id, project_server_id=project_server_id)
        if not remote_schedule:
            return None

        if remote_schedule.get("scope") == "INVERTER" and not remote_schedule.get("serial_number"):
            logger.error(
                "[ScheduleService] Remote inverter schedule %s has no serial_number; control will be rejected.",
                schedule_id,
            )

        # Cảnh báo nếu GROUP scope mà thiếu inverter_ids
        if remote_schedule.get("scope") == "GROUP":
            inv_ids = remote_schedule.get("inverter_ids")
            if not inv_ids:
                logger.warning(
                    "[ScheduleService] GROUP scope schedule %s has no inverter_ids; "
                    "control will be rejected by ControlService.",
                    schedule_id,
                )
            else:
                logger.info(
                    "[ScheduleService] GROUP scope schedule %s: inverter_ids=%s",
                    schedule_id, inv_ids,
                )

        local_schedule = self._build_local_schedule(remote_schedule)
        logger.info(f"[ScheduleService] Synced schedule {schedule_id} from server")
        return self.create(local_schedule)

    def patch_remote_status(self, schedule_id: int, status: str) -> bool:
        headers = self._get_headers(schedule_id=schedule_id)
        if not headers:
            return False

        url = self._remote_schedule_url(schedule_id)
        payload = {"status": status}
        logger.info("[ScheduleService] PATCH %s payload=%s", url, payload)
        try:
            response = requests.patch(url, json=payload, headers=headers, timeout=10)
            logger.info(
                "[ScheduleService] PATCH %s -> status=%s body=%s",
                url,
                response.status_code,
                self._short_body(response.text),
            )
            if response.status_code not in (200, 201):
                logger.error(
                    "[ScheduleService] Patch remote schedule %s -> %s failed (status=%s): %s",
                    schedule_id,
                    status,
                    response.status_code,
                    response.text,
                )
                return False
            logger.info(f"[ScheduleService] Patched remote schedule {schedule_id} -> {status}")
            return True
        except Exception as e:
            logger.error(f"[ScheduleService] Patch remote schedule {schedule_id} -> {status} error: {e}")
            return False

    def patch_remote_fields(self, schedule_id: int, payload: dict) -> bool:
        # 1. Đưa vào outbox để đảm bảo gửi bù nếu mất mạng / mất điện
        status_val = payload.get("status") or "STOPPED"
        self.push_status_to_outbox(schedule_id, status_val, fields=payload)

        headers = self._get_headers(schedule_id=schedule_id)
        if not headers:
            return False

        url = self._remote_schedule_url(schedule_id)
        logger.info("[ScheduleService] PATCH fields %s payload=%s", url, payload)
        try:
            response = requests.patch(url, json=payload, headers=headers, timeout=10)
            logger.info(
                "[ScheduleService] PATCH fields %s -> status=%s body=%s",
                url,
                response.status_code,
                self._short_body(response.text),
            )
            if response.status_code not in (200, 201):
                logger.error(
                    "[ScheduleService] Patch remote schedule fields %s failed (status=%s): %s",
                    response.status_code,
                    response.text,
                    schedule_id,
                )
                return False
            logger.info(f"[ScheduleService] Patched remote schedule fields {schedule_id} successfully")
            return True
        except Exception as e:
            logger.error(f"[ScheduleService] Patch remote schedule fields {schedule_id} error: {e}")
            return False

    def has_active_p_schedule(self, project_id: int) -> bool:
        """Kiểm tra xem có lệnh điều khiển P (MAXP/PERCENT) nào đang active cho project không.
        
        Dùng bởi ZeroExportService để nhường quyền điều khiển cho Server/MQTT.
        ZeroExport sẽ tự resume khi không còn lệnh nào active.
        
        Args:
            project_id: ID project local (không phải server_id)
            
        Returns:
            True nếu có ít nhất 1 schedule P đang ở trạng thái EXECUTING/APPLIED/ACTIVE,
            False nếu không có lệnh nào đang chạy.
        """
        from datetime import datetime, timezone

        try:
            schedules = self.get_all()
            now_str = datetime.now(timezone.utc).isoformat()
            now = datetime.now(timezone.utc)

            for s in schedules:
                # Lọc theo project_id (local hoặc server_id)
                if s.project_id != project_id:
                    # Thử so với server_id
                    proj = self.metadata_db.get_project(project_id)
                    if not proj or s.project_id != proj.server_id:
                        continue

                # Chỉ quan tâm lệnh P
                if s.mode not in ("MAXP", "PERCENT", "LIMIT_PERCENT"):
                    continue

                # Kiểm tra trạng thái
                active_statuses = {"EXECUTING", "APPLIED", "ACTIVE", "RUNNING"}
                if s.status and s.status.upper() in active_statuses:
                    logger.debug(
                        "[ScheduleService] has_active_p_schedule: project=%s found active schedule id=%s mode=%s status=%s",
                        project_id, s.id, s.mode, s.status,
                    )
                    return True

                # Kiểm tra theo thời gian (status=SCHEDULED nhưng đang trong khoảng thời gian)
                if s.status and s.status.upper() == "SCHEDULED" and s.start_at and s.end_at:
                    try:
                        start = datetime.fromisoformat(s.start_at.replace("Z", "+00:00"))
                        end = datetime.fromisoformat(s.end_at.replace("Z", "+00:00"))
                        if start <= now <= end:
                            logger.debug(
                                "[ScheduleService] has_active_p_schedule: project=%s schedule id=%s is time-active (%s to %s)",
                                project_id, s.id, s.start_at, s.end_at,
                            )
                            return True
                    except Exception:
                        pass

            return False

        except Exception as e:
            logger.error("[ScheduleService] has_active_p_schedule error for project %s: %s", project_id, e)
            return False  # An toàn: nếu lỗi, cho ZE chạy bình thường

