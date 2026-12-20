"""Clean frequency-sweep ST-FMR sample model."""

import json
import os

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

from PythonSTFMR.constants import e, h_bar, m_e, mu0
from PythonSTFMR.fitting import fit_stfmr
from PythonSTFMR.frequency.sample.latex import FreqSampleLatex
from PythonSTFMR.frequency.sample.report import write_optimization_report
from PythonSTFMR.frequency.sample.visualize import FreqSampleVisualize
from PythonSTFMR.mappings import map_Ms, map_alphaFMR, map_g


class FreqSample:
    """In-memory frequency-sweep sample initialized with __info__.json, sweeps, fits, and physics."""

    def __init__(self, name):
        self.name               = name
        self.work_dir           = os.path.join("DatosV2", "Frecuencia", name)

        self.info               = {}
        self.props              = {}
        self.sweeps             = {}
        self.active_frequencies = []
        self.fits               = {}
        self.physics            = {}
        self.visualize          = FreqSampleVisualize(self)
        self.latex              = FreqSampleLatex(self)

        self._load_info()
        self._build_props()
        self._load_sweeps()
        self._calc()

    # ---- Helpers privados

    def _load_info(self):
        """
        Estructura esperada de __info__.json:
        {
            "etiqueta"            : "Py(12.0)/W(3) - 11.00 dBm",
            "estructura"          : "Py12W3",
            "fm"                  : "Py",
            "hm"                  : "W",
            "fm_grosor"           : 1.2e-08,
            "hm_grosor"           : 3e-09,
            "potencia_dbm"        : 11,
            "parametros"          : {
                "barra"       : "B",
                "resistencia" : 276,
                "angulo"      : 45,
                "mod_freq_hz" : 1000
            },
            "excluded_frequencies": {"8.5e9": "Razón...", ...},
            "review_done"         : false
        }
        """
        info_path = os.path.join(self.work_dir, "__info__.json")
        with open(info_path, "r", encoding="utf-8") as f:
            self.info = json.load(f)

    def _build_props(self):
        estructura = self.info["estructura"]
        g          = map_g[estructura]
        gamma_e    = g * e / (2 * m_e)
        gamma      = gamma_e / (2 * np.pi)
        ms         = map_Ms[estructura]

        self.props = {
            "g"       : g,
            "gamma_e" : gamma_e,
            "gamma"   : gamma,
            "alphaFMR": map_alphaFMR[estructura],
            "Ms"      : ms,
            "Ms_T"    : ms * mu0,
        }

    def _load_sweeps(self):
        loaded = {}
        for fname in os.listdir(self.work_dir):
            if not fname.endswith(".csv"):
                continue

            freq      = float(fname.split("_")[-2])
            full_path = os.path.join(self.work_dir, fname)
            data      = pd.read_csv(full_path)

            H = data["Field (T)"].to_numpy()
            V = data["Vstfmr (V)"].to_numpy()

            mask_p = H > 0
            mask_m = H < 0

            loaded[freq] = {
                "path": full_path,
                "H"   : H,
                "V"   : V,
                "+H"  : H[mask_p],
                "+V"  : V[mask_p],
                "-H"  : H[mask_m],
                "-V"  : V[mask_m],
            }

        self.sweeps = dict(sorted(loaded.items(), key=lambda item: item[0]))

    def _calc(self):
        excluded                = {float(f) for f in self.info.get("excluded_frequencies", {})}
        broken                  = {float(f) for f in self.info.get("broken", {})}
        self.active_frequencies = [f for f in self.sweeps.keys() if f not in excluded and f not in broken]
        self._calc_fits()
        self._calc_physics()
        write_optimization_report(self)

    def _calc_fits(self):
        self.fits = {}

        for freq in self.active_frequencies:
            sweep           = self.sweeps[freq]
            self.fits[freq] = {}
            for side in self.get_available_sides(freq):
                H = sweep[f"{side}H"]
                V = sweep[f"{side}V"]
                self.fits[freq][side] = fit_stfmr(
                    H,
                    V,
                    freq,
                    side,
                    mode    = "caso1",
                    m_eff   = self.props["Ms_T"],
                    gamma   = self.props["gamma"],
                )

    def _calc_physics(self):
        self.physics = {}
        if len(self.active_frequencies) < 2:
            return

        gamma = self.props["gamma"]
        ms    = self.props["Ms"]
        t_fm  = self.info["fm_grosor"]
        t_hm  = self.info["hm_grosor"]

        sides = self.get_available_sides(self.active_frequencies[0])
        for side in sides:
            fits_side = []
            dH_list   = []
            Hr_list   = []

            for freq in self.active_frequencies:
                if side not in self.fits[freq]:
                    continue
                p = self.fits[freq][side]["params"]
                fits_side.append((freq, p))
                dH_list.append(p["dH"])
                Hr_list.append(p["Hr"])

            if len(fits_side) < 2:
                continue

            f_arr  = np.asarray([freq for freq, _ in fits_side])
            dH_arr = np.asarray(dH_list)
            Hr_arr = np.asarray(Hr_list)

            # 1. Linewidth: dH(f) = dH0 + (alpha / gamma) * f
            def linewidth(f, alpha, dH0):
                return dH0 + (alpha / gamma) * f

            opt_lw, cov_lw     = curve_fit(linewidth, f_arr, dH_arr, p0=[0.1, np.min(dH_arr)])
            alpha_opt, dH0_opt = opt_lw[0], opt_lw[1]
            alpha_err          = np.sqrt(cov_lw[0, 0])
            dH0_err            = np.sqrt(cov_lw[1, 1])

            # 2. Kittel: f(Hr) = mu0 * gamma * sqrt(Hr * (Hr + M_eff))
            def kittel(hr_a, m_eff):
                return mu0 * np.sqrt(hr_a * (hr_a + m_eff)) * gamma

            opt_kt, cov_kt = curve_fit(kittel, np.abs(Hr_arr) / mu0, f_arr, p0=[0.1])
            m_eff_opt      = opt_kt[0]
            m_eff_err      = np.sqrt(cov_kt[0, 0])

            # 3. SHE angle per frequency and global mean
            she_by_freq = {}
            for freq, p in fits_side:
                hr_abs            = abs(p["Hr"])
                rel_sa            = p["Vs"] / p["Va"]
                coef_sa           = e * mu0 * ms * t_hm * t_fm * np.sqrt(1 + (mu0 * m_eff_opt / hr_abs)) / h_bar
                she_by_freq[freq] = rel_sa * coef_sa

            she_arr  = np.asarray(list(she_by_freq.values()))
            she_mean = she_arr.mean()
            she_err  = she_arr.std(ddof=1)

            self.physics[side] = {
                "alpha"           : alpha_opt,
                "alpha_err"       : alpha_err,
                "dH0"             : dH0_opt,
                "dH0_err"         : dH0_err,
                "M_eff"           : m_eff_opt,
                "M_eff_err"       : m_eff_err,
                "sheAngle"        : she_mean,
                "sheAngle_err"    : she_err,
                "inv_sheAngle"    : (1 / she_mean) if she_mean != 0 else "Divided By Zero",
                "inv_sheAngle_err": (she_err / (she_mean**2)) if she_mean != 0 else "Divided By Zero",
                "sheAngle_by_freq": she_by_freq,
            }

    # ---- Api

    def get_frequencies(self):
        """Return sorted list of all available measurement frequencies in Hz."""
        return list(self.sweeps.keys())

    def get_active_frequencies(self):
        """Return sorted list of currently included frequencies in Hz."""
        return list(self.active_frequencies)

    def get_available_sides(self, freq):
        """Return available magnetic field sweep sides ('+', '-') for a frequency."""
        sweep = self.sweeps[float(freq)]
        sides = []
        if len(sweep["+H"]) >= 25:
            sides.append("+")
        if len(sweep["-H"]) >= 25:
            sides.append("-")
        return sides

    def recalc(self):
        """Reload __info__.json and recompute fits and global physics."""
        self._load_info()
        self._build_props()
        self._calc()
