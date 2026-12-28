"""Unit converter covering length, weight, temperature, data, speed, and time.

Data units use SI decimal prefixes (1 kb = 1000 b, 1 mb = 1000 kb, ...),
not binary multiples (KiB/MiB), matching how storage and network sizes
are usually quoted.
"""

from __future__ import annotations

# Conversion factors to each category's base unit
# (meters, kilograms, bytes, meters/second, seconds).
_LINEAR_UNITS: dict[str, dict[str, float]] = {
    "length": {
        "mm": 0.001,
        "cm": 0.01,
        "m": 1.0,
        "km": 1000.0,
        "in": 0.0254,
        "ft": 0.3048,
        "yd": 0.9144,
        "mi": 1609.344,
    },
    "weight": {
        "mg": 0.000001,
        "g": 0.001,
        "kg": 1.0,
        "t": 1000.0,
        "oz": 0.028349523125,
        "lb": 0.45359237,
    },
    "data": {
        "b": 1.0,
        "kb": 1000.0,
        "mb": 1000.0 ** 2,
        "gb": 1000.0 ** 3,
        "tb": 1000.0 ** 4,
    },
    "speed": {
        "m/s": 1.0,
        "km/h": 1000.0 / 3600.0,
        "mph": 0.44704,
        "kn": 1852.0 / 3600.0,
    },
    "time": {
        "s": 1.0,
        "min": 60.0,
        "h": 3600.0,
        "d": 86400.0,
    },
}

_TEMP_UNITS = {"c", "f", "k"}


def list_units() -> dict[str, list[str]]:
    """Return supported unit symbols grouped by category."""
    categories = {name: sorted(units) for name, units in _LINEAR_UNITS.items()}
    categories["temperature"] = sorted(_TEMP_UNITS)
    return categories


def _convert_temperature(value: float, src: str, dst: str) -> float:
    if src == dst:
        return value
    celsius = {"c": value, "f": (value - 32.0) * 5.0 / 9.0, "k": value - 273.15}[src]
    if celsius < -273.15:
        raise ValueError("Temperature cannot be below absolute zero (-273.15 C / 0 K).")
    return {"c": celsius, "f": celsius * 9.0 / 5.0 + 32.0, "k": celsius + 273.15}[dst]


def convert_unit(value: float, from_unit: str, to_unit: str) -> float:
    """Convert ``value`` from ``from_unit`` to ``to_unit``."""
    src = from_unit.strip().lower()
    dst = to_unit.strip().lower()

    if src in _TEMP_UNITS and dst in _TEMP_UNITS:
        return _convert_temperature(value, src, dst)

    for category, factors in _LINEAR_UNITS.items():
        if src in factors and dst in factors:
            return value * factors[src] / factors[dst]
        if (src in factors) != (dst in factors):
            if src in factors or dst in factors:
                # Defer exact error check until checking whether both belong elsewhere.
                continue

    if src in _TEMP_UNITS or dst in _TEMP_UNITS:
        raise ValueError(f"Cannot convert between incompatible units '{from_unit}' and '{to_unit}'.")

    all_units = {u for factors in _LINEAR_UNITS.values() for u in factors} | _TEMP_UNITS
    unknown = [u for u in (from_unit, to_unit) if u.strip().lower() not in all_units]
    if unknown:
        raise ValueError(f"Unsupported unit(s): {', '.join(unknown)}.")
    raise ValueError(f"Cannot convert between incompatible units '{from_unit}' and '{to_unit}'.")
