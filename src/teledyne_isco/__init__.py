from pymodbus.client import AsyncModbusTcpClient
from typing import List
from teledyne_isco.core import FlowUnits, PressureUnits, Pump, PumpMode
from teledyne_isco.modbus import Coils, Registers
import struct

def f32_to_modbus_u16s(value: float, *, swap_words: bool = False) -> List[int]:
    raw = struct.pack(">f", value)
    hi = int.from_bytes(raw[0:2], "big")
    lo = int.from_bytes(raw[2:4], "big")
    return [lo, hi] if swap_words else [hi, lo]


def modbus_u16s_to_f32(regs: List[int], *, swap_words: bool = False) -> float:
    if len(regs) < 1:
        raise ValueError("Must have at least 2 u16's")
    """
    Convert two Modbus u16 registers back to an f32.
    """
    r0, r1 = regs
    hi, lo = (r1, r0) if swap_words else (r0, r1)

    raw = hi.to_bytes(2, "big") + lo.to_bytes(2, "big")
    return struct.unpack(">f", raw)[0]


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
        await self.write_coil(
            Coils.RUN_PUMP_A.value + pump.idx(),
            True
        )

    async def stop_pump(self, pump: Pump) -> None:
        await self.write_coil(
            Coils.RUN_PUMP_A.value + pump.idx(),
            False
        )

    async def set_pump_mode(self, pump: Pump, mode: PumpMode) -> None:
        if mode == PumpMode.CONSTANT_FLOW:
            await self.write_coil(
                Coils.MODE_CONST_PRESSURE_A.value + pump.idx(),
                False
            )
            await self.write_coil(
                Coils.MODE_CONST_FLOW_A.value + pump.idx(),
                True
            )
        else:
            await self.write_coil(
                Coils.MODE_CONST_FLOW_A.value + pump.idx(),
                False
            )
            await self.write_coil(
                Coils.MODE_CONST_PRESSURE_A.value + pump.idx(),
                True
            )


    async def set_rapid_pressurization(self, pump: Pump, on: bool) -> None:
        await self.write_coil(Coils.RAPID_PRESSURIZE_A.value + pump.idx(),on)

    async def zero_pressure_sensor(self, pump: Pump) -> None:
        await self.write_coil(Coils.ZERO_PRESSURE_A.value + pump.idx(),True)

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
            Registers.PRESSURE_SETPOINT_A + pump.idx() * 2,
            f32_to_modbus_u16s(pressure)
        )

    async def set_pump_flow_rate(self, pump: Pump, flow: float) -> None:
        await self.write_registers(
            Registers.FLOW_SETPOINT_A + pump.idx() * 2,
            f32_to_modbus_u16s(flow)
        )

    async def set_pump_refill_rate(self, pump: Pump, flow: float) -> None:
        await self.write_registers(
            Registers.REFILL_FLOW_A + pump.idx() * 2,
            f32_to_modbus_u16s(flow)
        )

    async def set_pump_max_pressure(self, pump: Pump, pressure: float) -> None:
        await self.write_registers(
            Registers.MAX_PRESSURE_A+ pump.idx() * 2,
            f32_to_modbus_u16s(pressure)
        )

    async def set_pump_min_pressure(self, pump: Pump, pressure: float) -> None:
        await self.write_registers(
            Registers.MIN_PRESSURE_A+ pump.idx() * 2,
            f32_to_modbus_u16s(pressure)
        )

    async def set_pump_max_flow_rate(self, pump: Pump, flow: float) -> None:
        await self.write_registers(
            Registers.MAX_FLOW_A+ pump.idx() * 2,
            f32_to_modbus_u16s(flow)
        )

    async def set_pump_min_flow_rate(self, pump: Pump, flow: float) -> None:
        await self.write_registers(
            Registers.MIN_FLOW_A+ pump.idx() * 2,
            f32_to_modbus_u16s(flow)
        )

    async def set_pump_max_flow_rate_constant_pressure(self, pump: Pump, flow: float) -> None:
        await self.write_registers(
            Registers.FLOW_LIMIT_CP_A+ pump.idx() * 2,
            f32_to_modbus_u16s(flow)
        )
