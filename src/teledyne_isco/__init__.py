from pymodbus.client import AsyncModbusTcpClient
from typing import List
from teledyne_isco.core import FlowUnits, PressureUnits, Pump, PumpMode, OperationType
from teledyne_isco.modbus import Coils, Registers
from itertools import batched
from pydantic import BaseModel
import struct


def f32_to_modbus_u16s(value: float, *, swap_words: bool = False) -> List[int]:
    raw = struct.pack(">f", value)
    hi = int.from_bytes(raw[0:2], "big")
    lo = int.from_bytes(raw[2:4], "big")
    return [lo, hi] if swap_words else [hi, lo]


def modbus_u16s_to_f32(regs: List[int], *, swap_words: bool = False) -> float:
    if len(regs) < 1:
        raise ValueError("Must have at least 2 u16's")
    r0, r1 = regs
    hi, lo = (r1, r0) if swap_words else (r0, r1)
    raw = hi.to_bytes(2, "big") + lo.to_bytes(2, "big")
    return struct.unpack(">f", raw)[0]


def u16_registers_to_f32(regs: List[int], *, swap_words: bool = False) -> List[float]:
    out = []
    for x, y in batched(regs, n=2):
        out.append(modbus_u16s_to_f32([x, y], swap_words=swap_words))
    return out


class IndividualPumpStatus(BaseModel):
    actual_pressure: float
    actual_flow: float
    volume_remaining: float


class PumpStatus(BaseModel):
    pump_a: IndividualPumpStatus
    pump_b: IndividualPumpStatus
    pump_c: IndividualPumpStatus
    pump_d: IndividualPumpStatus


class IndividualPumpLimits(BaseModel):
    max_pressure: float
    max_flow: float
    max_refill_rate: float
    max_volume: float


class PumpLimits(BaseModel):
    pump_a: IndividualPumpLimits
    pump_b: IndividualPumpLimits
    pump_c: IndividualPumpLimits
    pump_d: IndividualPumpLimits


class IndividualPumpCoilStatus(BaseModel):
    equilibrating: bool
    holding: bool
    transducer_connected: bool
    pump_at_upper_flag_limit: bool
    pump_at_lower_flag_limit: bool
    overpressure: bool
    underpressure: bool
    motor_failure: bool
    poor_fill: bool


class PumpCoilStatus(BaseModel):
    pump_a: IndividualPumpCoilStatus
    pump_b: IndividualPumpCoilStatus
    pump_c: IndividualPumpCoilStatus
    pump_d: IndividualPumpCoilStatus
    valve_error: bool


class TeledyneIsco:
    def __init__(self, host: str = "192.168.1.200", port: int = 502) -> None:
        self._host = host
        self._client = AsyncModbusTcpClient(host, port=port)

    async def connect(self) -> None:
        await self._client.connect()

    async def read_registers(self, address: int, count: int) -> List[int]:
        response = await self._client.read_holding_registers(address, count=count)
        return response.registers

    async def write_registers(self, address: int, registers: List[int]) -> None:
        await self._client.write_registers(address, registers)

    async def write_register(self, address: int, value: int) -> None:
        await self._client.write_register(address, value)

    async def read_coils(self, address: int, count: int) -> List[bool]:
        response = await self._client.read_coils(address, count=count)
        return response.bits

    async def write_coils(self, address: int, coils: List[bool]) -> None:
        await self._client.write_coils(address, coils)

    async def write_coil(self, address: int, value: bool) -> None:
        await self._client.write_coil(address, value)

    async def run_pump(self, pump: Pump) -> None:
        await self.write_coil(Coils.RUN_PUMP_A.value + pump.idx(), True)

    async def stop_pump(self, pump: Pump) -> None:
        await self.write_coil(Coils.RUN_PUMP_A.value + pump.idx(), False)

    async def set_pump_mode(self, pump: Pump, mode: PumpMode) -> None:
        if mode == PumpMode.CONSTANT_FLOW:
            await self.write_coil(Coils.MODE_CONST_PRESSURE_A.value + pump.idx(), False)
            await self.write_coil(Coils.MODE_CONST_FLOW_A.value + pump.idx(), True)
        else:
            await self.write_coil(Coils.MODE_CONST_FLOW_A.value + pump.idx(), False)
            await self.write_coil(Coils.MODE_CONST_PRESSURE_A.value + pump.idx(), True)

    async def set_rapid_pressurization(self, pump: Pump, on: bool) -> None:
        await self.write_coil(Coils.RAPID_PRESSURIZE_A.value + pump.idx(), on)

    async def zero_pressure_sensor(self, pump: Pump) -> None:
        await self.write_coil(Coils.ZERO_PRESSURE_A.value + pump.idx(), True)

    async def pressure_integrator(self, pump: Pump, on: bool) -> None:
        await self.write_coil(Coils.PRESSURE_INTEGRATOR_A.value + pump.idx(), on)

    async def pressure_deadband(self, pump: Pump, on: bool) -> None:
        await self.write_coil(Coils.PRESSURE_DEADBAND_A.value + pump.idx(), on)

    async def auto_refill(self, pump: Pump, on: bool) -> None:
        await self.write_coil(Coils.AUTO_REFILL_A.value + pump.idx(), on)

    async def auto_fill(self, pump: Pump, on: bool) -> None:
        await self.write_coil(Coils.AUTO_FILL_A.value + pump.idx(), on)

    async def dispense_mode(self, pump: Pump, on: bool) -> None:
        await self.write_coil(Coils.DISPENSE_MODE_A.value + pump.idx(), on)

    async def set_pressure_units(self, pressure_unit: PressureUnits) -> None:
        coils = [False, False, False, False]
        if pressure_unit == PressureUnits.ATM:
            coils[0] = True
        if pressure_unit == PressureUnits.BAR:
            coils[1] = True
        if pressure_unit == PressureUnits.KPA:
            coils[2] = True
        if pressure_unit == PressureUnits.PSI:
            coils[3] = True
        await self.write_coils(Coils.PRESSURE_UNITS_ATM, coils)

    async def set_flow_units(self, flow_unit: FlowUnits) -> None:
        coils = [False, False, False, False]
        if flow_unit == FlowUnits.ML_MIN:
            coils[0] = True
        if flow_unit == FlowUnits.ML_HR:
            coils[1] = True
        if flow_unit == FlowUnits.UL_MIN:
            coils[2] = True
        if flow_unit == FlowUnits.UL_HR:
            coils[3] = True
        await self.write_coils(Coils.FLOW_UNITS_ML_MIN, coils)

    async def set_operation_type(self, operation: OperationType) -> None:
        coils = [False, False, False]
        coils[operation.to_int()] = True
        await self.write_coils(Coils.CONTROLLER_LOCAL, coils)

    async def set_over_pressure_alarm(self, on: bool) -> None:
        await self.write_coil(Coils.OVERPRESSURE_ALARM, on)

    async def set_over_pressure_display(self, on: bool) -> None:
        await self.write_coil(Coils.OVERPRESSURE_DISPLAY, on)

    async def set_over_pressure_shutdown(self, on: bool) -> None:
        await self.write_coil(Coils.OVERPRESSURE_SHUTDOWN, on)

    async def set_under_pressure_alarm(self, on: bool) -> None:
        await self.write_coil(Coils.UNDERPRESSURE_ALARM, on)

    async def set_under_pressure_display(self, on: bool) -> None:
        await self.write_coil(Coils.UNDERPRESSURE_DISPLAY, on)

    async def set_under_pressure_shutdown(self, on: bool) -> None:
        await self.write_coil(Coils.UNDERPRESSURE_SHUTDOWN, on)

    async def set_over_flow_alarm(self, on: bool) -> None:
        await self.write_coil(Coils.OVERFLOW_ALARM, on)

    async def set_over_flow_display(self, on: bool) -> None:
        await self.write_coil(Coils.OVERFLOW_DISPLAY, on)

    async def set_over_flow_shutdown(self, on: bool) -> None:
        await self.write_coil(Coils.OVERFLOW_SHUTDOWN, on)

    async def set_under_flow_alarm(self, on: bool) -> None:
        await self.write_coil(Coils.UNDERFLOW_ALARM, on)

    async def set_under_flow_display(self, on: bool) -> None:
        await self.write_coil(Coils.UNDERFLOW_DISPLAY, on)

    async def set_under_flow_shutdown(self, on: bool) -> None:
        await self.write_coil(Coils.UNDERFLOW_SHUTDOWN, on)

    async def set_pump_pressure(self, pump: Pump, pressure: float) -> None:
        await self.write_registers(
            Registers.PRESSURE_SETPOINT_A + pump.idx() * 2, f32_to_modbus_u16s(pressure)
        )

    async def set_pump_flow_rate(self, pump: Pump, flow: float) -> None:
        await self.write_registers(
            Registers.FLOW_SETPOINT_A + pump.idx() * 2, f32_to_modbus_u16s(flow)
        )

    async def set_pump_refill_rate(self, pump: Pump, flow: float) -> None:
        await self.write_registers(
            Registers.REFILL_FLOW_A + pump.idx() * 2, f32_to_modbus_u16s(flow)
        )

    async def set_pump_max_pressure(self, pump: Pump, pressure: float) -> None:
        await self.write_registers(
            Registers.MAX_PRESSURE_A + pump.idx() * 2, f32_to_modbus_u16s(pressure)
        )

    async def set_pump_min_pressure(self, pump: Pump, pressure: float) -> None:
        await self.write_registers(
            Registers.MIN_PRESSURE_A + pump.idx() * 2, f32_to_modbus_u16s(pressure)
        )

    async def set_pump_max_flow_rate(self, pump: Pump, flow: float) -> None:
        await self.write_registers(
            Registers.MAX_FLOW_A + pump.idx() * 2, f32_to_modbus_u16s(flow)
        )

    async def set_pump_min_flow_rate(self, pump: Pump, flow: float) -> None:
        await self.write_registers(
            Registers.MIN_FLOW_A + pump.idx() * 2, f32_to_modbus_u16s(flow)
        )

    async def set_pump_max_flow_rate_constant_pressure(
        self, pump: Pump, flow: float
    ) -> None:
        await self.write_registers(
            Registers.FLOW_LIMIT_CP_A + pump.idx() * 2, f32_to_modbus_u16s(flow)
        )

    async def set_auto_refill_volume_switch(self, pump: Pump, volume_ml: float) -> None:
        await self.write_registers(
            Registers.AUTO_REFILL_SWITCH_VOL_A + pump.idx() * 2,
            f32_to_modbus_u16s(volume_ml),
        )

    async def set_auto_refill_volume(self, pump: Pump, volume_ml: float) -> None:
        await self.write_registers(
            Registers.AUTO_FILL_TO_VOL_A + pump.idx() * 2, f32_to_modbus_u16s(volume_ml)
        )

    async def read_pressure_flow_fill(self) -> PumpStatus:
        response = await self.read_registers(Registers.ACTUAL_PRESSURE_A, count=24)
        values = u16_registers_to_f32(response)
        pump_a = IndividualPumpStatus(
            actual_pressure=values[0],
            actual_flow=values[1],
            volume_remaining=values[2],
        )
        pump_b = IndividualPumpStatus(
            actual_pressure=values[3],
            actual_flow=values[4],
            volume_remaining=values[5],
        )
        pump_c = IndividualPumpStatus(
            actual_pressure=values[6],
            actual_flow=values[7],
            volume_remaining=values[8],
        )
        pump_d = IndividualPumpStatus(
            actual_pressure=values[9],
            actual_flow=values[10],
            volume_remaining=values[11],
        )
        return PumpStatus(
            pump_a=pump_a,
            pump_b=pump_b,
            pump_c=pump_c,
            pump_d=pump_d,
        )

    async def read_pump_limits(self) -> PumpLimits:
        response = await self.read_registers(Registers.ABS_MAX_PRESSURE_A, count=32)
        values = u16_registers_to_f32(response)
        pump_a = IndividualPumpLimits(
            max_pressure=values[0],
            max_flow=values[1],
            max_refill_rate=values[2],
            max_volume=values[3],
        )
        pump_b = IndividualPumpLimits(
            max_pressure=values[4],
            max_flow=values[5],
            max_refill_rate=values[6],
            max_volume=values[7],
        )
        pump_c = IndividualPumpLimits(
            max_pressure=values[8],
            max_flow=values[9],
            max_refill_rate=values[10],
            max_volume=values[11],
        )
        pump_d = IndividualPumpLimits(
            max_pressure=values[12],
            max_flow=values[13],
            max_refill_rate=values[14],
            max_volume=values[15],
        )
        return PumpLimits(
            pump_a=pump_a,
            pump_b=pump_b,
            pump_c=pump_c,
            pump_d=pump_d,
        )

    async def read_coil_status(self) -> PumpCoilStatus:
        coils_1 = await self.read_coils(
            Coils.PUMP_A_EQUILIBRATING,
            count=8
        )
        coils_2 = await self.read_coils(
            Coils.TRANSDUCER_A_CONNECTED,
            count=29
        )
        pump_a = IndividualPumpCoilStatus(
            equilibrating=coils_1[0],
            holding=coils_1[4],
            transducer_connected=coils_2[0],
            pump_at_upper_flag_limit=coils_2[1],
            pump_at_lower_flag_limit=coils_2[2],
            overpressure=coils_2[3],
            underpressure=coils_2[4],
            motor_failure=coils_2[5],
            poor_fill=coils_2[24],
        )
        pump_b = IndividualPumpCoilStatus(
            equilibrating=coils_1[1],
            holding=coils_1[5],
            transducer_connected=coils_2[6],
            pump_at_upper_flag_limit=coils_2[7],
            pump_at_lower_flag_limit=coils_2[8],
            overpressure=coils_2[9],
            underpressure=coils_2[10],
            motor_failure=coils_2[11],
            poor_fill=coils_2[25],
        )
        pump_c = IndividualPumpCoilStatus(
            equilibrating=coils_1[2],
            holding=coils_1[6],
            transducer_connected=coils_2[12],
            pump_at_upper_flag_limit=coils_2[13],
            pump_at_lower_flag_limit=coils_2[14],
            overpressure=coils_2[15],
            underpressure=coils_2[16],
            motor_failure=coils_2[17],
            poor_fill=coils_2[26],
        )
        pump_d = IndividualPumpCoilStatus(
            equilibrating=coils_1[3],
            holding=coils_1[7],
            transducer_connected=coils_2[18],
            pump_at_upper_flag_limit=coils_2[19],
            pump_at_lower_flag_limit=coils_2[20],
            overpressure=coils_2[21],
            underpressure=coils_2[22],
            motor_failure=coils_2[23],
            poor_fill=coils_2[27],
        )
        return PumpCoilStatus(
            pump_a=pump_a,
            pump_b=pump_b,
            pump_c=pump_c,
            pump_d=pump_d,
            valve_error=coils_2[28]
        )

