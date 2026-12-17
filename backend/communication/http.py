import json
import logging
import socket
import threading
import urllib.request
from contextlib import contextmanager
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class _HttpArbiter:
    """Lightweight lock-based arbiter matching ModbusTransport.arbiter.operation()."""

    def __init__(self) -> None:
        self._lock = threading.Lock()

    @contextmanager
    def operation(self, mode: str = "polling"):
        with self._lock:
            yield


class HTTPTransport:
    """Generic HTTP transport for communicating with devices over local HTTP APIs."""

    def __init__(self, host: str, port: int = 80, timeout: float = 3.0) -> None:
        self.host = (host or "").strip()
        self.port = int(port or 80)
        self.timeout = float(timeout or 3.0)
        self.base_url = f"http://{self.host}:{self.port}"
        self.arbiter = _HttpArbiter()
        self._connected = False

    def connect(self) -> bool:
        """Verify TCP reachability to host:port."""
        if not self.host:
            self._connected = False
            return False
        try:
            with socket.create_connection((self.host, self.port), timeout=self.timeout):
                pass
            self._connected = True
            return True
        except Exception as e:
            logger.warning(f"[HTTP] Cannot connect to {self.host}:{self.port}: {e}")
            self._connected = False
            return False

    def close(self) -> None:
        self._connected = False

    def get_json(self, path: str, headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """Perform HTTP GET on base_url + path and parse JSON response."""
        url = f"{self.base_url}/{path.lstrip('/')}"
        req_headers = {"Accept": "application/json"}
        if headers:
            req_headers.update(headers)
        req = urllib.request.Request(url, headers=req_headers, method="GET")
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def post_json(
        self, path: str, body: Dict[str, Any], headers: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Perform HTTP POST with JSON payload on base_url + path and parse JSON response."""
        url = f"{self.base_url}/{path.lstrip('/')}"
        req_headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if headers:
            req_headers.update(headers)
        data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=req_headers, method="POST")
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
