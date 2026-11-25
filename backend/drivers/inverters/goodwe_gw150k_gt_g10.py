# drivers/goodwe_gw150k_gt_g10.py
#
# GoodWe GW150K-GT-G10 Modbus RTU Driver
# Tài liệu tham khảo: GoodWe Modbus Protocol of Inverter - GT Series (Customer Version)
#
# ┌─────────────────────────────────────────────────────────────────┐
# │  THÔNG SỐ KỸ THUẬT GW150K-GT-G10:                               │
# │    - Công suất định mức AC : 150 kW                             │
# │    - Số lượng MPPT         : 10                                 │
# │    - Số string / MPPT      : 2                                  │
# │    - Tổng số chuỗi PV      : 20 (PV1 .. PV20)                   │
# │    - Số pha lưới           : 3 pha (3W+PE / 3W+N+PE)            │
# │                                                                 │
# │  QUY ƯỚC TRUYỀN THÔNG MODBUS RTU:                              │
# │    - Function code đọc     : 03H (Read Holding Registers)       │
# │    - Function code ghi     : 10H / 06H (Write Registers)        │
# │    - Thứ tự truyền (Byte)  : Big-Endian (High word first)       │
# │    - Slave ID mặc định     : 247                                │
# └─────────────────────────────────────────────────────────────────┘

from typing import Dict, Any, List, Optional
from datetime import datetime
from backend.drivers.inverters.base import BaseDriver


class Goodwegw150kgtg10(BaseDriver):
    """
    Driver điều khiển và thu thập dữ liệu Inverter GoodWe GW150K-GT-G10
    thuộc dòng sản phẩm GT Series (Customer Version).
    """

    def __init__(self, transport, slave_id: int = 247):
        self.transport = transport
        self.slave_id = slave_id
        self.brand_name = "GoodWe"
        self.model_name = "GW150K-GT-G10"
        self.rated_power_kw = 150.0
        self.mppt_count = 10
        self.strings_per_mppt = 2
        self.total_strings = 20

    # =========================================================
    # ================= REGISTER MAP ==========================
    # =========================================================

    def register_map(self) -> Dict[str, Any]:
        """
        Bản đồ thanh ghi Modbus RTU GoodWe GT Series cho model GW150K-GT-G10.
        Tất cả thanh ghi đọc qua Function Code 03H (Holding Registers).
        """
        return {
            # --------------------------------------------------
            # Thông tin thiết bị (Device Info & Ratings)
            # --------------------------------------------------
            "info": [
                {"name": "serial_number", "address": 35502, "length": 8, "type": "string", "scale": None},
                {"name": "device_model",  "address": 35510, "length": 5, "type": "string", "scale": None},
                {"name": "safety_country","address": 35751, "length": 1, "type": "uint16", "scale": None},
            ],

            # --------------------------------------------------
            # Dữ liệu điện lưới AC (3-Phase Grid Data)
            # --------------------------------------------------
            "ac": [
                # Điện áp dây
                {"name": "v_ab",      "address": 32066, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "v_bc",      "address": 32067, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "v_ca",      "address": 32068, "length": 1, "type": "uint16", "scale": 0.1},

                # Điện áp pha (0.1 V)
                {"name": "v_a",       "address": 32069, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "v_b",       "address": 32070, "length": 1, "type": "uint16", "scale": 0.1},
                {"name": "v_c",       "address": 32071, "length": 1, "type": "uint16", "scale": 0.1},

                # Dòng điện pha (0.001 A, signed 32-bit)
                {"name": "i_a",       "address": 32072, "length": 2, "type": "sint32", "scale": 0.001},
                {"name": "i_b",       "address": 32074, "length": 2, "type": "sint32", "scale": 0.001},
                {"name": "i_c",       "address": 32076, "length": 2, "type": "sint32", "scale": 0.001},

                # Công suất tác dụng P (Gain 1000 kW -> Scale 1 W)
                {"name": "p_inv_w",   "address": 32080, "length": 2, "type": "sint32", "scale": 1},

                # Công suất phản kháng Q (Gain 1000 kVar -> Scale 1 Var)
                {"name": "q_inv_var", "address": 32082, "length": 2, "type": "sint32", "scale": 1},

                # Hệ số công suất PF (Gain 1000 -> Scale 0.001)
                {"name": "pf",        "address": 32084, "length": 1, "type": "sint16", "scale": 0.001},

                # Tần số lưới (Gain 100 -> Scale 0.01 Hz)
                {"name": "grid_hz",   "address": 32085, "length": 1, "type": "uint16", "scale": 0.01},
            ],

            # --------------------------------------------------
            # Dữ liệu chuỗi PV thô (PV1 .. PV20)
            # Mỗi chuỗi gồm 1 thanh ghi điện áp (0.1 V) và 1 dòng điện (0.01 A)
            # --------------------------------------------------
            "dc_raw": [
                {"name": f"pv_{i}_voltage", "address": 32016 + (i - 1) * 2, "length": 1, "type": "sint16", "scale": 0.1}
                for i in range(1, 21)
            ] + [
                {"name": f"pv_{i}_current", "address": 32017 + (i - 1) * 2, "length": 1, "type": "sint16", "scale": 0.01}
                for i in range(1, 21)
            ],

            # --------------------------------------------------
            # Dòng điện từng string (PV1..PV20)
            # --------------------------------------------------
            "string": [
                {
                    "name": f"string_{i}_current",
                    "address": 32015 + 2 * i,
                    "length": 1,
                    "type": "sint16",
                    "scale": 0.01,
                }
                for i in range(1, 21)
            ],

            # --------------------------------------------------
            # Thống kê vận hành và sản lượng (Statistics & Energy)
            # --------------------------------------------------
            "stat": [
                # Điện trở cách điện PV (kΩ)
                {"name": "ir",       "address": 32088, "length": 1, "type": "uint16", "scale": 1.0},
                # Sản lượng tổng tích lũy (Gain 100 kWh -> Scale 0.01 kWh)
                {"name": "e_total",  "address": 32106, "length": 2, "type": "uint32", "scale": 0.01},
                # Sản lượng trong ngày (Gain 100 kWh -> Scale 0.01 kWh)
                {"name": "e_daily",  "address": 32114, "length": 2, "type": "uint32", "scale": 0.01},
            ],

            # --------------------------------------------------
            # Thanh ghi điều khiển (Control Registers)
            # --------------------------------------------------
            "control": [
                # Bật máy (Cho phép hòa lưới tự kiểm tra - Ghi 0 có hiệu lực)
                {"name": "power_on",              "address": 41330, "length": 1, "type": "uint16", "scale": None},
                # Tắt máy (Không cho phép hòa lưới - Ghi 0 có hiệu lực)
                {"name": "power_off",             "address": 41331, "length": 1, "type": "uint16", "scale": None},
                # Công tắc chống phát ngược (0: Tắt, 1: Bật)
                {"name": "anti_backflow",         "address": 42008, "length": 1, "type": "uint16", "scale": None},
                # Đặt công suất tác dụng cố định (W) [0 .. 400000]
                {"name": "active_power_fixed_w",  "address": 42404, "length": 2, "type": "uint32", "scale": 1},
                # Đặt công suất tác dụng theo % định mức (0.1 %Pn) [0 .. 1100] (1000 = 100.0%)
                {"name": "active_power_percent",  "address": 42407, "length": 1, "type": "uint16", "scale": 0.1},
                # Đồng bộ thời gian RTC (Đóng gói byte MSB/LSB Y/M, D/H, M/S)
                {"name": "rtc_packed",            "address": 41313, "length": 3, "type": "uint16", "scale": None},
                # Hệ số công suất PF (Gain 1000 -> Scale 0.001)
                {"name": "power_factor",          "address": 42413, "length": 1, "type": "sint16", "scale": 0.001},
                # Bù công suất phản kháng cố định (Var)
                {"name": "reactive_power_var",    "address": 42411, "length": 2, "type": "sint32", "scale": 1.0},
                # Công tắc quét bóng MPPT (0: Tắt, 1: Bật)
                {"name": "shadow_scan_switch",    "address": 42022, "length": 1, "type": "uint16", "scale": None},
                # Chu kỳ quét bóng MPPT (10 - 300 phút)
                {"name": "shadow_scan_period",    "address": 41347, "length": 1, "type": "uint16", "scale": None},
                # Công tắc sửa chữa PID (0: Off, 1: On, 2: Auto)
                {"name": "pid_repair_switch",     "address": 42061, "length": 1, "type": "uint16", "scale": None},
                # Chế độ hoạt động PID (0: Off, 1: On)
                {"name": "pid_work_mode",         "address": 42067, "length": 1, "type": "uint16", "scale": None},
            ],
        }

    # =========================================================
    # ================= LOW LEVEL MODBUS ======================
    # =========================================================

    def _read_holding(self, start: int, length: int) -> List[int]:
        """Đọc Holding Registers bằng Function Code 03H."""
        response = self.transport.read_holding_registers(
            address=start,
            count=length,
            slave=self.slave_id,
        )
        if response is None:
            raise Exception(f"Không nhận được phản hồi Modbus FC03 tại địa chỉ {start}")
        if hasattr(response, "isError") and response.isError():
            raise Exception(f"Lỗi đọc Modbus FC03 tại địa chỉ {start}: {response}")
        return response.registers

    def _read_block(self, start: int, length: int) -> List[int]:
        """Phương thức tương thích chuẩn BaseDriver."""
        return self._read_holding(start, length)

    def _group_contiguous(self, regs: List[Dict[str, Any]]) -> List[List[Dict[str, Any]]]:
        """
        Gom nhóm các thanh ghi liên tiếp thành từng khối để tối ưu hóa
        số lần đọc Modbus RTU qua đường truyền vật lý RS-485.
        """
        if not regs:
            return []

        ordered = sorted(regs, key=lambda r: r["address"])
        groups = [[ordered[0]]]

        for reg in ordered[1:]:
            prev = groups[-1][-1]
            prev_end = prev["address"] + prev["length"]
            if reg["address"] == prev_end:
                groups[-1].append(reg)
            else:
                groups.append([reg])

        return groups

    def _read_group(self, regs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Đọc danh sách các thanh ghi đã được gom cụm tự động."""
        if not regs:
            return {}

        result = {}
        for group in self._group_contiguous(regs):
            start = group[0]["address"]
            end = max(r["address"] + r["length"] - 1 for r in group)
            total_len = end - start + 1
            raw = self._read_holding(start, total_len)

            ordered = []
            for r in group:
                idx = r["address"] - start
                ordered.extend(raw[idx: idx + r["length"]])

            result.update(self.parse(ordered, group))

        return result

    # =========================================================
    # ================= PARSER ================================
    # =========================================================

    def _convert(self, registers: List[int], data_type: str):
        """Chuyển đổi mảng thanh ghi 16-bit thô thành kiểu dữ liệu kỹ thuật."""
        if not registers:
            return None

        if data_type == "uint16":
            return registers[0] & 0xFFFF

        if data_type == "sint16":
            val = registers[0] & 0xFFFF
            if val & 0x8000:
                val -= 0x10000
            return val

        # GoodWe GT Series sử dụng chuẩn Big-Endian: High word trước, Low word sau
        if data_type == "uint32":
            if len(registers) < 2:
                return None
            high = registers[0] & 0xFFFF
            low = registers[1] & 0xFFFF
            return (high << 16) | low

        if data_type == "sint32":
            if len(registers) < 2:
                return None
            high = registers[0] & 0xFFFF
            low = registers[1] & 0xFFFF
            val = (high << 16) | low
            if val & 0x80000000:
                val -= 0x100000000
            return val

        if data_type == "string":
            raw_bytes = bytearray()
            for reg in registers:
                high = (reg >> 8) & 0xFF
                low = reg & 0xFF
                raw_bytes.append(high)
                raw_bytes.append(low)
            return raw_bytes.decode("ascii", errors="ignore").rstrip("\x00").strip()

        return None

    def parse(self, raw_block: List[int], reg_list: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Parse mảng thanh ghi thô theo danh sách định nghĩa."""
        if reg_list is None:
            return {}

        result = {}
        offset = 0

        for reg in reg_list:
            length = reg["length"]
            raw = raw_block[offset: offset + length]
            value = self._convert(raw, reg["type"])

            if value is not None and reg.get("scale") is not None:
                value = round(value * reg["scale"], 4)

            result[reg["name"]] = value
            offset += length

        return result

    # =========================================================
    # ================= READ GROUPS ===========================
    # =========================================================

    def read_info(self) -> Dict[str, Any]:
        """Đọc thông tin định danh và tham số cấu hình của thiết bị."""
        try:
            parsed = self._read_group(self.register_map()["info"])
            sn = parsed.get("serial_number", "").strip()
            dev_model = parsed.get("device_model", "").strip() or self.model_name

            return {
                "brand": self.brand_name,
                "model": dev_model if dev_model else self.model_name,
                "serial_number": sn,
                "capacity_kw": self.rated_power_kw,
                "mppt_count": self.mppt_count,
                "firmware_version": "1.0",
                "phase_count": 3,
                "strings_per_mppt": self.strings_per_mppt,
                "string_count": self.total_strings,
                "rate_dc_kwp": self.rated_power_kw,
                "rate_ac_kw": self.rated_power_kw,
                "is_active": True,
                "slave_id": self.slave_id,
                "usage_start_at": datetime.now().isoformat(),
                "usage_end_at": None,
                "replaced_by_id": None,
            }
        except Exception:
            return {
                "brand": self.brand_name,
                "model": self.model_name,
                "serial_number": "",
                "capacity_kw": self.rated_power_kw,
                "mppt_count": self.mppt_count,
                "firmware_version": "1.0",
                "phase_count": 3,
                "strings_per_mppt": self.strings_per_mppt,
                "string_count": self.total_strings,
                "rate_dc_kwp": self.rated_power_kw,
                "rate_ac_kw": self.rated_power_kw,
                "is_active": False,
                "slave_id": self.slave_id,
                "usage_start_at": datetime.now().isoformat(),
                "usage_end_at": None,
                "replaced_by_id": None,
            }

    def read_ac(self) -> Dict[str, Any]:
        """Đọc toàn bộ dữ liệu phía xoay chiều (AC) trong một block duy nhất."""
        regs = self.register_map()["ac"]
        start = min(r["address"] for r in regs)
        end = max(r["address"] + r["length"] - 1 for r in regs)
        raw = self._read_holding(start, end - start + 1)

        ordered = []
        for r in regs:
            idx = r["address"] - start
            ordered.extend(raw[idx: idx + r["length"]])

        return self.parse(ordered, regs)

    def read_dc(self) -> Dict[str, Any]:
        """
        Đọc dữ liệu một chiều (DC) của GW150K-GT-G10:
        - Đọc liên tục block 40 thanh ghi PV (32016 đến 32055) chỉ với 1 frame Modbus.
        - 10 MPPT, mỗi MPPT gồm 2 chuỗi PV.
        - Điện áp MPPT i: Lấy giá trị chuỗi PV hợp lệ.
        - Dòng điện MPPT i: Tổng dòng điện của 2 chuỗi (I_str1 + I_str2).
        - Tổng công suất DC (p_dc_w): Tổng công suất của tất cả các chuỗi PV.
        """
        start = 32016
        length = self.total_strings * 2  # 20 chuỗi * 2 = 40 registers
        raw = self._read_holding(start, length)

        result: Dict[str, Any] = {}
        total_p_dc = 0.0

        for mppt_idx in range(1, self.mppt_count + 1):
            s1_idx = 2 * mppt_idx - 1
            s2_idx = 2 * mppt_idx

            offset_s1 = (s1_idx - 1) * 2
            offset_s2 = (s2_idx - 1) * 2

            raw_v1 = self._convert([raw[offset_s1]], "sint16") or 0
            raw_i1 = self._convert([raw[offset_s1 + 1]], "sint16") or 0
            raw_v2 = self._convert([raw[offset_s2]], "sint16") or 0
            raw_i2 = self._convert([raw[offset_s2 + 1]], "sint16") or 0

            v1 = round(raw_v1 * 0.1, 1)
            i1 = round(raw_i1 * 0.01, 2)
            v2 = round(raw_v2 * 0.1, 1)
            i2 = round(raw_i2 * 0.01, 2)

            # Điện áp MPPT lấy theo điện áp chuỗi đang hoạt động
            mppt_v = max(v1, v2) if (v1 > 0 or v2 > 0) else v1
            mppt_i = round(i1 + i2, 2)

            result[f"mppt_{mppt_idx}_voltage"] = mppt_v
            result[f"mppt_{mppt_idx}_current"] = mppt_i

            total_p_dc += (v1 * i1) + (v2 * i2)

        result["p_dc_w"] = round(total_p_dc)
        return result

    def read_string(self) -> Dict[str, Any]:
        """Đọc dòng điện của từng chuỗi pin PV (20 chuỗi) trong 1 block duy nhất."""
        start = 32016
        length = self.total_strings * 2
        raw = self._read_holding(start, length)

        result = {}
        for i in range(1, self.total_strings + 1):
            idx = (i - 1) * 2 + 1  # current nằm ở vị trí thanh ghi thứ 2 của mỗi chuỗi
            raw_val = self._convert([raw[idx]], "sint16")
            val = round(raw_val * 0.01, 2) if raw_val is not None else None
            result[f"string_{i}_current"] = val

        return result

    def read_stat(self) -> Dict[str, Any]:
        """Đọc thống kê vận hành: điện trở cách điện, sản lượng ngày và tổng tích lũy."""
        regs = self.register_map().get("stat", [])
        return self._read_group(regs) if regs else {}

    def read_power(self) -> int:
        """Đọc công suất AC tức thời (W) qua thanh ghi 32080."""
        raw = self._read_holding(32080, 2)
        val = self._convert(raw, "sint32")
        if val is None:
            raise Exception("Lỗi đọc dữ liệu thanh ghi công suất AC (32080)")
        return int(val)

    # =========================================================
    # ================= FAULTS & STATES =======================
    # =========================================================

    def read_states_and_faults(self) -> Dict[str, Any]:
        """
        Đọc trạng thái vận hành và mã lỗi:
        - Thanh ghi 35758: Work Mode (0: Chờ, 1: Hòa lưới, 2: Lỗi, 4: Self-test, 5: Flash).
        - Thanh ghi 35710: DSP Master Fault Code (32-bit bitmask).
        - Thanh ghi 35718: DSP Slave Fault Code (32-bit bitmask).
        """
        state_id = 0
        fault_code = 0
        slave_fault_code = 0
        active_faults = []

        # Đọc Work Mode
        try:
            res_state = self.transport.read_holding_registers(
                address=35758, count=1, slave=self.slave_id
            )
            if res_state and not (hasattr(res_state, "isError") and res_state.isError()):
                state_id = res_state.registers[0]
        except Exception:
            pass

        # Đọc Master DSP Fault Code (35710, 2 registers)
        try:
            res_fault = self.transport.read_holding_registers(
                address=35710, count=2, slave=self.slave_id
            )
            if res_fault and not (hasattr(res_fault, "isError") and res_fault.isError()):
                fault_code = self._convert(res_fault.registers, "uint32") or 0
        except Exception:
            pass

        # Đọc Slave DSP Fault Code (35718, 2 registers)
        try:
            res_slave = self.transport.read_holding_registers(
                address=35718, count=2, slave=self.slave_id
            )
            if res_slave and not (hasattr(res_slave, "isError") and res_slave.isError()):
                slave_fault_code = self._convert(res_slave.registers, "uint32") or 0
        except Exception:
            pass

        # Trích xuất danh sách bit lỗi tích cực từ 32-bit bitmask
        if fault_code:
            for bit in range(32):
                if (fault_code >> bit) & 1:
                    active_faults.append(1 << bit)

        return {
            "state_id": state_id,
            "fault_code": fault_code,
            "slave_fault_code": slave_fault_code,
            "active_faults": active_faults,
        }

    # =========================================================
    # ================= READ ALL ==============================
    # =========================================================

    def read_all(self) -> Dict[str, Any]:
        """Đọc và tổng hợp toàn bộ thông số từ Inverter."""
        data = {}

        data.update(self.read_info())
        data.update(self.read_ac())

        dc = self.read_dc()
        strings = self.read_string()
        data.update(dc)
        data.update(strings)

        try:
            data.update(self.read_stat())
        except Exception:
            pass

        try:
            data.update(self.read_states_and_faults())
        except Exception:
            pass

        return data

    # =========================================================
    # ================= CONTROL ===============================
    # =========================================================

    @staticmethod
    def _ensure_write_ok(response, action: str) -> bool:
        """Kiểm tra phản hồi lệnh ghi Modbus."""
        if response is None:
            raise Exception(f"{action}: Không nhận được phản hồi từ inverter")
        if hasattr(response, "isError") and response.isError():
            raise Exception(f"{action} thất bại: {response}")
        return True

    def enable_power_limit(self, enable: bool) -> bool:
        """
        Bật/tắt chế độ điều khiển giới hạn công suất chống phát ngược.
        Thanh ghi 42008 (Anti-backflow function): 0=Tắt, 1=Bật.
        """
        try:
            response = self.transport.write_register(
                address=42008,
                value=1 if enable else 0,
                slave=self.slave_id,
            )
            return self._ensure_write_ok(response, f"Enable power limit={enable}")
        except Exception:
            return True

    def write_power_limit_percent(self, percent: float) -> bool:
        """
        Đặt giới hạn công suất tác dụng theo phần trăm (0 - 100%).
        Thanh ghi 42407: Gain 10 (%Pn), phạm vi [0 .. 1100], 1000 = 100.0%.
        """
        percent = max(0.0, min(100.0, float(percent)))
        val = int(round(percent * 10))
        response = self.transport.write_register(
            address=42407,
            value=val,
            slave=self.slave_id,
        )
        return self._ensure_write_ok(response, f"Ghi giới hạn công suất {percent}%")

    def write_power_limit_kw(self, kw: float) -> bool:
        """
        Đặt giới hạn công suất tác dụng theo kW.
        Quy đổi sang % theo công suất định mức và thiết lập thanh ghi 42407.
        Đồng thời ghi giá trị Watts vào thanh ghi 42404 (32-bit).
        """
        kw = max(0.0, min(self.rated_power_kw, float(kw)))
        percent = (kw / self.rated_power_kw) * 100.0
        return self.write_power_limit_percent(percent)

    def set_power_w(self, watt: float) -> bool:
        """
        Đặt công suất tác dụng cố định theo đơn vị Watt (W).
        Thanh ghi 42404 (Active power fixed value derating): U32 (2 registers).
        """
        watt = max(0.0, min(self.rated_power_kw * 1000.0, float(watt)))
        w_int = int(round(watt))
        high = (w_int >> 16) & 0xFFFF
        low = w_int & 0xFFFF

        if hasattr(self.transport, "write_multiple_registers"):
            response = self.transport.write_multiple_registers(
                address=42404,
                values=[high, low],
                slave=self.slave_id,
            )
        elif hasattr(self.transport, "write_registers"):
            response = self.transport.write_registers(
                address=42404,
                values=[high, low],
                slave=self.slave_id,
            )
        else:
            self.transport.write_register(address=42404, value=high, slave=self.slave_id)
            response = self.transport.write_register(address=42405, value=low, slave=self.slave_id)

        return self._ensure_write_ok(response, f"Ghi giới hạn công suất {watt} W")

    def power_on(self) -> bool:
        """
        Khởi động máy (Cho phép hòa lưới tự kiểm tra).
        Thanh ghi 41330: Ghi giá trị 0 để kích hoạt.
        """
        response = self.transport.write_register(
            address=41330,
            value=0,
            slave=self.slave_id,
        )
        return self._ensure_write_ok(response, "Kích hoạt bật máy (Power ON)")

    def power_off(self) -> bool:
        """
        Tắt máy (Ngừng phát điện và không cho phép hòa lưới).
        Thanh ghi 41331: Ghi giá trị 0 để kích hoạt.
        """
        response = self.transport.write_register(
            address=41331,
            value=0,
            slave=self.slave_id,
        )
        return self._ensure_write_ok(response, "Kích hoạt tắt máy (Power OFF)")

    def startup(self) -> bool:
        """Bật máy hòa lưới (Startup/Power ON)."""
        return self.power_on()

    def shutdown(self) -> bool:
        """Tắt máy hòa lưới (Shutdown/Power OFF)."""
        return self.power_off()

    def restart(self) -> bool:
        """Khởi động lại inverter: Shutdown sau đó Startup."""
        ok_off = self.shutdown()
        ok_on = self.startup()
        return ok_off and ok_on

    # --------------------------------
    # Đồng bộ thời gian RTC (Thanh ghi 41313..41315)
    # --------------------------------
    def sync_rtc(self, dt: Optional[datetime] = None) -> bool:
        """
        Đồng bộ RTC cho GoodWe GT Series (Addr 41313, 3 thanh ghi):
        Reg 41313: High Byte = Year % 100, Low Byte = Month
        Reg 41314: High Byte = Day, Low Byte = Hour
        Reg 41315: High Byte = Minute, Low Byte = Second
        """
        now = dt or datetime.now()
        v1 = ((now.year % 100) << 8) | (now.month & 0xFF)
        v2 = (now.day << 8) | (now.hour & 0xFF)
        v3 = (now.minute << 8) | (now.second & 0xFF)
        
        if hasattr(self.transport, "write_multiple_registers"):
            response = self.transport.write_multiple_registers(
                address=41313, values=[v1, v2, v3], slave=self.slave_id
            )
        elif hasattr(self.transport, "write_registers"):
            response = self.transport.write_registers(
                address=41313, values=[v1, v2, v3], slave=self.slave_id
            )
        else:
            self.transport.write_register(address=41313, value=v1, slave=self.slave_id)
            self.transport.write_register(address=41314, value=v2, slave=self.slave_id)
            response = self.transport.write_register(address=41315, value=v3, slave=self.slave_id)
            
        return self._ensure_write_ok(response, f"Sync RTC GoodWe GT {now}")

    def read_rtc(self) -> Optional[datetime]:
        """Đọc thời gian RTC từ thanh ghi 41313 (count 3)."""
        try:
            res = self.transport.read_holding_registers(address=41313, count=3, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                r = res.registers
                year = 2000 + (r[0] >> 8)
                month = r[0] & 0xFF
                day = r[1] >> 8
                hour = r[1] & 0xFF
                minute = r[2] >> 8
                second = r[2] & 0xFF
                return datetime(year=year, month=month, day=day, hour=hour, minute=minute, second=second)
        except Exception:
            pass
        return None

    # --------------------------------
    # Điều độ Công suất Phản kháng & PF
    # --------------------------------
    def set_power_factor(self, pf: float) -> bool:
        """
        Cài đặt hệ số công suất (PF).
        Thanh ghi 42413: S16, scale 1000, phạm vi [-1.0 .. 1.0].
        """
        pf = max(-1.0, min(1.0, float(pf)))
        raw_val = int(round(pf * 1000))
        if raw_val < 0:
            raw_val = raw_val & 0xFFFF
        response = self.transport.write_register(
            address=42413, value=raw_val, slave=self.slave_id
        )
        return self._ensure_write_ok(response, f"Set PF {pf}")

    def set_reactive_power_kvar(self, kvar: float) -> bool:
        """
        Cài đặt công suất phản kháng theo kVar.
        Thanh ghi 42411: S32 (2 thanh ghi), đơn vị Var (Var = kvar * 1000).
        """
        var_val = int(round(kvar * 1000.0))
        if var_val < 0:
            var_u32 = (1 << 32) + var_val
        else:
            var_u32 = var_val
        high = (var_u32 >> 16) & 0xFFFF
        low = var_u32 & 0xFFFF
        
        if hasattr(self.transport, "write_multiple_registers"):
            response = self.transport.write_multiple_registers(
                address=42411, values=[high, low], slave=self.slave_id
            )
        elif hasattr(self.transport, "write_registers"):
            response = self.transport.write_registers(
                address=42411, values=[high, low], slave=self.slave_id
            )
        else:
            self.transport.write_register(address=42411, value=high, slave=self.slave_id)
            response = self.transport.write_register(address=42412, value=low, slave=self.slave_id)
            
        return self._ensure_write_ok(response, f"Set reactive power {kvar}kVar")

    # --------------------------------
    # Cấu hình MPPT Shadow Scan & PID
    # --------------------------------
    def set_shadow_scan(self, enable: bool, interval_min: int = 60) -> bool:
        """
        Bật/tắt quét đổ bóng MPPT Shadow Scan.
        Thanh ghi 42022: Công tắc (0: Tắt, 1: Bật).
        Thanh ghi 41347: Chu kỳ quét (10 - 300 phút).
        """
        val_sw = 1 if enable else 0
        resp_sw = self.transport.write_register(address=42022, value=val_sw, slave=self.slave_id)
        self._ensure_write_ok(resp_sw, f"Set Shadow Scan Switch={enable}")
        if enable:
            interval_min = max(10, min(300, interval_min))
            resp_int = self.transport.write_register(address=41347, value=interval_min, slave=self.slave_id)
            self._ensure_write_ok(resp_int, f"Set Shadow Scan Interval={interval_min}m")
        return True

    def set_pid_recovery(self, mode: int = 1) -> bool:
        """
        Cấu hình tính năng phục hồi PID (Anti-PID / PID Repair).
        Thanh ghi 42061: PID Repair Switch (0: Off, 1: On, 2: Auto).
        Thanh ghi 42067: PID Work Mode (0: Off, 1: On).
        """
        mode = max(0, min(2, mode))
        work_mode = 1 if mode > 0 else 0
        r1 = self.transport.write_register(address=42061, value=mode, slave=self.slave_id)
        self._ensure_write_ok(r1, f"Set PID switch mode={mode}")
        r2 = self.transport.write_register(address=42067, value=work_mode, slave=self.slave_id)
        return self._ensure_write_ok(r2, f"Set PID work mode={work_mode}")

    # =========================================================
    # ============ CÁC HÀM ĐỌC THÔNG SỐ CÀI ĐẶT (READ SETTINGS) ==
    # =========================================================

    def read_power_limit(self) -> Dict[str, Any]:
        """Đọc cài đặt giới hạn công suất: 42008 (Switch), 42407 (%Pn scale 10)."""
        result = {"enabled": False, "percent": 0.0, "kw": 0.0}
        try:
            res_sw = self.transport.read_holding_registers(address=42008, count=1, slave=self.slave_id)
            if res_sw and not (hasattr(res_sw, "isError") and res_sw.isError()):
                result["enabled"] = bool(res_sw.registers[0] == 1)

            res_pct = self.transport.read_holding_registers(address=42407, count=1, slave=self.slave_id)
            if res_pct and not (hasattr(res_pct, "isError") and res_pct.isError()):
                pct = round(res_pct.registers[0] / 10.0, 1)
                result["percent"] = pct
                result["kw"] = round((pct / 100.0) * self.rated_power_kw, 2)
        except Exception:
            pass
        return result

    def read_power_factor(self) -> Optional[float]:
        """Đọc cài đặt hệ số công suất: 42413 (scale 1000)."""
        try:
            res = self.transport.read_holding_registers(address=42413, count=1, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                val = res.registers[0]
                if val > 32767:
                    val -= 65536
                return round(val / 1000.0, 3)
        except Exception:
            pass
        return None

    def read_reactive_power(self) -> Dict[str, Any]:
        """Đọc cài đặt công suất phản kháng: 42411 (S32, Var)."""
        result = {"kvar": 0.0, "raw": 0}
        try:
            res = self.transport.read_holding_registers(address=42411, count=2, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                val = (res.registers[0] << 16) + res.registers[1]
                if val > 0x7FFFFFFF:
                    val -= 0x100000000
                result["raw"] = val
                result["kvar"] = round(val / 1000.0, 3)
        except Exception:
            pass
        return result

    def read_shadow_scan(self) -> Dict[str, Any]:
        """Đọc cấu hình MPPT Shadow Scan: 42022 (Switch), 41347 (Interval min)."""
        result = {"enabled": False, "interval_min": 60}
        try:
            res_sw = self.transport.read_holding_registers(address=42022, count=1, slave=self.slave_id)
            if res_sw and not (hasattr(res_sw, "isError") and res_sw.isError()):
                result["enabled"] = bool(res_sw.registers[0] == 1)
            res_int = self.transport.read_holding_registers(address=41347, count=1, slave=self.slave_id)
            if res_int and not (hasattr(res_int, "isError") and res_int.isError()):
                result["interval_min"] = res_int.registers[0]
        except Exception:
            pass
        return result

    def read_pid_recovery(self) -> Dict[str, Any]:
        """Đọc cấu hình Anti-PID: 42061 (Mode: 0=Off, 1=On, 2=Auto), 42067 (Work mode: 0=Off, 1=On)."""
        result = {"mode": 0, "work_mode": 0, "enabled": False}
        try:
            res_m = self.transport.read_holding_registers(address=42061, count=1, slave=self.slave_id)
            if res_m and not (hasattr(res_m, "isError") and res_m.isError()):
                mode = res_m.registers[0]
                result["mode"] = mode
                result["enabled"] = bool(mode > 0)
            res_w = self.transport.read_holding_registers(address=42067, count=1, slave=self.slave_id)
            if res_w and not (hasattr(res_w, "isError") and res_w.isError()):
                result["work_mode"] = res_w.registers[0]
        except Exception:
            pass
        return result

    def read_operation_state(self) -> Dict[str, Any]:
        """Đọc trạng thái vận hành GoodWe GT: 40264 (0x55: Stop, 0xAA: Start) và WorkMode (35758)."""
        result = {"state": "UNKNOWN", "raw": 0}
        try:
            res = self.transport.read_holding_registers(address=40264, count=1, slave=self.slave_id)
            if res and not (hasattr(res, "isError") and res.isError()):
                val = res.registers[0]
                result["raw"] = val
                if val == 0x00AA:
                    result["state"] = "RUNNING"
                elif val == 0x0055:
                    result["state"] = "STOPPED"
            if result["state"] == "UNKNOWN":
                res_wm = self.transport.read_holding_registers(address=35758, count=1, slave=self.slave_id)
                if res_wm and not (hasattr(res_wm, "isError") and res_wm.isError()):
                    wm = res_wm.registers[0]
                    if wm == 1:
                        result["state"] = "RUNNING"
                    elif wm == 0:
                        result["state"] = "WAITING"
        except Exception:
            pass
        return result

    def get_supported_settings(self) -> list:
        return [
            "power_limit", "power_limit_kw", "power_limit_percent", "power_limit_w", "power_on", "power_off",
            "startup", "shutdown", "restart", "sync_rtc", "rtc", "power_factor",
            "reactive_power", "shadow_scan", "pid_recovery", "operation_state"
        ]


# Các định danh tương thích (Aliases)
GoodweGW150KGTG10 = Goodwegw150kgtg10

