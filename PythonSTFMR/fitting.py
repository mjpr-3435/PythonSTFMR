"""ST-FMR curve fitting routines and parameter initialization helpers."""

import numpy as np
from scipy.optimize import curve_fit

from PythonSTFMR.mappings import map_units
from PythonSTFMR.physics import stfmr


# ---- Public API

def caso0(H, V):
    """Heurística genérica sin restricciones físicas (el caso suelto)."""
    H_max = H[np.argmax(abs(V - np.median(V)))]

    Vs0 = 1e-5
    Va0 = 1e-5
    Hr0 = H_max
    dH0 = 1e-3
    B0 = 1e-5
    C0 = 1e-5

    p0 = [Vs0, Va0, Hr0, dH0, B0, C0]
    bounds = (
        [-np.inf, -np.inf, -np.inf, 0, -np.inf, -np.inf],
        [np.inf, np.inf, np.inf, np.inf, np.inf, np.inf],
    )
    return p0, bounds


def caso1(H, V, freq, side, *, m_eff, gamma):
    """Build initial guess and bounds assuming normalized positive Va."""
    va_polarity = 1
    hr_sign = +1 if side == "+" else -1

    # 2. Línea base robusta (la mediana ignora los picos) y escala típica de variación
    V_med = np.median(V)
    V_error_med = np.median(abs(V - V_med))

    # 3. Campo de resonancia inicial a partir de la relación de Kittel en plano
    Hr_kittel = hr_sign * (-m_eff + np.sqrt(m_eff**2 + 4 * (freq / gamma) ** 2)) / 2
    Hr0 = Hr_kittel

    # 4. Vs promedio en ventana alrededor de Hr0
    window_pts = int(0.05 * len(H))
    idx_hr = np.argmin(np.abs(H - Hr0))
    idx_min = max(0, idx_hr - window_pts)
    idx_max = min(len(H), idx_hr + window_pts + 1)
    Vs0 = np.mean(V[idx_min:idx_max]) - V_med
    Vs_sign = np.sign(Vs0)

    # 5. Semilla de Va proporcional a la dispersión mediana y con el signo esperado de la muestra
    Va0 = va_polarity * 2 * V_error_med
    dH0 = 1e-2

    B0 = 1e-6
    C0 = V_med

    # 6. Cotas físicas: mantienen el signo de Vs/Va (evitan inversión o colapso de Va)
    #    y restringen Hr a ±30% alrededor del valor de Kittel
    Vs_min, Vs_max = _get_bounds(0, Vs_sign * np.inf)
    Va_min, Va_max = _get_bounds(Va0 * 0.5, va_polarity * np.inf)
    Hr_min, Hr_max = _get_bounds(Hr_kittel * 0.7, Hr_kittel * 1.3)
    dH_min, dH_max = 0, np.inf
    B_min, B_max = -np.inf, np.inf
    C_min, C_max = -np.inf, np.inf

    p0 = [Vs0, Va0, Hr0, dH0, B0, C0]
    bounds = (
        [Vs_min, Va_min, Hr_min, dH_min, B_min, C_min],
        [Vs_max, Va_max, Hr_max, dH_max, B_max, C_max],
    )
    return p0, bounds


def caso2(H, V, freq, side, *, m_eff, gamma):
    """Build initial guess and bounds with per-sweep polarity detection.

    With normalized positive Va, normal polarity has Vs < 0 for '+H' and
    Vs > 0 for '-H'. The allowed sign of Va flips when the local Vs estimate
    around the Kittel field has the opposite sign.
    """
    va_base = 1
    hr_sign = +1 if side == "+" else -1

    # 2. Línea base robusta y escala de dispersión para inicializar |Va0|
    V_med = np.median(V)
    V_error_med = np.median(np.abs(V - V_med))

    # 3. Campo de resonancia esperado por la relación de Kittel en plano
    Hr_kittel = hr_sign * (-m_eff + np.sqrt(m_eff**2 + 4 * (freq / gamma) ** 2)) / 2
    Hr0 = Hr_kittel

    # 4. Vs promedio en ventana alrededor de Hr0
    window_pts = int(0.05 * len(H))
    idx_hr = np.argmin(np.abs(H - Hr0))
    idx_min = max(0, idx_hr - window_pts)
    idx_max = min(len(H), idx_hr + window_pts + 1)
    Vs0 = np.mean(V[idx_min:idx_max]) - V_med
    Vs_sign = np.sign(Vs0)

    # 5. Detección de inversión de polaridad respecto al signo esperado de Vs:
    #    - Con Va normalizada positiva: Vs '-' en '+H' y Vs '+' en '-H'
    #    - Mismo signo (0 o 2 inversiones) -> polarity = +1 -> se respeta va_base
    #    - Signo opuesto (inversión neta)   -> polarity = -1 -> se invierte va_base
    expected_vs_sign = -hr_sign * va_base
    polarity = 1 if (Vs_sign == 0 or Vs_sign * expected_vs_sign > 0) else -1

    va_polarity = va_base * polarity
    Va0 = va_polarity * 2 * V_error_med
    dH0 = 1e-2

    B0 = 1e-6
    C0 = V_med

    # 6. Cotas físicas: signo de Vs y Va acoplados a la polaridad real del barrido,
    #    y Hr restringido a ±30% alrededor de Hr_kittel.
    Vs_min, Vs_max = _get_bounds(0, Vs_sign * np.inf)
    Va_min, Va_max = _get_bounds(Va0 * 0.5, va_polarity * np.inf)
    Hr_min, Hr_max = _get_bounds(Hr_kittel * 0.7, Hr_kittel * 1.3)
    dH_min, dH_max = 0, np.inf
    B_min, B_max = -np.inf, np.inf
    C_min, C_max = -np.inf, np.inf

    p0 = [Vs0, Va0, Hr0, dH0, B0, C0]
    bounds = (
        [Vs_min, Va_min, Hr_min, dH_min, B_min, C_min],
        [Vs_max, Va_max, Hr_max, dH_max, B_max, C_max],
    )
    return p0, bounds


def fit_stfmr(
    H,
    V,
    freq,
    side,
    *,
    mode,
    m_eff=None,
    gamma=None,
):
    """Fit a ST-FMR lineshape with an explicit case and return structured results."""

    if mode == "caso0":
        method = "caso0"
        p0, bounds = caso0(H, V)
    elif mode == "caso1":
        if m_eff is None or gamma is None:
            raise ValueError("Se requieren propiedades de la muestra para Caso 1.")
        method = "caso1"
        p0, bounds = caso1(H, V, freq, side, m_eff=m_eff, gamma=gamma)
    elif mode == "caso2":
        if m_eff is None or gamma is None:
            raise ValueError("Se requieren propiedades de la muestra para Caso 2.")
        method = "caso2"
        p0, bounds = caso2(H, V, freq, side, m_eff=m_eff, gamma=gamma)
    else:
        raise ValueError(f"Unsupported fitting mode: {mode}")

    opt, covariance = curve_fit(stfmr, H, V, p0=p0, maxfev=10000, bounds=bounds)
    V_sym_opt, V_asym_opt, H_r_opt, dH_opt, B_opt, C_opt = opt
    V_sym_err, V_asym_err, H_r_err, dH_err, B_err, C_err = [
        float(np.sqrt(variance)) if np.isfinite(variance) and variance >= 0 else None
        for variance in np.diag(covariance)
    ]

    V_fit = stfmr(H, *opt)
    rmse = np.sqrt(np.mean((V - V_fit) ** 2))

    names = ["Vs", "Va", "Hr", "dH", "B", "C"]
    rows = _build_fit_rows(names, p0, opt, bounds)

    return {
        "method": method,
        "rmse": rmse,
        "params": {
            "Vs": V_sym_opt,
            "Va": V_asym_opt,
            "Hr": H_r_opt,
            "dH": dH_opt,
            "B": B_opt,
            "C": C_opt,
        },
        "errors": {
            "Vs": V_sym_err,
            "Va": V_asym_err,
            "Hr": H_r_err,
            "dH": dH_err,
            "B": B_err,
            "C": C_err,
        },
        "rows": rows,
    }


# ---- Helpers privados

def _get_bounds(a, b):
    return min(a, b), max(a, b)


def _build_fit_rows(names, p0, opt, bounds):
    rows = []
    for i, name in enumerate(names):
        lo = bounds[0][i]
        hi = bounds[1][i]
        p0_val = p0[i]
        opt_val = opt[i]

        scale = map_units[name]["scale"] ** -1
        unit = map_units[name]["unit"]

        rows.append({
            "name": name,
            "unit": unit,
            "lo": None if np.isinf(lo) else lo * scale,
            "p0": p0_val * scale,
            "opt": opt_val * scale,
            "hi": None if np.isinf(hi) else hi * scale,
            "ok": bool(lo <= opt_val <= hi),
        })
    return rows
