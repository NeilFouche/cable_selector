from dataclasses import dataclass
import math

from cable import Cable
from circuit import Circuit
from conditions import CircuitConditions

class CableSelector:

    def __init__(self, cables: list[Cable]):
        self.cables = sorted(cables, key=lambda c: c.size_mm2)

    def derated_current_capacity(self, cable: Cable, conditions: CircuitConditions):
        return (
            cable.current_capacity_a
            * conditions.ambient_factor
            * conditions.grouping_factor
            * conditions.installation_factor
        )

    def voltdrop_percent(self, circuit: Circuit, cable: Cable) -> float:
        length_km = circuit.cable_length_km
        r = cable.resistance_ohm_per_km
        x = cable.reactance_ohm_per_km
        cosphi = circuit.power_factor # resistive component
        sinphi = math.sqrt(1 - cosphi**2) # reactive component
        load_current = circuit.load_current

        if circuit.phases == 3:
            cable_resistance = length_km * r * cosphi
            cable_reactance = length_km * x * sinphi
            cable_impedance = cable_resistance + cable_reactance
            voltdrop = load_current * cable_impedance
        else:
            cable_resistance = length_km * r * 2 * cosphi
            voltdrop = load_current * cable_resistance

        return voltdrop / circuit.voltage_v * 100

    def evaluate(self, circuit: Circuit, conditions: CircuitConditions | None = None):
        results: list[SelectionResult] = []

        if conditions is None:
            conditions = CircuitConditions()

        load_current = (circuit.power_kW * 1000) / (math.sqrt(3) * circuit.voltage_v * circuit.power_factor)

        for cable in self.cables:
            # Check current capacity
            derated_current_capacity = self.derated_current_capacity(cable, conditions)
            current_ok = derated_current_capacity >= load_current

            # Check breaker rating
            breaker_ok = (
                circuit.breaker_a is None or
                derated_current_capacity >= circuit.breaker_a >= (load_current/0.8)
            )

            # Check volt drop
            voltdrop_pct = self.voltdrop_percent(circuit, cable)
            voltdrop_ok = voltdrop_pct <= circuit.max_voltdrop_percent

            results.append(SelectionResult(
                cable=cable,
                derated_current_capacity=derated_current_capacity,
                voltdrop_pct=voltdrop_pct,
                current_capacity_ok=current_ok,
                breaker_ok=breaker_ok,
                voltdrop_ok=voltdrop_ok
            ))

        return results

    def select(self, circuit: Circuit, conditions: CircuitConditions | None = None):
        results = self.evaluate(circuit, conditions)

        for r in results:
            if r.selected:
                return r

@dataclass
class SelectionResult:
    cable: Cable
    derated_current_capacity: float
    voltdrop_pct: float
    current_capacity_ok: bool
    breaker_ok: bool
    voltdrop_ok: bool

    @property
    def selected(self):
        return self.current_capacity_ok and self.breaker_ok and self.voltdrop_ok