from dataclasses import dataclass

@dataclass
class Cable:
    size_mm2: float
    current_capacity_a: float
    resistance_ohm_per_km: float
    reactance_ohm_per_km: float
    material: str = "copper"
    insulation: str = "pvc"
    cores: int = 1
