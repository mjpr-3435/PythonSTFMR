"""Clean current-sweep ST-FMR sample model."""

import json
import os

import numpy as np
import pandas as pd

from PythonSTFMR.constants import e, m_e, mu0
from PythonSTFMR.fitting import fit_stfmr
from PythonSTFMR.mappings import map_Ms, map_alphaFMR, map_g
from PythonSTFMR.current.latex import CurrentSampleLatex
from PythonSTFMR.current.report import write_current_report
from PythonSTFMR.current.visualize import CurrentSampleVisualize


class CurrentSample:
    """In-memory current-sweep sample initialized with __info__.json, sweeps, fits, and summary stats."""

    def __init__(self, name):
        self.name            = name
        self.work_dir        = os.path.join("DatosV2", "Corriente", name)

        self.info            = {}
        self.props           = {}
        self.sweeps          = {}
        self.active_currents = []
        self.fits            = {}
        self.physics         = {}
        self.visualize       = CurrentSampleVisualize(self)
        self.latex           = CurrentSampleLatex(self)

        self._load_info()
        self._build_props()
        self._load_sweeps()
        self._calc()

    # ---- Helpers privados

    def _load_info(self):
        info_path = os.path.join(self.work_dir, "__info__.json")
        with open(info_path, "r", encoding="utf-8") as f:
            self.info = json.load(f)

    def _build_props(self):
        estructura = self.info["estructura"]
        g          = map_g[estructura]
        gamma_e    = g * e / (2 * m_e)
        gamma      = gamma_e / (2 * np.pi)
        ms         = map_Ms[estructura]
        freq_hz    = float(self.info["frecuencia_ghz"]) * 1e9

        self.props = {
            "g"       : g,
            "gamma_e" : gamma_e,
            "gamma"   : gamma,
            "alphaFMR": map_alphaFMR[estructura],
            "Ms"      : ms,
            "Ms_T"    : ms * mu0,
            "freq_hz" : freq_hz,
        }

    def _load_sweeps(self):
        loaded = {}
        for fname in os.listdir(self.work_dir):
            if not fname.endswith(".csv"):
                continue

            current   = float(fname.split("_")[-2])
            full_path = os.path.join(self.work_dir, fname)
            data      = pd.read_csv(full_path)

            H      = data["Field (T)"].to_numpy()
            V      = data["Vstfmr (V)"].to_numpy()
            mask_p = H > 0
            mask_m = H < 0

            loaded[current] = {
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
        excluded             = {round(float(c), 9) for c in self.info.get("excluded_currents", {})}
        broken               = {round(float(c), 9) for c in self.info.get("broken", {})}
        self.active_currents = [c for c in self.sweeps.keys() if round(c, 9) not in excluded and round(c, 9) not in broken]
        self._calc_fits()
        self._calc_physics()
        write_current_report(self)

    def _calc_fits(self):
        self.fits = {}
        freq_hz   = self.props["freq_hz"]

        for current in self.active_currents:
            sweep              = self.sweeps[current]
            self.fits[current] = {}
            for side in self.get_available_sides(current):
                H = sweep[f"{side}H"]
                V = sweep[f"{side}V"]
                self.fits[current][side] = fit_stfmr(
                    H,
                    V,
                    freq_hz,
                    side,
                    mode    = "caso2",
                    m_eff   = self.props["Ms_T"],
                    gamma   = self.props["gamma"],
                )

    def _calc_physics(self):
        self.physics = {}
        if not self.active_currents:
            return

        freq_hz = self.props["freq_hz"]
        m_eff_t = self.props["Ms_T"]
        gamma   = self.props["gamma"]

        for side in ("+", "-"):
            hr_list = []
            dh_list = []
            for current in self.active_currents:
                if side not in self.fits.get(current, {}):
                    continue
                p = self.fits[current][side]["params"]
                hr_list.append(p["Hr"])
                dh_list.append(p["dH"])

            if not hr_list:
                continue

            hr_arr    = np.asarray(hr_list, dtype=float)
            dh_arr    = np.asarray(dh_list, dtype=float)
            sign      = 1.0 if side == "+" else -1.0
            hr_kittel = sign * (-m_eff_t + np.sqrt(m_eff_t**2 + 4 * (freq_hz / gamma) ** 2)) / 2

            self.physics[side] = {
                "Hr_kittel": float(hr_kittel),
                "Hr_mean"  : float(hr_arr.mean()),
                "Hr_err"   : float(hr_arr.std(ddof=1)) if len(hr_arr) > 1 else 0.0,
                "dH_mean"  : float(dh_arr.mean()),
                "dH_err"   : float(dh_arr.std(ddof=1)) if len(dh_arr) > 1 else 0.0,
            }

    # ---- Api

    def get_currents(self):
        """Return sorted list of all available DC currents in A."""
        return list(self.sweeps.keys())

    def get_active_currents(self):
        """Return sorted list of currently included DC currents in A."""
        return list(self.active_currents)

    def get_available_sides(self, current):
        """Return available magnetic field sweep sides ('+', '-') for a current."""
        sweep = self.sweeps[float(current)]
        sides = []
        if len(sweep["+H"]) >= 25:
            sides.append("+")
        if len(sweep["-H"]) >= 25:
            sides.append("-")
        return sides

    def recalc(self):
        """Reload __info__.json and recompute fits, summary stats, and report."""
        self._load_info()
        self._build_props()
        self._calc()
