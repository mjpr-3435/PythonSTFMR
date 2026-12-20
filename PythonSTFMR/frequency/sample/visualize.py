"""Visualization helper for FreqSample using thesis Matplotlib styling."""

import os
import shutil

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
import numpy as np

from PythonSTFMR.constants import mu0
from PythonSTFMR.physics import stfmr, stfmr_A, stfmr_S
from PythonSTFMR.plotting import applyMatplotlibStyle, build_plasma_colors


_PARAM_SPECS = {
    "Vs"   : (r"$V_S\ (\mu\mathrm{V})$",    1e6, lambda p: p["Vs"]),
    "Va"   : (r"$V_A\ (\mu\mathrm{V})$",    1e6, lambda p: p["Va"]),
    "Hr"   : (r"$\mu_0 H_r\ (\mathrm{mT})$", 1e3, lambda p: p["Hr"]),
    "dH"   : (r"$\Delta H\ (\mathrm{mT})$",  1e3, lambda p: p["dH"]),
    "Vs/Va": (r"$V_S / V_A$",               1.0, lambda p: p["Vs"] / p["Va"]),
}

_SIDE_STYLE = {
    "+": {"marker": "^", "linestyle": "-",  "color": "#1F77B4", "label": r"$+H$"},
    "-": {"marker": "v", "linestyle": "--", "color": "#D62728", "label": r"$-H$"},
}


class FreqSampleVisualize:
    """Matplotlib visualizer and .jpg exporter for a computed FreqSample."""

    def __init__(self, sample):
        self.sample = sample
        applyMatplotlibStyle()

    # ---- Helpers privados

    def _resolve_sides(self, side):
        if side == "both":
            return ("+", "-")
        if side in ("+", "-"):
            return (side,)
        raise ValueError(f"Invalid side '{side}'. Expected '+', '-', or 'both'.")

    def _setup_axes(self, ax, xlabel, ylabel, subtitle=""):
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        etiqueta = (self.sample.info.get("etiqueta") or self.sample.name).replace("dBm", r"\mathrm{dBm}")
        if subtitle:
            sub_tex = subtitle.replace(" ", r"\ ")
            title   = rf"${etiqueta}\ -\ \mathrm{{{sub_tex}}}$"
        else:
            title = rf"${etiqueta}$"
        ax.set_title(title)

    def _apply_legend(self, ax, fontsize=None):
        if ax.get_legend_handles_labels()[1]:
            kwargs = {"bbox_to_anchor": (1.02, 0.5), "loc": "center left", "frameon": False}
            if fontsize is not None:
                kwargs["fontsize"] = fontsize
            ax.legend(**kwargs)

    def _new_figure(self, xlabel, ylabel, subtitle="", figsize=(18, 10)):
        fig, ax = plt.subplots(figsize=figsize)
        self._setup_axes(ax, xlabel, ylabel, subtitle)
        return fig, ax

    def _finish_figure(self, fig, ax, legend_fontsize=None):
        self._apply_legend(ax, fontsize=legend_fontsize)
        fig.tight_layout()
        plt.show()

    def _save_figure(self, fig, ax, path, legend_fontsize=None, verbose=False):
        self._apply_legend(ax, fontsize=legend_fontsize)
        FigureCanvasAgg(fig)
        fig.tight_layout()
        fig.savefig(path, format="jpg", dpi=140, bbox_inches="tight")
        if verbose:
            print(f"  [plot] {os.path.relpath(path, self.sample.work_dir)}", flush=True)

    def _draw_raw_full(self, ax, original=False):
        freqs  = self.sample.get_frequencies() if original else self.sample.active_frequencies
        colors = build_plasma_colors(len(freqs))
        h_sign = -1.0 if (original and self.sample.info.get("h_inverted", False)) else 1.0
        v_inv  = {float(k) for k in self.sample.info.get("v_inverted", [])} if original else set()
        for freq, color in zip(freqs, colors):
            sweep  = self.sample.sweeps[freq]
            v_sign = -1.0 if freq in v_inv else 1.0
            ax.plot(
                sweep["H"] * h_sign * 1e3,
                sweep["V"] * v_sign * 1e6,
                color     = color,
                linewidth = 2.0,
                label     = rf"${freq/1e9:g}\ \mathrm{{GHz}}$",
            )
        self._setup_axes(
            ax,
            r"$\mu_0 H\ (\mathrm{mT})$",
            r"$V_{\mathrm{ST-FMR}}\ (\mu\mathrm{V})$",
            "Raw full (original)" if original else "Raw full",
        )

    def _draw_raw(self, ax, freq, side="both"):
        sweep = self.sample.sweeps[freq]
        for s in self._resolve_sides(side):
            H = sweep[f"{s}H"]
            V = sweep[f"{s}V"]
            if len(H) == 0:
                continue
            st = _SIDE_STYLE[s]
            ax.plot(H * 1e3, V * 1e6, color=st["color"], linewidth=2.4, label=st["label"])
        self._setup_axes(
            ax,
            r"$\mu_0 H\ (\mathrm{mT})$",
            r"$V_{\mathrm{ST-FMR}}\ (\mu\mathrm{V})$",
            f"{freq/1e9:g} GHz (raw)",
        )

    def _draw_fits(self, ax, freq, side="both", parts=("Vs", "Va", "fit", "raw")):
        sweep = self.sample.sweeps[freq]
        for s in self._resolve_sides(side):
            if s not in self.sample.fits[freq]:
                continue
            H   = sweep[f"{s}H"]
            V   = sweep[f"{s}V"]
            p   = self.sample.fits[freq][s]["params"]
            h_d = np.linspace(H.min(), H.max(), 400)
            st  = _SIDE_STYLE[s]

            if "raw" in parts:
                ax.scatter(H * 1e3, V * 1e6, s=36, color=st["color"], alpha=0.55, label=rf"$\mathrm{{raw}}\ ({s})$")
            if "fit" in parts:
                y_fit = stfmr(h_d, p["Vs"], p["Va"], p["Hr"], p["dH"], p["B"], p["C"], extras=True)
                ax.plot(h_d * 1e3, y_fit * 1e6, color=st["color"], linewidth=2.8, label=rf"$\mathrm{{fit}}\ ({s})$")
            if "Vs" in parts:
                y_s = stfmr_S(h_d, p["Vs"], p["Hr"], p["dH"])
                ax.plot(h_d * 1e3, y_s * 1e6, linestyle="--", linewidth=2.0, label=rf"$V_S\ ({s})$")
            if "Va" in parts:
                y_a = stfmr_A(h_d, p["Va"], p["Hr"], p["dH"])
                ax.plot(h_d * 1e3, y_a * 1e6, linestyle=":", linewidth=2.0, label=rf"$V_A\ ({s})$")

        self._setup_axes(
            ax,
            r"$\mu_0 H\ (\mathrm{mT})$",
            r"$V_{\mathrm{ST-FMR}}\ (\mu\mathrm{V})$",
            f"{freq/1e9:g} GHz (fit)",
        )

    def _draw_parameter(self, ax, param, side="both"):
        ylabel, scale, getter = _PARAM_SPECS[param]
        for s in self._resolve_sides(side):
            freqs = [f for f in self.sample.active_frequencies if s in self.sample.fits.get(f, {})]
            if not freqs:
                continue
            x  = np.asarray(freqs) * 1e-9
            y  = np.asarray([getter(self.sample.fits[f][s]["params"]) * scale for f in freqs])
            st = _SIDE_STYLE[s]
            ax.scatter(x, y, s=110, color=st["color"], marker=st["marker"], label=st["label"])
            ax.plot(x, y, color=st["color"], linestyle=st["linestyle"], alpha=0.6, linewidth=2.4)
        self._setup_axes(ax, r"$f\ (\mathrm{GHz})$", ylabel, param)

    def _draw_linewidth(self, ax, side="both"):
        gamma = self.sample.props["gamma"]
        for s in self._resolve_sides(side):
            if s not in self.sample.physics:
                continue
            ph    = self.sample.physics[s]
            freqs = [f for f in self.sample.active_frequencies if s in self.sample.fits.get(f, {})]
            f_arr = np.asarray(freqs)
            dh_mt = np.asarray([self.sample.fits[f][s]["params"]["dH"] * 1e3 for f in freqs])
            st    = _SIDE_STYLE[s]

            ax.scatter(f_arr * 1e-9, dh_mt, s=110, color=st["color"], marker=st["marker"], label=st["label"])
            f_grid  = np.linspace(f_arr.min(), f_arr.max(), 200)
            dh_line = (ph["dH0"] + (ph["alpha"] / gamma) * f_grid) * 1e3
            ax.plot(
                f_grid * 1e-9,
                dh_line,
                color     = st["color"],
                linestyle = st["linestyle"],
                linewidth = 2.6,
                label     = rf"$\mathrm{{fit}}\ ({s}):\ \alpha={ph['alpha']:.5f}$",
            )
        self._setup_axes(ax, r"$f\ (\mathrm{GHz})$", r"$\Delta H\ (\mathrm{mT})$", "Linewidth")

    def _draw_kittel(self, ax, side="both"):
        gamma = self.sample.props["gamma"]
        for s in self._resolve_sides(side):
            if s not in self.sample.physics:
                continue
            ph     = self.sample.physics[s]
            freqs  = [f for f in self.sample.active_frequencies if s in self.sample.fits.get(f, {})]
            f_ghz  = np.asarray(freqs) * 1e-9
            hr_t   = np.asarray([abs(self.sample.fits[f][s]["params"]["Hr"]) for f in freqs])
            st     = _SIDE_STYLE[s]

            ax.scatter(hr_t * 1e3, f_ghz, s=110, color=st["color"], marker=st["marker"], label=st["label"])
            hr_grid = np.linspace(hr_t.min(), hr_t.max(), 200) / mu0
            f_fit   = mu0 * np.sqrt(hr_grid * (hr_grid + ph["M_eff"])) * gamma * 1e-9
            ax.plot(
                hr_grid * mu0 * 1e3,
                f_fit,
                color     = st["color"],
                linestyle = st["linestyle"],
                linewidth = 2.6,
                label     = rf"$\mathrm{{fit}}\ ({s}):\ M_{{\mathrm{{eff}}}}={ph['M_eff']*1e-3:.1f}\ \mathrm{{kA/m}}$",
            )
        self._setup_axes(ax, r"$\mu_0 |H_r|\ (\mathrm{mT})$", r"$f\ (\mathrm{GHz})$", "Kittel")

    def _draw_she_angle(self, ax, side="both"):
        for s in self._resolve_sides(side):
            if s not in self.sample.physics:
                continue
            ph      = self.sample.physics[s]
            by_freq = ph["sheAngle_by_freq"]
            f_ghz   = np.asarray(list(by_freq.keys())) * 1e-9
            she     = np.asarray(list(by_freq.values()))
            mean    = ph["sheAngle"]
            err     = ph["sheAngle_err"]
            st      = _SIDE_STYLE[s]

            ax.scatter(f_ghz, she, s=110, color=st["color"], marker=st["marker"], label=st["label"])
            ax.axhline(
                mean,
                color     = st["color"],
                linestyle = st["linestyle"],
                linewidth = 2.4,
                label     = rf"$\mathrm{{mean}}\ ({s}):\ {mean:.3f} \pm {err:.3f}$",
            )
            ax.axhspan(mean - err, mean + err, color=st["color"], alpha=0.14)
        self._setup_axes(ax, r"$f\ (\mathrm{GHz})$", r"$\theta_{\mathrm{SHE}}$", "Spin Hall Angle")

    # ---- Api

    def raw_full(self, original=False):
        """Plot full raw V_stfmr vs mu0*H curves (active only by default, or original un-inverted+all if original=True)."""
        fig, ax = plt.subplots(figsize=(18, 10))
        self._draw_raw_full(ax, original=original)
        self._finish_figure(fig, ax, legend_fontsize=plt.rcParams["legend.fontsize"] * 0.5)

    def raw(self, freq, side="both"):
        """Plot raw V_stfmr vs mu0*H for a single frequency (active or excluded)."""
        freq = float(freq)
        if freq not in self.sample.sweeps:
            print(f"Frecuencia {freq/1e9:g} GHz no encontrada en sweeps.")
            return

        fig, ax = plt.subplots(figsize=(18, 10))
        self._draw_raw(ax, freq, side=side)
        self._finish_figure(fig, ax)

    def fits(self, freq, side="both", parts=("Vs", "Va", "fit", "raw")):
        """Plot Lorentzian fit and requested components ('Vs', 'Va', 'fit', 'raw') for an active frequency."""
        freq = float(freq)
        if freq not in self.sample.active_frequencies or freq not in self.sample.fits:
            print(f"Frecuencia {freq/1e9:g} GHz no está en las frecuencias activas.")
            return

        fig, ax = plt.subplots(figsize=(18, 10))
        self._draw_fits(ax, freq, side=side, parts=parts)
        self._finish_figure(fig, ax)

    def opt_parameters(self, side="both", parameters=("Vs", "Va", "Hr", "dH", "Vs/Va")):
        """Plot one independent figure per requested fit parameter vs active frequency."""
        self._resolve_sides(side)
        for param in parameters:
            if param not in _PARAM_SPECS:
                raise ValueError(f"Unknown parameter '{param}'. Expected one of {list(_PARAM_SPECS.keys())}.")
            fig, ax = plt.subplots(figsize=(18, 10))
            self._draw_parameter(ax, param, side=side)
            self._finish_figure(fig, ax)

    def opt_linewidth(self, side="both"):
        """Plot dH (mT) vs f (GHz) and linear Gilbert damping fit."""
        fig, ax = plt.subplots(figsize=(18, 10))
        self._draw_linewidth(ax, side=side)
        self._finish_figure(fig, ax)

    def opt_kittel(self, side="both"):
        """Plot f (GHz) vs |Hr| (mT) and Kittel fit."""
        fig, ax = plt.subplots(figsize=(18, 10))
        self._draw_kittel(ax, side=side)
        self._finish_figure(fig, ax)

    def she_angle(self, side="both"):
        """Plot spin Hall angle per active frequency with mean and +/- std band."""
        fig, ax = plt.subplots(figsize=(18, 10))
        self._draw_she_angle(ax, side=side)
        self._finish_figure(fig, ax)

    def export_all(self, verbose=True):
        """Clean plots/ and regenerate all .jpg figures under raw_full/, raw/, fit/, parameters/, and physics/."""
        plots_dir = os.path.join(self.sample.work_dir, "plots")
        shutil.rmtree(plots_dir, ignore_errors=True)
        for sub in ("raw_full", "raw", "fit", "parameters", "physics"):
            os.makedirs(os.path.join(plots_dir, sub), exist_ok=True)

        exported = {"raw_active": None, "raw_original": None, "raw": {}, "fits": {}, "parameters": {}, "physics": {}}
        raw_leg  = plt.rcParams["legend.fontsize"] * 0.5

        if self.sample.active_frequencies:
            rel = "plots/raw_full/raw_active.jpg"
            fig = Figure(figsize=(18, 10))
            ax  = fig.add_subplot(111)
            self._draw_raw_full(ax, original=False)
            self._save_figure(fig, ax, os.path.join(self.sample.work_dir, rel), legend_fontsize=raw_leg, verbose=verbose)
            exported["raw_active"] = rel

        all_freqs = self.sample.get_frequencies()
        if all_freqs:
            rel = "plots/raw_full/raw_original.jpg"
            fig = Figure(figsize=(18, 10))
            ax  = fig.add_subplot(111)
            self._draw_raw_full(ax, original=True)
            self._save_figure(fig, ax, os.path.join(self.sample.work_dir, rel), legend_fontsize=raw_leg, verbose=verbose)
            exported["raw_original"] = rel

        for freq in all_freqs:
            rel = f"plots/raw/raw_{freq/1e9:g}GHz.jpg"
            fig = Figure(figsize=(18, 10))
            ax  = fig.add_subplot(111)
            self._draw_raw(ax, freq, side="both")
            self._save_figure(fig, ax, os.path.join(self.sample.work_dir, rel), verbose=verbose)
            exported["raw"][freq] = rel

        for freq in sorted(self.sample.fits.keys()):
            for side in ("-", "+"):
                if side not in self.sample.fits[freq]:
                    continue
                tag = "plus" if side == "+" else "minus"
                rel = f"plots/fit/fit_{freq/1e9:g}GHz_{tag}.jpg"
                fig = Figure(figsize=(18, 10))
                ax  = fig.add_subplot(111)
                self._draw_fits(ax, freq, side=side)
                self._save_figure(fig, ax, os.path.join(self.sample.work_dir, rel), verbose=verbose)
                exported["fits"][(freq, side)] = rel

        if self.sample.fits:
            avail_param_sides = [
                s for s in ("+", "-")
                if any(s in self.sample.fits.get(f, {}) for f in self.sample.active_frequencies)
            ]
            param_sides = [*avail_param_sides, "both"] if len(avail_param_sides) == 2 else avail_param_sides
            for s in param_sides:
                sub_dir = f"parameters/{s}"
                os.makedirs(os.path.join(self.sample.work_dir, "plots", sub_dir), exist_ok=True)
                for param in _PARAM_SPECS:
                    fname = param.replace("/", "_")
                    rel   = f"plots/{sub_dir}/{fname}.jpg"
                    fig   = Figure(figsize=(18, 10))
                    ax    = fig.add_subplot(111)
                    self._draw_parameter(ax, param, side=s)
                    self._save_figure(fig, ax, os.path.join(self.sample.work_dir, rel), verbose=verbose)
                    if s == "both":
                        exported["parameters"][param] = rel

        if self.sample.physics:
            avail_phys_sides = [s for s in ("+", "-") if s in self.sample.physics]
            phys_sides       = [*avail_phys_sides, "both"] if len(avail_phys_sides) == 2 else avail_phys_sides
            for s in phys_sides:
                sub_dir = f"physics/{s}"
                os.makedirs(os.path.join(self.sample.work_dir, "plots", sub_dir), exist_ok=True)
                for name, drawer in (
                    ("linewidth", self._draw_linewidth),
                    ("kittel",    self._draw_kittel),
                    ("she_angle", self._draw_she_angle),
                ):
                    rel = f"plots/{sub_dir}/{name}.jpg"
                    fig = Figure(figsize=(18, 10))
                    ax  = fig.add_subplot(111)
                    drawer(ax, side=s)
                    self._save_figure(fig, ax, os.path.join(self.sample.work_dir, rel), verbose=verbose)
                    if s == "both":
                        exported["physics"][name] = rel

        return exported
