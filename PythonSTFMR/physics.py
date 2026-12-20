"""ST-FMR lineshape and voltage coefficient functions."""

import numpy as np

from PythonSTFMR.constants import e, h_bar, mu0


def stfmr_S(H, V_sym, H_r, dH):
    """Symmetric Lorentzian component of the ST-FMR signal."""
    return V_sym * dH**2 / ((H - H_r) ** 2 + dH**2)


def stfmr_A(H, V_asym, H_r, dH):
    """Antisymmetric Lorentzian component of the ST-FMR signal."""
    return V_asym * dH * (H - H_r) / ((H - H_r) ** 2 + dH**2)


def stfmr(H, V_sym, V_asym, H_r, dH, B, C, extras=True):
    """Full ST-FMR lineshape with optional linear background (B*H + C)."""
    S = stfmr_S(H, V_sym, H_r, dH)
    A = stfmr_A(H, V_asym, H_r, dH)

    value = S + A
    if extras:
        value += B * H + C

    return value


def V_sym(J_s_rf, M_s, t_FM, xi_damping_like):
    """Symmetric voltage coefficient from damping-like spin-orbit torque."""
    return (h_bar * J_s_rf) / (2 * e * mu0 * M_s * t_FM) * xi_damping_like


def V_asym(j_e_HM, M_s, t_FM, xi_field_like, t_HM, H0):
    """Antisymmetric voltage coefficient from field-like torque and Oersted field."""
    term1 = (h_bar * j_e_HM) / (2 * e * mu0 * M_s * t_FM) * xi_field_like
    term2 = (j_e_HM * t_HM) / 2
    prefactor = term1 + term2
    factor = np.sqrt((H0 + M_s) / H0)
    return prefactor * factor
