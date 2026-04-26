from __future__ import annotations

import streamlit as st

from cable import Cable
from circuit import Circuit
from conditions import CircuitConditions, get_ambient_factor, get_grouping_factor, get_installation_factor, get_installation_method_key
from selector import CableSelector, SelectionResult


DEFAULT_CABLES = [
    {"size_mm²": 1.5, "current_capacity_a": 16.0, "resistance_ohm_per_km": 12, "reactance_ohm_per_km": 12},
    {"size_mm²": 2.5, "current_capacity_a": 24.0, "resistance_ohm_per_km": 7.41, "reactance_ohm_per_km": 7.41},
    {"size_mm²": 4.0, "current_capacity_a": 32.0, "resistance_ohm_per_km": 4.61, "reactance_ohm_per_km": 4.61},
    {"size_mm²": 6.0, "current_capacity_a": 41.0, "resistance_ohm_per_km": 3.08, "reactance_ohm_per_km": 3.08},
    {"size_mm²": 10.0, "current_capacity_a": 57.0, "resistance_ohm_per_km": 1.83, "reactance_ohm_per_km": 1.83},
    {"size_mm²": 16.0, "current_capacity_a": 76.0, "resistance_ohm_per_km": 1.15, "reactance_ohm_per_km": 1.15},
]


def build_cables(rows: list[dict]) -> list[Cable]:
    cables: list[Cable] = []

    for row in rows:
        try:
            size = float(row["size_mm²"])
            capacity = float(row["current_capacity_a"])
            resistance = float(row["resistance_ohm_per_km"])
            reactance = float(row["resistance_ohm_per_km"])
        except (KeyError, TypeError, ValueError):
            continue

        # validations
        if size <= 0 or capacity <= 0 or resistance <= 0 or reactance <= 0:
            continue

        cables.append(
            Cable(
                size_mm2=size,
                current_capacity_a=capacity,
                resistance_ohm_per_km=resistance,
                reactance_ohm_per_km=reactance,
            )
        )

    return cables


def result_row(result: SelectionResult) -> dict[str, object]:
    return {
        "Selected": result.selected,
        "Cable size (mm²)": result.cable.size_mm2,
        "Rated current (A)": result.cable.current_capacity_a,
        "Derated current (A)": round(result.derated_current_capacity, 2),
        "Voltage drop (%)": round(result.voltdrop_pct, 2),
        "Current OK": result.current_capacity_ok,
        "Breaker OK": result.breaker_ok,
        "Voltage drop OK": result.voltdrop_ok
    }


st.set_page_config(page_title="Cable Selector", page_icon=":electric_plug:", layout="wide")

st.title("Cable Selector")

with st.sidebar:
    st.header("Circuit")

    phases = st.segmented_control("Phases", options=[1, 3], default=3)
    voltage_v = st.number_input("Voltage (V)", min_value=1.0, value=400.0, step=10.0)
    power_kW = st.number_input("Power (kW)", min_value=0.1, value=12.0, step=1.0)
    cable_length_km = st.number_input("Cable length (km)", min_value=0.001, value=0.080, step=0.01)
    power_factor = st.slider("Power factor", min_value=0.1, max_value=1.0, value=0.85, step=0.01)
    max_voltdrop_percent = st.number_input(
        "Max voltage drop (%)", min_value=0.1, value=5.0, step=0.1
    )
    breaker_a = st.segmented_control("Breaker", options=[10, 16, 20, 32, 40, 63, 125])

    st.header("Derating")
    ambient_temperature = st.slider("Ambient temperature", 25.0, 50.0, 35.0, 5.0)
    insulation = st.segmented_control("Insulation", options=["PVC", "XLPE"], default="PVC")
    # number_of_circuits = st.slider("Number of circuits", 1, 6, 1)
    installation_method = st.segmented_control("Installation", options=["free_air", "tray", "conduit", "buried"], format_func=get_installation_method_key, default="free_air")

circuit = Circuit(
    phases=phases, # type: ignore
    voltage_v=voltage_v,
    power_kW=power_kW,
    cable_length_km=cable_length_km,
    power_factor=power_factor,
    max_voltdrop_percent=max_voltdrop_percent,
    breaker_a=breaker_a
)

ambient_factor = get_ambient_factor(ambient_temperature, insulation)
installation_factor = get_installation_factor(installation_method)
conditions = CircuitConditions(
    ambient_factor=ambient_factor,
    grouping_factor=get_grouping_factor(),
    installation_factor=installation_factor
)

input_col, result_col = st.columns([1, 1], gap="large")

with input_col:
    st.subheader("Cable Library")
    edited_rows = st.data_editor(
        DEFAULT_CABLES,
        num_rows="dynamic",
        width="stretch",
        column_config={
            "size_mm²": st.column_config.NumberColumn("Size (mm²)", min_value=0.1),
            "current_capacity_a": st.column_config.NumberColumn("Current capacity (A)", min_value=0.1),
            "resistance_ohm_per_m": st.column_config.NumberColumn(
                "Resistance (ohm/m)", min_value=0.000001, format="%.6f"
            ),
        },
    )

cables = build_cables(edited_rows)
selector = CableSelector(cables)
results = selector.evaluate(circuit, conditions) if cables else []
recommendation = next((result for result in results if result.selected), None)

with result_col:
    st.subheader("Recommendation")

    if recommendation:
        st.metric("Cable size", f"{recommendation.cable.size_mm2:g} mm²")
        st.metric("Voltage drop", f"{recommendation.voltdrop_pct:.2f}%")
        st.metric("Derated current", f"{recommendation.derated_current_capacity:.2f} A")
    else:
        st.error("No suitable cable found for the current inputs.")

if recommendation:
    st.subheader("Checks")

    current_col, ambient_col, installation_col = st.columns(3)
    with current_col:
        st.metric("Load current (A)", f"{circuit.load_current:.2f}", delta_description=f"Breaker min: {circuit.load_current/0.8:.2f} A")
    with ambient_col:
        st.metric("Ambient factor", ambient_factor, delta_description=f"{ambient_temperature}C, {insulation}")
    with installation_col:
        st.metric("Installation factor", installation_factor, delta_description=f"{get_installation_method_key(installation_method)}")

    st.dataframe([result_row(result) for result in results], hide_index=True, width="stretch")
