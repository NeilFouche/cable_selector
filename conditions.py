from dataclasses import dataclass


def get_installation_method_key(label):
    return label.title().replace("_", " ")


def get_installation_factor(method: str | None) -> float:
    table = {
        "free_air": 1.00,
        "tray": 0.95,
        "conduit": 0.85,
        "buried": 0.80,
    }

    if method is None:
        raise ValueError("Installation method required")

    return table[method.lower()]


def get_grouping_factor(number_of_circuits: int = 1) -> float:
    table = {
        1: 1.00,
        2: 0.80,
        3: 0.70,
        4: 0.65,
        5: 0.60,
        6: 0.57,
    }

    return table.get(number_of_circuits, 0.50)


def get_ambient_factor(temperature_c: float, insulation: str | None) -> float:
    tables = {
        "PVC": {
            25: 1.03,
            30: 1.00,
            35: 0.94,
            40: 0.87,
            45: 0.79,
            50: 0.71,
        },
        "XLPE": {
            25: 1.02,
            30: 1.00,
            35: 0.96,
            40: 0.91,
            45: 0.87,
            50: 0.82,
        }
    }

    if insulation is None:
        raise ValueError("Insulation required")

    table = tables[insulation.upper()]
    closest_temp = min(table.keys(), key=lambda k: abs(k - temperature_c))
    return table[closest_temp]


@dataclass
class CircuitConditions:
    ambient_factor: float = 1.0
    grouping_factor: float = 1.0
    installation_factor: float = 1.0