"""Multi-sample frequency-sweep ST-FMR analyzer."""

from collections import defaultdict
import os
import re

import numpy as np

from PythonSTFMR.frequency.analyzer.latex import FreqAnalyzerLatex
from PythonSTFMR.frequency.analyzer.report import write_analyzer_report
from PythonSTFMR.frequency.analyzer.visualize import FreqAnalyzerVisualize
from PythonSTFMR.frequency.sample import FreqSample


PARAMETERS = {
    "alpha": {
        "symbol"    : r"\alpha",
        "unit"      : r"",
        "x_key"     : "fm_grosor",
        "x_scale"   : 1e9,
        "x_symbol"  : r"t_{\mathrm{FM}}",
        "x_unit"    : r"(\mathrm{nm})",
        "y_scale"   : 1.0,
        "group_side": "both",
    },
    "M_eff": {
        "symbol"    : r"M_{\mathrm{eff}}",
        "unit"      : r"(\mathrm{kA/m})",
        "x_key"     : "fm_grosor",
        "x_scale"   : 1e9,
        "x_symbol"  : r"t_{\mathrm{FM}}",
        "x_unit"    : r"(\mathrm{nm})",
        "y_scale"   : 1e-3,
        "group_side": "both",
    },
    "sheAngle": {
        "symbol"    : r"\theta_{\mathrm{SHE}}",
        "unit"      : r"",
        "x_key"     : "fm_grosor",
        "x_scale"   : 1e9,
        "x_symbol"  : r"t_{\mathrm{FM}}",
        "x_unit"    : r"(\mathrm{nm})",
        "y_scale"   : 1.0,
        "group_side": "+",
    },
    "inv_sheAngle": {
        "symbol"    : r"\theta_{\mathrm{SHE}}^{-1}",
        "unit"      : r"",
        "x_key"     : "fm_grosor",
        "x_scale"   : 1e-9,
        "x_symbol"  : r"t_{\mathrm{FM}}^{-1}",
        "x_unit"    : r"(\mathrm{nm}^{-1})",
        "y_scale"   : 1.0,
        "group_side": "+",
        "inv_x"     : True,
    },
}


class FreqAnalyzer:
    """Loads all active FreqSample instances in DatosV2/Frecuencia and computes global trends."""

    PARAMETERS = PARAMETERS

    def __init__(self):
        self.base_dir         = os.path.join("DatosV2", "Frecuencia")
        self.active_names     = []
        self.samples          = []
        self.series           = {}
        self.grouped          = {}
        self.div_zero_entries = []

        self.visualize = FreqAnalyzerVisualize(self)
        self.latex     = FreqAnalyzerLatex(self)

        self._discover_samples()
        self._load_samples()
        self._calc()

    # ---- Helpers privados

    @staticmethod
    def _sort_key(name):
        m = re.search(r"Py([\d.]+)W.*?(-?\d+)dBm", name)
        if not m:
            return (0.0, 0, name)
        return (float(m.group(1)), -int(m.group(2)), name)

    def _discover_samples(self):
        self.active_names = sorted(
            [
                n for n in os.listdir(self.base_dir)
                if os.path.isfile(os.path.join(self.base_dir, n, "__info__.json"))
            ],
            key=self._sort_key,
        )

    def _load_samples(self):
        samples = [FreqSample(name) for name in self.active_names]
        samples.sort(key=lambda s: (float(s.info["fm_grosor"]), -float(s.info.get("potencia_dbm", 0)), s.name))
        self.samples      = samples
        self.active_names = [s.name for s in samples]

    def _calc(self):
        self._calc_series()
        self._calc_grouped()
        write_analyzer_report(self)

    def _calc_series(self):
        self.series           = {}
        self.div_zero_entries = []

        for param, meta in self.PARAMETERS.items():
            by_side = {
                "-": {"x": [], "y": [], "err": [], "labels": [], "names": []},
                "+": {"x": [], "y": [], "err": [], "labels": [], "names": []},
            }
            for sample in self.samples:
                info   = sample.info
                params = info.get("parametros", {})
                label  = f"{params.get('barra', '?')} - {params.get('angulo', '?')}° - {info.get('potencia_dbm', 0):.1f} dBm"
                raw_x  = float(info[meta["x_key"]])
                x_val  = (1.0 / raw_x) * meta["x_scale"] if meta.get("inv_x") else raw_x * meta["x_scale"]

                for side in ("-", "+"):
                    if side not in sample.physics:
                        continue
                    ph  = sample.physics[side]
                    val = ph[param]
                    err = ph[f"{param}_err"]
                    if isinstance(val, str) or isinstance(err, str):
                        if param == "inv_sheAngle":
                            self.div_zero_entries.append((sample.name, side))
                        continue

                    by_side[side]["x"].append(x_val)
                    by_side[side]["y"].append(float(val) * meta["y_scale"])
                    by_side[side]["err"].append(float(err) * meta["y_scale"])
                    by_side[side]["labels"].append(f"{label} ({side})")
                    by_side[side]["names"].append(sample.name)

            self.series[param] = by_side

    def _calc_grouped(self):
        self.grouped = {}
        for param, meta in self.PARAMETERS.items():
            side_mode = meta["group_side"]
            by_side   = self.series[param]

            if side_mode in ("+", "-"):
                xs     = by_side[side_mode]["x"]
                ys     = by_side[side_mode]["y"]
                source = f"lado {side_mode}"
            else:
                xs     = by_side["-"]["x"] + by_side["+"]["x"]
                ys     = by_side["-"]["y"] + by_side["+"]["y"]
                source = "lados + y -"

            buckets = defaultdict(list)
            for x, y in zip(xs, ys):
                buckets[round(x, 8)].append(y)

            x_out, mean_out, err_out, n_out = [], [], [], []
            for x in sorted(buckets.keys()):
                arr = np.asarray(buckets[x], dtype=float)
                x_out.append(x)
                mean_out.append(float(arr.mean()))
                err_out.append(float(arr.std(ddof=1)) if len(arr) > 1 else 0.0)
                n_out.append(int(len(arr)))

            self.grouped[param] = {
                "x"     : x_out,
                "y"     : mean_out,
                "err"   : err_out,
                "count" : n_out,
                "source": source,
            }

    # ---- Api

    def get_reference_series(self, param):
        """Return (x_list, y_list, tex_label) of mapped reference values for 'alpha' or 'M_eff'."""
        if param == "alpha":
            ref_map = {round(float(s.info["fm_grosor"]) * 1e9, 8): float(s.props["alphaFMR"]) for s in self.samples}
            label   = r"$\alpha_{\mathrm{FMR}}\ \mathrm{(ref)}$"
        elif param == "M_eff":
            ref_map = {round(float(s.info["fm_grosor"]) * 1e9, 8): float(s.props["Ms"]) * 1e-3 for s in self.samples}
            label   = r"$M_s\ \mathrm{(ref)}$"
        else:
            return None

        xs = sorted(ref_map.keys())
        ys = [ref_map[x] for x in xs]
        return xs, ys, label

    def recalc(self):
        """Reload samples and recompute global trends."""
        self._discover_samples()
        self._load_samples()
        self._calc()
