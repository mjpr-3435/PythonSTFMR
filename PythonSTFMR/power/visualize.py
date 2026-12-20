"""Visualization helper for PowerSample using thesis Matplotlib styling."""

import os
import shutil

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
import numpy as np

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


class PowerSampleVisualize:
    """Matplotlib visualizer and .jpg exporter for a computed PowerSample."""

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
        etiqueta = (self.sample.info.get("etiqueta") or self.sample.name).replace("GHz", r"\mathrm{GHz}")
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
        powers = self.sample.get_powers() if original else self.sample.active_powers
        colors = build_plasma_colors(len(powers))
        h_sign = -1.0 if (original and self.sample.info.get("h_inverted", False)) else 1.0
        v_inv  = {float(k) for k in self.sample.info.get("v_inverted", [])} if original else set()
        for power, color in zip(powers, colors):
            sweep  = self.sample.sweeps[power]
            v_sign = -1.0 if power in v_inv else 1.0
            ax.plot(
                sweep["H"] * h_sign * 1e3,
                sweep["V"] * v_sign * 1e6,
                color     = color,
                linewidth = 2.0,
                label     = rf"${power:g}\ \mathrm{{dBm}}$",
            )
        self._setup_axes(
            ax,
            r"$\mu_0 H\ (\mathrm{mT})$",
            r"$V_{\mathrm{ST-FMR}}\ (\mu\mathrm{V})$",
            "Raw full (original)" if original else "Raw full",
        )

    def _draw_raw(self, ax, power, side="both"):
        sweep = self.sample.sweeps[power]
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
            f"{power:g} dBm (raw)",
        )

    def _draw_fits(self, ax, power, side="both", parts=("Vs", "Va", "fit", "raw")):
        sweep = self.sample.sweeps[power]
        for s in self._resolve_sides(side):
            if s not in self.sample.fits[power]:
                continue
            H   = sweep[f"{s}H"]
            V   = sweep[f"{s}V"]
            p   = self.sample.fits[power][s]["params"]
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
            f"{power:g} dBm (fit)",
        )

    def _draw_parameter(self, ax, param, side="both"):
        ylabel, scale, getter = _PARAM_SPECS[param]
        for s in self._resolve_sides(side):
            powers = [p for p in self.sample.active_powers if s in self.sample.fits.get(p, {})]
            if not powers:
                continue
            x  = np.asarray(powers, dtype=float)
            y  = np.asarray([getter(self.sample.fits[p][s]["params"]) * scale for p in powers])
            st = _SIDE_STYLE[s]
            ax.scatter(x, y, s=110, color=st["color"], marker=st["marker"], label=st["label"])
            ax.plot(x, y, color=st["color"], linestyle=st["linestyle"], alpha=0.6, linewidth=2.4)
        self._setup_axes(ax, r"$P\ (\mathrm{dBm})$", ylabel, param)

    # ---- Api

    def raw_full(self, original=False):
        """Plot full raw V_stfmr vs mu0*H curves (active only by default, or original un-inverted+all if original=True)."""
        fig, ax = plt.subplots(figsize=(18, 10))
        self._draw_raw_full(ax, original=original)
        self._finish_figure(fig, ax, legend_fontsize=plt.rcParams["legend.fontsize"] * 0.5)

    def raw(self, power, side="both"):
        """Plot raw V_stfmr vs mu0*H for a single power (active or excluded)."""
        power = float(power)
        if power not in self.sample.sweeps:
            print(f"Potencia {power:g} dBm no encontrada en sweeps.")
            return

        fig, ax = plt.subplots(figsize=(18, 10))
        self._draw_raw(ax, power, side=side)
        self._finish_figure(fig, ax)

    def fits(self, power, side="both", parts=("Vs", "Va", "fit", "raw")):
        """Plot Lorentzian fit and requested components ('Vs', 'Va', 'fit', 'raw') for an active power."""
        power = float(power)
        if power not in self.sample.active_powers or power not in self.sample.fits:
            print(f"Potencia {power:g} dBm no está en las potencias activas.")
            return

        fig, ax = plt.subplots(figsize=(18, 10))
        self._draw_fits(ax, power, side=side, parts=parts)
        self._finish_figure(fig, ax)

    def opt_parameters(self, side="both", parameters=("Vs", "Va", "Hr", "dH", "Vs/Va")):
        """Plot one independent figure per requested fit parameter vs active power (dBm)."""
        self._resolve_sides(side)
        for param in parameters:
            if param not in _PARAM_SPECS:
                raise ValueError(f"Unknown parameter '{param}'. Expected one of {list(_PARAM_SPECS.keys())}.")
            fig, ax = plt.subplots(figsize=(18, 10))
            self._draw_parameter(ax, param, side=side)
            self._finish_figure(fig, ax)

    def export_all(self, verbose=True):
        """Clean plots/ and regenerate all .jpg figures under raw_full/, raw/, fit/, and parameters/."""
        plots_dir = os.path.join(self.sample.work_dir, "plots")
        shutil.rmtree(plots_dir, ignore_errors=True)
        for sub in ("raw_full", "raw", "fit", "parameters"):
            os.makedirs(os.path.join(plots_dir, sub), exist_ok=True)

        raw_leg = plt.rcParams["legend.fontsize"] * 0.5

        if self.sample.active_powers:
            fig = Figure(figsize=(18, 10))
            ax  = fig.add_subplot(111)
            self._draw_raw_full(ax, original=False)
            self._save_figure(fig, ax, os.path.join(plots_dir, "raw_full", "raw_active.jpg"), legend_fontsize=raw_leg, verbose=verbose)

        all_powers = self.sample.get_powers()
        if all_powers:
            fig = Figure(figsize=(18, 10))
            ax  = fig.add_subplot(111)
            self._draw_raw_full(ax, original=True)
            self._save_figure(fig, ax, os.path.join(plots_dir, "raw_full", "raw_original.jpg"), legend_fontsize=raw_leg, verbose=verbose)

        for power in all_powers:
            fig = Figure(figsize=(18, 10))
            ax  = fig.add_subplot(111)
            self._draw_raw(ax, power, side="both")
            self._save_figure(fig, ax, os.path.join(plots_dir, "raw", f"raw_{power:g}dBm.jpg"), verbose=verbose)

        for power in sorted(self.sample.fits.keys()):
            for side in ("-", "+"):
                if side not in self.sample.fits[power]:
                    continue
                tag = "plus" if side == "+" else "minus"
                fig = Figure(figsize=(18, 10))
                ax  = fig.add_subplot(111)
                self._draw_fits(ax, power, side=side)
                self._save_figure(fig, ax, os.path.join(plots_dir, "fit", f"fit_{power:g}dBm_{tag}.jpg"), verbose=verbose)

        if self.sample.fits:
            avail_param_sides = [
                s for s in ("+", "-")
                if any(s in self.sample.fits.get(p, {}) for p in self.sample.active_powers)
            ]
            param_sides = [*avail_param_sides, "both"] if len(avail_param_sides) == 2 else avail_param_sides
            for s in param_sides:
                sub_dir = os.path.join(plots_dir, "parameters", s)
                os.makedirs(sub_dir, exist_ok=True)
                for param in _PARAM_SPECS:
                    fname = param.replace("/", "_")
                    fig   = Figure(figsize=(18, 10))
                    ax    = fig.add_subplot(111)
                    self._draw_parameter(ax, param, side=s)
                    self._save_figure(fig, ax, os.path.join(sub_dir, f"{fname}.jpg"), verbose=verbose)
