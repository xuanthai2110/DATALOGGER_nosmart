from datetime import datetime
from typing import Any, Dict, List, Optional

from backend.drivers.inverters.base import BaseDriver


class Foxessr110g2(BaseDriver):
    """Driver for FoxESS R110-G2 via Smart WiLAN internal SunSpec HTTP API."""

    def __init__(self, transport, slave_id: int = 1):
        self.transport = transport
        self.slave_id = int(slave_id or 1)
        self._rated_kw: Optional[float] = None

    @staticmethod
    def _s16(val: int) -> int:
        return val - 65536 if val >= 32768 else val

    @staticmethod
    def _u32(hi: int, lo: int) -> int:
        return (hi << 16) | lo

    @staticmethod
    def _to_str(regs: List[int]) -> str:
        buf = bytearray()
        for r in regs:
            buf.extend([(r >> 8) & 0xFF, r & 0xFF])
        return buf.decode("ascii", errors="ignore").rstrip("\x00").strip()

    @staticmethod
    def _decode_tbl_hex(tbl_hex: str) -> List[int]:
        """Decode concatenated Modbus-RTU response hex frames into 16-bit registers."""
        raw = bytes.fromhex((tbl_hex or "").strip())
        regs: List[int] = []
        i = 0
        while i + 3 <= len(raw):
            byte_cnt = raw[i + 2]
            frame_end = i + 3 + byte_cnt
            if frame_end > len(raw):
                break
            frame = raw[i + 3 : frame_end]
            for j in range(0, len(frame) - (len(frame) % 2), 2):
                regs.append(int.from_bytes(frame[j : j + 2], "big"))
            i = frame_end + 2  # skip CRC16
        return regs

    def _read_sunspec_block(self, block_id: int) -> List[int]:
        payload = self.transport.get_json(f"/api/v1/sunspec/data?addr={self.slave_id}&id={int(block_id)}")
        if payload.get("errno") != 0:
            raise RuntimeError(f"FoxESS SunSpec API error (id={block_id}): {payload}")
        tbl = payload.get("data", {}).get("tbl", "")
        return self._decode_tbl_hex(tbl)

    def register_map(self) -> Dict[str, Any]:
        return {
            "info": [
                {"name": "manufacturer", "sunspec_id": 1, "offset": 4, "length": 16, "type": "string"},
                {"name": "model", "sunspec_id": 1, "offset": 20, "length": 16, "type": "string"},
                {"name": "firmware_version", "sunspec_id": 1, "offset": 44, "length": 8, "type": "string"},
                {"name": "serial_number", "sunspec_id": 1, "offset": 52, "length": 16, "type": "string"},
                {"name": "rated_power", "sunspec_id": 702, "offset": 2, "length": 1, "type": "uint16", "scale": 0.1},
            ],
            "ac": [
                {"name": "p_inv_w", "sunspec_id": 701, "offset": 8, "type": "sint16", "sf_offset": 31},
                {"name": "q_inv_var", "sunspec_id": 701, "offset": 10, "type": "sint16", "sf_offset": 31},
                {"name": "pf", "sunspec_id": 701, "offset": 11, "type": "sint16", "sf_offset": 32},
                {"name": "grid_hz", "sunspec_id": 701, "offset": 13, "type": "uint16", "scale": 0.01},
                {"name": "e_total", "sunspec_id": 701, "offset": 16, "length": 2, "type": "uint32", "scale": 0.1},
            ],
            "dc_and_strings": [
                {"name": "strings_1_20", "sunspec_id": 65000, "offset": 26, "length": 40},
                {"name": "temp_c", "sunspec_id": 65000, "offset": 130, "scale": 0.01},
            ],
        }

    def parse(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse a dict of {sunspec_id: List[int]} blocks into telemetry fields."""
        result: Dict[str, Any] = {}
        if 1 in raw_data:
            result.update(self._parse_info_blocks(raw_data[1], raw_data.get(702)))
        if 701 in raw_data:
            result.update(self._parse_701(raw_data[701]))
        if 65000 in raw_data:
            result.update(self._parse_65000(raw_data[65000]))
        return result

    def _parse_info_blocks(
        self, r1: List[int], r702: Optional[List[int]] = None
    ) -> Dict[str, Any]:
        model = self._to_str(r1[20:36]) if len(r1) >= 36 else "R110-G2"
        version = self._to_str(r1[44:52]) if len(r1) >= 52 else "1.0"
        serial = self._to_str(r1[52:68]) if len(r1) >= 68 else ""

        rated_kw = 110.0
        if r702 and len(r702) > 2 and r702[2] not in (0, 0xFFFF):
            rated_kw = round(r702[2] / 10.0, 2)
        self._rated_kw = rated_kw

        return {
            "brand": "FoxESS",
            "model": model or "R110-G2",
            "serial_number": serial,
            "capacity_kw": rated_kw,
            "mppt_count": 10,
            "firmware_version": version or "1.0",
            "phase_count": 3,
            "strings_per_mppt": 2,
            "string_count": 20,
            "rate_dc_kwp": rated_kw,
            "rate_ac_kw": rated_kw,
            "is_active": bool(serial),
            "slave_id": self.slave_id,
            "usage_start_at": datetime.now().isoformat(),
            "usage_end_at": None,
            "replaced_by_id": None,
        }

    def _parse_701(self, r701: List[int]) -> Dict[str, Any]:
        if len(r701) < 28:
            return {}
        w_sf = self._s16(r701[31]) if len(r701) > 31 and r701[31] != 0xFFFF else 2
        pf_sf = self._s16(r701[32]) if len(r701) > 32 and r701[32] != 0xFFFF else -3
        w_scale = 10.0 ** w_sf
        pf_scale = 10.0 ** pf_sf
        return {
            "state_id": r701[3],
            "inv_state": r701[4],
            "fault_code": 0,
            "p_inv_w": round(self._s16(r701[8]) * w_scale, 1),
            "q_inv_var": round(self._s16(r701[10]) * w_scale, 1),
            "grid_hz": round(r701[13] / 100.0, 2),
            "e_total": round(self._u32(r701[16], r701[17]) / 10.0, 2),
            "pf": round(self._s16(r701[11]) * pf_scale, 3),
            "i_a": round(r701[19] / 10.0, 2),
            "v_ab": round(r701[20] / 10.0, 1),
            "v_a": round(r701[21] / 10.0, 1),
            "i_b": round(r701[22] / 10.0, 2),
            "v_bc": round(r701[23] / 10.0, 1),
            "v_b": round(r701[24] / 10.0, 1),
            "i_c": round(r701[25] / 10.0, 2),
            "v_ca": round(r701[26] / 10.0, 1),
            "v_c": round(r701[27] / 10.0, 1),
        }

    def _parse_65000(self, r65000: List[int]) -> Dict[str, Any]:
        if len(r65000) < 66:
            return {}
        data: Dict[str, Any] = {}
        p_dc_w = 0.0
        string_voltages: List[float] = []
        string_currents: List[float] = []

        for idx in range(20):
            v = round(r65000[26 + idx * 2] / 10.0, 1)
            c = round(self._s16(r65000[27 + idx * 2]) / 100.0, 2)
            string_voltages.append(v)
            string_currents.append(c)
            data[f"string_{idx + 1}_voltage"] = v
            data[f"string_{idx + 1}_current"] = c
            p_dc_w += v * c

        for mppt_idx in range(10):
            s1 = mppt_idx * 2
            s2 = s1 + 1
            data[f"mppt_{mppt_idx + 1}_voltage"] = max(string_voltages[s1], string_voltages[s2])
            data[f"mppt_{mppt_idx + 1}_current"] = round(string_currents[s1] + string_currents[s2], 2)

        data["p_dc_w"] = round(p_dc_w, 1)

        if len(r65000) > 118:
            p_65000 = float(self._u32(r65000[117], r65000[118]))
            if p_65000 > 0:
                data["p_inv_w_65000"] = p_65000

        if len(r65000) > 135:
            raw_t = r65000[130]
            if 0 < raw_t < 15000:
                data["temp_c"] = round(raw_t / 100.0, 1)
            else:
                data["temp_c"] = float(self._s16(r65000[135]))

        return data

    def read_info(self) -> Dict[str, Any]:
        try:
            r1 = self._read_sunspec_block(1)
            r702 = None
            try:
                r702 = self._read_sunspec_block(702)
            except Exception:
                pass
            return self._parse_info_blocks(r1, r702)
        except Exception:
            return {
                "brand": "FoxESS",
                "model": "R110-G2",
                "serial_number": "",
                "capacity_kw": 110.0,
                "mppt_count": 10,
                "firmware_version": "1.0",
                "phase_count": 3,
                "strings_per_mppt": 2,
                "string_count": 20,
                "rate_dc_kwp": 110.0,
                "rate_ac_kw": 110.0,
                "is_active": False,
                "slave_id": self.slave_id,
                "usage_start_at": datetime.now().isoformat(),
                "usage_end_at": None,
                "replaced_by_id": None,
            }

    def read_ac(self) -> Dict[str, Any]:
        r701 = self._read_sunspec_block(701)
        return self._parse_701(r701)

    def read_dc(self) -> Dict[str, Any]:
        r65000 = self._read_sunspec_block(65000)
        parsed = self._parse_65000(r65000)
        return {k: v for k, v in parsed.items() if k == "p_dc_w" or k.startswith("mppt_") or k == "temp_c"}

    def read_string(self) -> Dict[str, Any]:
        r65000 = self._read_sunspec_block(65000)
        parsed = self._parse_65000(r65000)
        return {k: v for k, v in parsed.items() if k.startswith("string_")}

    def read_states_and_faults(self) -> Dict[str, Any]:
        r701 = self._read_sunspec_block(701)
        return {
            "state_id": r701[3] if len(r701) > 3 else 0,
            "fault_code": 0,
        }

    def read_all(self) -> Dict[str, Any]:
        data: Dict[str, Any] = {}
        data.update(self.read_info())
        data.update(self.read_ac())
        r65000 = self._read_sunspec_block(65000)
        parsed_65000 = self._parse_65000(r65000)
        p_65000 = parsed_65000.pop("p_inv_w_65000", None)
        if p_65000 is not None:
            p_701 = float(data.get("p_inv_w", 0.0) or 0.0)
            if p_701 == 0.0 or abs(p_65000 - p_701) <= 1500.0:
                data["p_inv_w"] = p_65000
        data.update(parsed_65000)
        return data

    @staticmethod
    def _crc16_modbus(data: bytes) -> bytes:
        crc = 0xFFFF
        for b in data:
            crc ^= b
            for _ in range(8):
                crc = (crc >> 1) ^ 0xA001 if (crc & 1) else (crc >> 1)
        return crc.to_bytes(2, "little")

    def _write_704_controls(
        self, enable: Optional[bool] = None, percent: Optional[float] = None
    ) -> bool:
        r704 = self._read_sunspec_block(704)
        if len(r704) < 15:
            raise RuntimeError(f"Invalid SunSpec 704 response length: {len(r704)}")

        regs = list(r704[2:15])  # 13 registers starting at 0x9D6A (40298)
        if enable is not None:
            regs[1] = 1 if enable else 0  # r704[3]: Limit Max Power Pct Enable
        if percent is not None:
            clamped = max(0.0, min(100.0, float(percent)))
            regs[2] = int(round(clamped * 10))  # r704[4]: Limit Max Power Pct Setpoint (0.1%)

        frame = (
            bytes([self.slave_id, 0x10])
            + (0x9D6A).to_bytes(2, "big")
            + len(regs).to_bytes(2, "big")
            + bytes([len(regs) * 2])
            + b"".join((int(v) & 0xFFFF).to_bytes(2, "big") for v in regs)
        )
        cmd_hex = (frame + self._crc16_modbus(frame)).hex()
        resp = self.transport.post_json("/api/v1/sunspec/modbus_rw", {"cmd": cmd_hex})
        if resp.get("errno") != 0:
            raise RuntimeError(f"FoxESS modbus_rw failed: {resp}")
        return True

    def enable_power_limit(self, enable: bool) -> bool:
        return self._write_704_controls(enable=enable)

    def write_power_limit_kw(self, kw: float) -> bool:
        rated_kw = self._rated_kw
        if not rated_kw:
            try:
                r702 = self._read_sunspec_block(702)
                if len(r702) > 2 and r702[2] not in (0, 0xFFFF):
                    rated_kw = round(r702[2] / 10.0, 2)
                    self._rated_kw = rated_kw
            except Exception:
                pass
        rated_kw = rated_kw or 110.0
        percent = (float(kw) / rated_kw) * 100.0
        return self.write_power_limit_percent(percent)

    def write_power_limit_percent(self, percent: float) -> bool:
        return self._write_704_controls(enable=True, percent=percent)


FoxessR110G2 = Foxessr110g2
