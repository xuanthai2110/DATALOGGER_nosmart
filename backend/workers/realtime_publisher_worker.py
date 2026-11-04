import time
import logging
import threading
from typing import Optional

from backend.db_manager import CacheDB, RealtimeDB
from backend.services.project_service import ProjectService
from backend.services.telemetry_service import TelemetryService
from backend.communication.mqtt_subscriber import MqttSubscriber

logger = logging.getLogger(__name__)


class RealtimePublisherWorker(threading.Thread):
    """
    Worker độc lập phụ trách gửi dữ liệu telemetry realtime lên MQTT Broker đúng chu kỳ (mặc định 10.0s).
    Worker này hoàn toàn tách rời khỏi chu kỳ quét Modbus (PollingWorker) để đảm bảo:
    - Khi đường truyền RS485 bị bận/xung đột multi-master, phía Client/Web vẫn nhận được bản tin định kỳ 10s đều đặn từ CacheDB.
    - Không làm nghẽn hoặc làm giật cục giao diện người dùng.
    """

    def __init__(
        self,
        project_svc: ProjectService,
        cache_db: CacheDB,
        realtime_db: RealtimeDB,
        mqtt_sub: Optional[MqttSubscriber] = None,
        interval: float = 10.0,
    ):
        super().__init__()
        self.project_svc = project_svc
        self.cache_db = cache_db
        self.realtime_db = realtime_db
        self.mqtt_sub = mqtt_sub
        self.interval = interval
        self.telemetry = TelemetryService(realtime_db)
        self.daemon = True
        self._stop_event = threading.Event()

    def stop(self):
        self._stop_event.set()

    def run(self):
        logger.info(f"RealtimePublisherWorker started (Interval: {self.interval}s)")
        while not self._stop_event.is_set():
            t0 = time.time()
            try:
                self._publish_cycle()
            except Exception as e:
                logger.error(f"RealtimePublisherWorker error in cycle: {e}", exc_info=True)

            elapsed = time.time() - t0
            sleep_time = max(0.1, self.interval - elapsed)
            time.sleep(sleep_time)

    def _publish_cycle(self):
        if not self.mqtt_sub:
            return

        projects = self.project_svc.get_projects()
        for project in projects:
            server_id = getattr(project, "server_id", None)
            if not server_id:
                continue

            # Lấy danh sách client_ids đang active từ mqtt_sub
            client_ids = []
            if hasattr(self.mqtt_sub, "realtime_clients"):
                matched_key = None
                for k in self.mqtt_sub.realtime_clients.keys():
                    if str(k) == str(server_id):
                        matched_key = k
                        break
                if matched_key is not None:
                    client_ids = list(self.mqtt_sub.realtime_clients[matched_key])

            db_mode = getattr(project, "telemetry_mode", "Realtime")

            # Bỏ qua nếu cấu hình Periodic/Offline và không có client nào đang mở xem
            if db_mode in ("Periodic", "Offline") and not client_ids:
                continue

            invs = self.project_svc.get_inverters_by_project(project.id)
            active_invs = [inv for inv in invs if getattr(inv, "is_active", True)]
            if not active_invs:
                continue

            tel_version = getattr(project, "telemetry_version", "v1") or "v1"
            payload_list = self.telemetry.build_payload_from_cache(
                project.id, server_id, active_invs, self.cache_db,
                telemetry_version=tel_version
            )
            if not payload_list:
                continue

            payload = payload_list[0]

            # 1. Gửi Broadcast khi dự án ở chế độ Realtime
            if db_mode == "Realtime":
                broadcast_topic = f"telemetry/realtime/{server_id}"
                self.mqtt_sub.publish(broadcast_topic, payload)

            # 2. Gửi đích danh tới từng client_id đang mở xem
            for cid in client_ids:
                targeted_topic = f"telemetry/realtime/{server_id}/{cid}"
                self.mqtt_sub.publish(targeted_topic, payload)

