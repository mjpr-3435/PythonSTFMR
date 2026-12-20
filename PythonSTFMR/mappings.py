"""Unit scales and reference physical property mappings (literature/synthetic values)."""

map_units = {
    "Vs": {"scale": 1e-6, "unit": "μV"},
    "Va": {"scale": 1e-6, "unit": "μV"},
    "Hr": {"scale": 1e-3, "unit": "mT"},
    "dH": {"scale": 1e-3, "unit": "mT"},
    "B":  {"scale": 1e-6, "unit": "μV/T"},
    "C":  {"scale": 1e-6, "unit": "μV"},
}

# Valores de referencia para el conjunto de muestras sintéticas Py/W
# Magnetización de saturación [A/m]
map_Ms = {
    "Py6W3":  7.20e5,
    "Py8W3":  7.60e5,
    "Py10W3": 8.00e5,
    "Py12W3": 8.40e5,
    "Py15W4": 9.20e5,
    "Py18W5": 10.00e5,
}

# Magnetización de saturación [T]
map_Ms_T = {
    "Py6W3":  0.9048,
    "Py8W3":  0.9550,
    "Py10W3": 1.0053,
    "Py12W3": 1.0556,
    "Py15W4": 1.1561,
    "Py18W5": 1.2566,
}

# Amortiguamiento de Gilbert de referencia (FMR)
map_alphaFMR = {
    "Py6W3":  1.60e-2,
    "Py8W3":  1.35e-2,
    "Py10W3": 1.15e-2,
    "Py12W3": 1.05e-2,
    "Py15W4": 1.10e-2,
    "Py18W5": 1.20e-2,
}

# Factor g de Landé
map_g = {
    "Py6W3":  2.10,
    "Py8W3":  2.10,
    "Py10W3": 2.10,
    "Py12W3": 2.09,
    "Py15W4": 2.08,
    "Py18W5": 2.08,
}
