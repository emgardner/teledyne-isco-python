from enum import Enum
from pydantic import BaseModel
from typing import Optional


class Pump(str, Enum):
    PUMP_A = "PumpA"
    PUMP_B = "PumpB"
    PUMP_C = "PumpC"
    PUMP_D = "PumpD"

    def idx(self) -> int:
        return {
            Pump.PUMP_A: 0,
            Pump.PUMP_B: 1,
            Pump.PUMP_C: 2,
            Pump.PUMP_D: 3,
        }[self]


class PumpMode(str, Enum):
    CONSTANT_PRESSURE = "ConstantPressure"
    CONSTANT_FLOW = "ConstantFlow"


class OperationType(str, Enum):
    REMOTE = "Remote"
    LOCAL = "Local"
    EXTERNAL = "External"

    def to_int(self) -> int:
        if self == OperationType.REMOTE:
            return 0
        elif self == OperationType.LOCAL:
            return 1
        else:
            return 2


class PressureUnits(str, Enum):
    ATM = "Atm"
    BAR = "Bar"
    KPA = "KPa"
    PSI = "Psi"


class FlowUnits(str, Enum):
    ML_MIN = "MLmin"
    ML_HR = "MLhr"
    UL_MIN = "ULmin"
    UL_HR = "ULhr"


class CoilConfiguration(BaseModel):
    pump_a_run: bool
    pump_b_run: bool
    pump_c_run: bool
    pump_d_run: bool
    link_ab_cd: bool
    refill_a: bool
    refill_b: bool
    refill_c: bool
    refill_d: bool
    pump_a_mode: PumpMode
    pump_b_mode: PumpMode
    pump_c_mode: PumpMode


class PumpStatus(BaseModel):
    running: bool
    refilling: bool
    mode: PumpMode
    equilibrating: bool
    holding: bool
    pressure_units: PressureUnits
    flow_units: FlowUnits
    upper_flag_limit: bool
    lower_flag_limit: bool
    overpressure: bool
    underpressure: bool
    motor_failure: bool
    transducer_connected: bool
    poor_fill: bool


class PumpConfiguration(BaseModel):
    mode: PumpMode
    pressure_setpoint: float
    flow_setpoint: float
    refill_rate: float
    max_pressure: float
    min_pressure: float
    pressure_units: PressureUnits
    flow_units: FlowUnits
    max_flowrate: float
    min_flowrate: float
    auto_refill_limit: Optional[float]
    pressure_integrator_on: bool
    pressure_deadband_on: bool


class SystemConfiguration(BaseModel):
    over_pressure_alarm_enabled: bool
    over_pressure_display_enabled: bool
    over_pressure_shutdown_enabled: bool
    under_pressure_alarm_enabled: bool
    under_pressure_display_enabled: bool
    under_pressure_shutdown_enabled: bool
    overflow_alarm_enabled: bool
    overflow_display_enabled: bool
    overflow_shutdown_enabled: bool
    underflow_alarm_enabled: bool
    underflow_display_enabled: bool
    underflow_shutdown_enabled: bool
    poor_fill_a_alarm: bool
    poor_fill_b_alarm: bool
    poor_fill_c_alarm: bool
    poor_fill_d_alarm: bool


class Configuration(BaseModel):
    pump_a: PumpConfiguration
    pump_b: PumpConfiguration
    pump_c: PumpConfiguration
    pump_d: PumpConfiguration
    system: SystemConfiguration
