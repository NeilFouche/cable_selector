from dataclasses import dataclass
import math

@dataclass
class Circuit:
    phases: int
    voltage_v: float
    power_kW: float
    power_factor: float
    cable_length_km: float
    max_voltdrop_percent: float
    breaker_a: int | None = None

    @property
    def load_current(self):
        return (self.power_kW * 1000) / (math.sqrt(self.phases) * self.voltage_v * self.power_factor)





