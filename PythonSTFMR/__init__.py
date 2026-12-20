"""Core mathematical and plotting modules for ST-FMR analysis."""

from PythonSTFMR.constants import e, h, h_bar, m_e, mu0
from PythonSTFMR.fitting import caso0, caso1, caso2, fit_stfmr
from PythonSTFMR.mappings import map_Ms, map_Ms_T, map_alphaFMR, map_g, map_units
from PythonSTFMR.physics import V_asym, V_sym, stfmr, stfmr_A, stfmr_S
from PythonSTFMR.plotting import applyMatplotlibStyle, build_plasma_colors, build_plasma_hex

__all__ = [
    "mu0",
    "h",
    "h_bar",
    "e",
    "m_e",
    "stfmr_S",
    "stfmr_A",
    "stfmr",
    "V_sym",
    "V_asym",
    "map_units",
    "map_Ms",
    "map_Ms_T",
    "map_alphaFMR",
    "map_g",
    "caso0",
    "caso1",
    "caso2",
    "fit_stfmr",
    "applyMatplotlibStyle",
    "build_plasma_colors",
    "build_plasma_hex",
]
