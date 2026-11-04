from dataclasses import dataclass
from typing import Optional

# =========================
# PROJECT REALTIME
# =========================
@dataclass
class ProjectRealtimeCreate:
    project_id: int
    Temp_C: Optional[float] = None
    P_ac: Optional[float] = None
    P_dc: Optional[float] = None
    E_daily: Optional[float] = None
    E_monthly: Optional[float] = None
    delta_E_monthly: Optional[float] = None
    E_total: Optional[float] = None
    severity: str = "STABLE"
    created_at: str = ""


@dataclass
class ProjectRealtimeResponse:
    id: int
    project_id: int
    Temp_C: Optional[float] = None
    P_ac: Optional[float] = None
    P_dc: Optional[float] = None
    E_daily: Optional[float] = None
    E_monthly: Optional[float] = None
    delta_E_monthly: Optional[float] = None
    E_total: Optional[float] = None
    severity: str = "STABLE"
    created_at: str = ""

# =========================
# INVERTER AC REALTIME
# =========================
@dataclass
class InverterACRealtimeCreate:
    project_id: int
    inverter_id: int
    IR: Optional[float] = None
    Temp_C: Optional[float] = None
    P_ac: Optional[float] = None
    Q_ac: Optional[float] = None
    V_a: Optional[float] = None
    V_b: Optional[float] = None
    V_c: Optional[float] = None
    I_a: Optional[float] = None
    I_b: Optional[float] = None
    I_c: Optional[float] = None
    PF: Optional[float] = None
    H: Optional[float] = None
    E_daily: Optional[float] = None
    delta_E_monthly: Optional[float] = None
    E_monthly: Optional[float] = None
    E_total: Optional[float] = None
    created_at: Optional[str] = None

@dataclass
class InverterACRealtimeResponse:
    id: int
    project_id: int
    inverter_id: int
    IR: Optional[float] = None
    Temp_C: Optional[float] = None
    P_ac: Optional[float] = None
    Q_ac: Optional[float] = None
    V_a: Optional[float] = None
    V_b: Optional[float] = None
    V_c: Optional[float] = None
    I_a: Optional[float] = None
    I_b: Optional[float] = None
    I_c: Optional[float] = None
    PF: Optional[float] = None
    H: Optional[float] = None
    E_daily: Optional[float] = None
    delta_E_monthly: Optional[float] = None
    E_monthly: Optional[float] = None
    E_total: Optional[float] = None
    created_at: Optional[str] = None    

# =========================
# INVERTER ERRORS
# =========================
@dataclass
class InverterErrorCreate:
    project_id: int
    inverter_id: int
    fault_code: int
    fault_description: str
    repair_instruction: str
    severity: str
    created_at: Optional[str] = None

@dataclass
class InverterErrorResponse:
    id: int
    project_id: int
    inverter_id: int
    fault_code: int
    fault_description: str
    repair_instruction: str
    severity: str
    created_at: Optional[str] = None

# =========================
# MPPT REALTIME
# =========================
@dataclass
class mpptRealtimeCreate:
    project_id: int
    inverter_id: int
    mppt_index: int
    string_on_mppt: Optional[int] = None
    V_mppt: Optional[float] = None
    I_mppt: Optional[float] = None
    P_mppt: Optional[float] = None
    Max_I: Optional[float] = None
    Max_P: Optional[float] = None
    Max_V: Optional[float] = None
    created_at: Optional[str] = None

@dataclass
class mpptRealtimeResponse:
    id: int
    project_id: int
    inverter_id: int
    mppt_index: int
    string_on_mppt: Optional[int] = None
    V_mppt: Optional[float] = None
    I_mppt: Optional[float] = None
    P_mppt: Optional[float] = None
    Max_I: Optional[float] = None
    Max_P: Optional[float] = None
    Max_V: Optional[float] = None
    created_at: Optional[str] = None

# =========================
# STRING REALTIME
# =========================
@dataclass
class stringRealtimeCreate:
    project_id: int
    inverter_id: int
    mppt_id: int
    string_id: int
    I_string: Optional[float] = None
    max_I: Optional[float] = None
    created_at: Optional[str] = None

@dataclass
class stringRealtimeResponse:
    id: int
    project_id: int
    inverter_id: int
    mppt_id: int
    string_id: int
    I_string: Optional[float] = None
    max_I: Optional[float] = None
    created_at: Optional[str] = None


# =========================
# GRID REALTIME
# =========================
@dataclass
class GridRealtimeCreate:
    project_id: int
    e_import_daily: Optional[float] = None
    e_export_daily: Optional[float] = None
    e_import_total: Optional[float] = None
    e_export_total: Optional[float] = None
    u_a: Optional[float] = None
    u_b: Optional[float] = None
    u_c: Optional[float] = None
    i_a: Optional[float] = None
    i_b: Optional[float] = None
    i_c: Optional[float] = None
    p_a: Optional[float] = None
    p_b: Optional[float] = None
    p_c: Optional[float] = None
    p_grid_total: Optional[float] = None
    p_ac_grid_total: Optional[float] = None
    q_grid_total: Optional[float] = None
    s_grid_total: Optional[float] = None
    pf: Optional[float] = None
    f: Optional[float] = None
    created_at: Optional[str] = None

@dataclass
class GridRealtimeResponse:
    id: int
    project_id: int
    e_import_daily: Optional[float] = None
    e_export_daily: Optional[float] = None
    e_import_total: Optional[float] = None
    e_export_total: Optional[float] = None
    u_a: Optional[float] = None
    u_b: Optional[float] = None
    u_c: Optional[float] = None
    i_a: Optional[float] = None
    i_b: Optional[float] = None
    i_c: Optional[float] = None
    p_a: Optional[float] = None
    p_b: Optional[float] = None
    p_c: Optional[float] = None
    p_grid_total: Optional[float] = None
    p_ac_grid_total: Optional[float] = None
    q_grid_total: Optional[float] = None
    s_grid_total: Optional[float] = None
    pf: Optional[float] = None
    f: Optional[float] = None
    created_at: Optional[str] = None

# =========================
# LOAD REALTIME
# =========================
@dataclass
class LoadRealtimeCreate:
    project_id: int
    e_daily: Optional[float] = None
    e_total: Optional[float] = None
    p_load: Optional[float] = None
    e_backup_daily: Optional[float] = None
    e_backup_total: Optional[float] = None
    u_backup_a: Optional[float] = None
    u_backup_b: Optional[float] = None
    u_backup_c: Optional[float] = None
    i_backup_a: Optional[float] = None
    i_backup_b: Optional[float] = None
    i_backup_c: Optional[float] = None
    p_backup_a: Optional[float] = None
    p_backup_b: Optional[float] = None
    p_backup_c: Optional[float] = None
    s_backup_load: Optional[float] = None
    e_smart_daily: Optional[float] = None
    e_smart_total: Optional[float] = None
    u_smart_a: Optional[float] = None
    u_smart_b: Optional[float] = None
    u_smart_c: Optional[float] = None
    i_smart_a: Optional[float] = None
    i_smart_b: Optional[float] = None
    i_smart_c: Optional[float] = None
    p_smart_a: Optional[float] = None
    p_smart_b: Optional[float] = None
    p_smart_c: Optional[float] = None
    s_smart_load: Optional[float] = None
    created_at: Optional[str] = None

@dataclass
class LoadRealtimeResponse:
    id: int
    project_id: int
    e_daily: Optional[float] = None
    e_total: Optional[float] = None
    p_load: Optional[float] = None
    e_backup_daily: Optional[float] = None
    e_backup_total: Optional[float] = None
    u_backup_a: Optional[float] = None
    u_backup_b: Optional[float] = None
    u_backup_c: Optional[float] = None
    i_backup_a: Optional[float] = None
    i_backup_b: Optional[float] = None
    i_backup_c: Optional[float] = None
    p_backup_a: Optional[float] = None
    p_backup_b: Optional[float] = None
    p_backup_c: Optional[float] = None
    s_backup_load: Optional[float] = None
    e_smart_daily: Optional[float] = None
    e_smart_total: Optional[float] = None
    u_smart_a: Optional[float] = None
    u_smart_b: Optional[float] = None
    u_smart_c: Optional[float] = None
    i_smart_a: Optional[float] = None
    i_smart_b: Optional[float] = None
    i_smart_c: Optional[float] = None
    p_smart_a: Optional[float] = None
    p_smart_b: Optional[float] = None
    p_smart_c: Optional[float] = None
    s_smart_load: Optional[float] = None
    created_at: Optional[str] = None

# =========================
# BATTERY REALTIME
# =========================
@dataclass
class BatteryRealtimeCreate:
    project_id: int
    serial_number: str = ""
    cycle_count: Optional[float] = None
    e_charge_daily: Optional[float] = None
    e_discharge_daily: Optional[float] = None
    e_charge_total: Optional[float] = None
    e_discharge_total: Optional[float] = None
    inv_batt_u: Optional[float] = None
    inv_batt_i: Optional[float] = None
    inv_batt_p: Optional[float] = None
    bms_batt_u: Optional[float] = None
    bms_batt_i: Optional[float] = None
    bms_batt_p: Optional[float] = None
    bms_batt_soc: Optional[float] = None
    bms_batt_soh: Optional[float] = None
    bms_max_charge_i: Optional[float] = None
    bms_max_discharge_i: Optional[float] = None
    bms_discharge_volt_limit: Optional[float] = None
    bms_state: Optional[str] = None
    bms_min_cell_volt: Optional[float] = None
    bms_max_cell_volt: Optional[float] = None
    bms_min_cell_temp: Optional[float] = None
    bms_max_cell_temp: Optional[float] = None
    created_at: Optional[str] = None

@dataclass
class BatteryRealtimeResponse:
    id: int
    project_id: int
    serial_number: str = ""
    cycle_count: Optional[float] = None
    e_charge_daily: Optional[float] = None
    e_discharge_daily: Optional[float] = None
    e_charge_total: Optional[float] = None
    e_discharge_total: Optional[float] = None
    inv_batt_u: Optional[float] = None
    inv_batt_i: Optional[float] = None
    inv_batt_p: Optional[float] = None
    bms_batt_u: Optional[float] = None
    bms_batt_i: Optional[float] = None
    bms_batt_p: Optional[float] = None
    bms_batt_soc: Optional[float] = None
    bms_batt_soh: Optional[float] = None
    bms_max_charge_i: Optional[float] = None
    bms_max_discharge_i: Optional[float] = None
    bms_discharge_volt_limit: Optional[float] = None
    bms_state: Optional[str] = None
    bms_min_cell_volt: Optional[float] = None
    bms_max_cell_volt: Optional[float] = None
    bms_min_cell_temp: Optional[float] = None
    bms_max_cell_temp: Optional[float] = None
    created_at: Optional[str] = None
