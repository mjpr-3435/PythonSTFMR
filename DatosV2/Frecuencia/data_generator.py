"""Generador de datasets sintéticos ST-FMR (barrido en frecuencia) para demostración y pruebas.

Genera 6 muestras sintéticas realistas a partir de parámetros físicos conocidos
(M_eff, M_s, alpha, theta_SHE, dH0, g) con ruido gaussiano, offset DC aleatorio
(10-20% de la amplitud pico-mediana), deriva lineal sutil con el campo magnético
y anomalías intencionales de laboratorio (inversión de polaridad del lock-in,
saturación y barridos de puro ruido) registradas en `synthetic_ground_truth.json`.
"""

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from PythonSTFMR.constants import e, h_bar, m_e, mu0
from PythonSTFMR.physics import stfmr

# Lista de 6 muestras sintéticas objetivo (ground truth).
# `estructura`, `sample_name` y `etiqueta` se generan automáticamente a partir de estos valores.
SAMPLES = [
    {
        "fm": "Py", "hm": "W", "fm_grosor_m": 6.0e-9, "hm_grosor_m": 3.0e-9, "potencia_dbm": 10.0,
        "M_s_A_per_m": 7.20e5, "M_eff_A_per_m": 6.60e5, "alpha": 0.016, "theta_SHE": -0.15,
        "dH0_T": 1.8e-3, "g_factor": 2.10, "freq_range_GHz": [6.0, 16.0, 0.5],
        "field_range_T": [-0.250, 0.250], "seed": 42,
    },
    {
        "fm": "Py", "hm": "W", "fm_grosor_m": 8.0e-9, "hm_grosor_m": 3.0e-9, "potencia_dbm": 10.0,
        "M_s_A_per_m": 7.60e5, "M_eff_A_per_m": 7.10e5, "alpha": 0.0135, "theta_SHE": -0.145,
        "dH0_T": 1.6e-3, "g_factor": 2.10, "freq_range_GHz": [6.0, 16.0, 0.5],
        "field_range_T": [-0.250, 0.250], "seed": 43,
    },
    {
        "fm": "Py", "hm": "W", "fm_grosor_m": 10.0e-9, "hm_grosor_m": 3.0e-9, "potencia_dbm": 10.0,
        "M_s_A_per_m": 8.00e5, "M_eff_A_per_m": 7.50e5, "alpha": 0.0115, "theta_SHE": -0.14,
        "dH0_T": 1.5e-3, "g_factor": 2.10, "freq_range_GHz": [6.0, 16.0, 0.5],
        "field_range_T": [-0.250, 0.250], "seed": 44,
    },
    {
        "fm": "Py", "hm": "W", "fm_grosor_m": 12.0e-9, "hm_grosor_m": 3.0e-9, "potencia_dbm": 12.0,
        "M_s_A_per_m": 8.40e5, "M_eff_A_per_m": 7.90e5, "alpha": 0.0105, "theta_SHE": -0.135,
        "dH0_T": 1.4e-3, "g_factor": 2.09, "freq_range_GHz": [6.0, 16.0, 0.5],
        "field_range_T": [-0.250, 0.250], "seed": 45, "invert_h_global": True,
    },
    {
        "fm": "Py", "hm": "W", "fm_grosor_m": 15.0e-9, "hm_grosor_m": 4.0e-9, "potencia_dbm": 12.0,
        "M_s_A_per_m": 9.20e5, "M_eff_A_per_m": 8.70e5, "alpha": 0.011, "theta_SHE": -0.13,
        "dH0_T": 1.5e-3, "g_factor": 2.08, "freq_range_GHz": [6.0, 16.0, 0.5],
        "field_range_T": [-0.250, 0.250], "seed": 46,
    },
    {
        "fm": "Py", "hm": "W", "fm_grosor_m": 18.0e-9, "hm_grosor_m": 5.0e-9, "potencia_dbm": 13.0,
        "M_s_A_per_m": 10.00e5, "M_eff_A_per_m": 9.50e5, "alpha": 0.012, "theta_SHE": -0.13,
        "dH0_T": 1.5e-3, "g_factor": 2.08, "freq_range_GHz": [6.0, 16.0, 0.5],
        "field_range_T": [-0.250, 0.250], "seed": 47,
    },
]


def _resolve_ground_truth(gt):
    """Deriva automáticamente `estructura`, `sample_name` y `etiqueta` desde los parámetros físicos."""
    resolved = dict(gt)
    fm = resolved["fm"]
    hm = resolved["hm"]
    fm_nm = resolved["fm_grosor_m"] * 1e9
    hm_nm = resolved["hm_grosor_m"] * 1e9
    pot = resolved["potencia_dbm"]

    estructura = f"{fm}{fm_nm:g}{hm}{hm_nm:g}"
    resolved["estructura"] = estructura
    resolved["sample_name"] = f"Demo. {estructura}-{pot:g}dBm"
    resolved["etiqueta"] = f"{fm}({fm_nm:.1f})/{hm}({hm_nm:g}) - {pot:.2f} dBm (Sintética)"
    return resolved


def kittel_hr(freq_hz, g, m_eff):
    """Resuelve la ecuación de Kittel f = (gamma / 2pi) * mu0 * sqrt(Hr * (Hr + M_eff)) para Hr [T]."""
    gamma = g * e / (2.0 * m_e)
    omega = 2.0 * np.pi * freq_hz
    c = (omega / gamma) ** 2
    mu0_meff = mu0 * m_eff
    return 0.5 * (-mu0_meff + np.sqrt(mu0_meff**2 + 4.0 * c))


def linewidth_dh(freq_hz, g, alpha, dh0_t):
    """Calcula el semiancho a media altura dH [T] de la resonancia ST-FMR."""
    gamma = g * e / (2.0 * m_e)
    return dh0_t + (2.0 * np.pi * alpha / gamma) * freq_hz


def generate_sample(
    gt_raw,
    base_dir=None,
    p_invert=0.10,
    p_saturated=0.06,
    p_noise_only=0.06,
    ensure_all_anomalies=False,
):
    """Genera una muestra sintética completa con __info__.json y `synthetic_ground_truth.json`."""
    gt = _resolve_ground_truth(gt_raw)
    rng = np.random.default_rng(gt["seed"])

    if base_dir is None:
        base_dir = Path(__file__).resolve().parent

    sample_dir = Path(base_dir) / gt["sample_name"]
    if sample_dir.exists():
        shutil.rmtree(sample_dir)
    sample_dir.mkdir(parents=True, exist_ok=True)

    f_min, f_max, f_step = gt["freq_range_GHz"]
    freqs_ghz = np.arange(f_min, f_max + 1e-9, f_step)
    H = np.linspace(gt["field_range_T"][0], gt["field_range_T"][1], 501)

    # Asignación aleatoria de anomalías (pueden combinarse varios fenómenos en un mismo barrido)
    anomalies = {}
    for f_ghz in freqs_ghz:
        tags = []
        if rng.random() < p_invert:
            tags.append("lock_in_inversion")
        if rng.random() < p_saturated:
            tags.append("saturated")
        if rng.random() < p_noise_only:
            tags.append("noise_only")
        if tags:
            anomalies[f"{f_ghz:g} GHz"] = tags

    if ensure_all_anomalies:
        for tag, fallback in [("lock_in_inversion", "8.5 GHz"), ("saturated", "11.5 GHz"), ("noise_only", "14.5 GHz")]:
            if not any(tag in v for v in anomalies.values()):
                anomalies.setdefault(fallback, []).append(tag)

    manifest_sweeps = {}
    t_base = 1762500000.0

    for idx, f_ghz in enumerate(freqs_ghz):
        freq_hz = float(f_ghz * 1e9)
        f_label = f"{f_ghz:g} GHz"
        tags = anomalies.get(f_label, [])

        hr_t = kittel_hr(freq_hz, gt["g_factor"], gt["M_eff_A_per_m"])
        dh_t = linewidth_dh(freq_hz, gt["g_factor"], gt["alpha"], gt["dH0_T"])

        # Detección física natural: si el pico cae cerca o más allá del límite ±H_max, queda cortado
        h_max = gt["field_range_T"][1]
        if hr_t + 1.5 * dh_t > h_max and "incomplete_peak" not in tags:
            tags = list(tags) + ["incomplete_peak"]

        # Relación Vs/Va coherente con theta_SHE
        prefactor = (e * mu0 * gt["M_s_A_per_m"] * gt["fm_grosor_m"] * gt["hm_grosor_m"]) / h_bar
        sqrt_factor = np.sqrt(1.0 + (mu0 * gt["M_eff_A_per_m"]) / hr_t)
        ratio_vs_va = gt["theta_SHE"] / (prefactor * sqrt_factor)

        # Amplitud realista (~10-15 uV) con variación suave en frecuencia
        va_pos = (12.0e-6) * (1.0 - 0.025 * (f_ghz - 6.0)) * rng.uniform(0.92, 1.08)
        vs_pos = ratio_vs_va * va_pos

        if "noise_only" in tags:
            vs_pos *= rng.uniform(0.01, 0.04)
            va_pos *= rng.uniform(0.01, 0.04)

        # Resonancias en +H y -H (señal ST-FMR total impar en H: Vs cambia de signo y Va conserva signo)
        sig_pos = stfmr(H, vs_pos, va_pos, hr_t, dh_t, 0.0, 0.0, extras=False)
        sig_neg = stfmr(H, -vs_pos, va_pos, -hr_t, dh_t, 0.0, 0.0, extras=False)
        signal = sig_pos + sig_neg

        # Referencia de escala: (máximo - mediana), invariante ante offset DC
        amp_ref = max(float(np.max(signal) - np.median(signal)), 8.0e-6)

        # Offset DC aleatorio entre 10% y 20% de (máximo - mediana)
        offset_sign = rng.choice([-1.0, 1.0])
        offset_c = offset_sign * rng.uniform(0.10, 0.20) * amp_ref

        # Deriva lineal sutil y aleatoria con el campo magnético (B * H)
        drift_b = rng.uniform(-0.15, 0.15) * amp_ref / 0.250

        # Ruido gaussiano realista (~2.5% de la amplitud)
        noise_sigma = (0.025 if "noise_only" not in tags else 0.06) * amp_ref
        noise = rng.normal(0.0, noise_sigma, size=H.shape)

        v_total = signal + drift_b * H + offset_c + noise

        # Aplicación de errores simulados de laboratorio:
        # - `noise_only` -> se clasifica automáticamente como `broken` en __info__.json
        # - `saturated` (sin `noise_only`) -> se clasifica como `excluded_frequencies`
        # - `lock_in_inversion` -> se registra en `v_inverted` (ya corregida en el CSV,
        #   simulando el resultado tras pasar por ExploracionRawSweepV2.ipynb)
        if "saturated" in tags:
            clip_level = 0.35 * np.max(np.abs(v_total))
            v_total = np.clip(v_total, -clip_level, clip_level) + rng.normal(0.0, 0.01 * amp_ref, size=H.shape)

        v_y = rng.normal(0.0, 0.005 * amp_ref, size=H.shape)
        timestamps = t_base + idx * 1500.0 + np.arange(len(H)) * 2.5

        invert_h_global = bool(gt.get("invert_h_global", False))
        # Si la muestra tenía orientación H invertida, se guarda corregida y marcada
        # con `h_inverted: true` (en ExploracionRawFullV2 el modo "Original" muestra la inversión).
        field_out = np.round(H, 6)
        angle_out = 135.0 if invert_h_global else 45.0

        df = pd.DataFrame({
            "Field (T)": field_out,
            "Vstfmr (V)": v_total,
            "Vstfmr_y (V)": v_y,
            "Frequency(Hz)": freq_hz,
            "Power(dBm)": gt["potencia_dbm"],
            "Time stamp": timestamps,
            "Angle": angle_out,
            "sensitivity": 13.0,
        })

        csv_name = f"Vstfmr_vs_H_{int(freq_hz)}_.csv"
        df.to_csv(sample_dir / csv_name, index=False)

        if tags:
            manifest_sweeps[f_label] = {
                "file": csv_name,
                "frequency_hz": freq_hz,
                "freq_key": f"{f_ghz:g}e9",
                "anomalies": tags,
                "expected_Hr_mT": round(hr_t * 1e3, 3),
                "expected_dH_mT": round(dh_t * 1e3, 3),
            }

    invert_h_global = bool(gt.get("invert_h_global", False))
    global_anomalies = ["h_inverted_orientation"] if invert_h_global else []

    # Clasificación automática en `broken`, `excluded_frequencies` y `v_inverted`
    broken_map = {}
    excluded_map = {}
    v_inverted_list = []

    for f_lbl, meta in sorted(manifest_sweeps.items(), key=lambda kv: kv[1]["frequency_hz"]):
        fkey = meta["freq_key"]
        tags = meta["anomalies"]
        if "lock_in_inversion" in tags:
            v_inverted_list.append(fkey)
        if "noise_only" in tags:
            reason = "Sin señal útil (puro ruido)"
            if "saturated" in tags:
                reason += " y saturada"
            broken_map[fkey] = reason
        elif "incomplete_peak" in tags:
            broken_map[fkey] = "El pico de resonancia no está completo (fuera del rango ±250 mT)"
        elif "saturated" in tags:
            excluded_map[fkey] = "Señal saturada / distorsionada en el pico"

    info = {
        "etiqueta": gt["etiqueta"],
        "estructura": gt["estructura"],
        "fm": gt["fm"],
        "hm": gt["hm"],
        "fm_grosor": gt["fm_grosor_m"],
        "hm_grosor": gt["hm_grosor_m"],
        "potencia_dbm": gt["potencia_dbm"],
        "parametros": {
            "barra": "A",
            "resistencia": 250,
            "angulo": 135 if invert_h_global else 45,
            "mod_freq_hz": 1000,
        },
        "excluded_frequencies": excluded_map,
        "v_inverted": v_inverted_list,
        "broken": broken_map,
        "h_inverted": invert_h_global,
        "review_done": True,
    }
    with open(sample_dir / "__info__.json", "w", encoding="utf-8") as f:
        json.dump(info, f, indent=4, ensure_ascii=False)

    manifest = {
        "ground_truth": gt,
        "global_anomalies": global_anomalies,
        "injected_anomalies": manifest_sweeps,
    }
    with open(sample_dir / "synthetic_ground_truth.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=4, ensure_ascii=False)

    return sample_dir, len(freqs_ghz), global_anomalies, manifest_sweeps


def generate_all(base_dir=None):
    """Genera todas las muestras definidas en `SAMPLES` sin borrar otras carpetas existentes."""
    for idx, gt_raw in enumerate(SAMPLES):
        sample_dir, n_sweeps, global_anoms, anomalies = generate_sample(
            gt_raw,
            base_dir=base_dir,
            ensure_all_anomalies=(idx == len(SAMPLES) - 1),
        )
        parts = []
        if global_anoms:
            parts.append(f"GLOBAL[{'+'.join(global_anoms)}]")
        for k, v in sorted(anomalies.items(), key=lambda kv: kv[1]["frequency_hz"]):
            parts.append(f"{k} [{'+'.join(v['anomalies'])}]")
        summary = ", ".join(parts) or "sin anomalías"
        print(f"- {sample_dir.name} ({n_sweeps} barridos) -> {summary}")


if __name__ == "__main__":
    generate_all()
