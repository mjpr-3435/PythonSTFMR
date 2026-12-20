"""Multi-sample visualization helper for FreqAnalyzer using thesis Matplotlib styling."""

import os
import shutil

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
import matplotlib.pyplot as plt

from PythonSTFMR.plotting import applyMatplotlibStyle


_SIDE_STYLE = {
    "+": {"fmt": "s", "color": "#1F77B4", "offset": (5, -10), "label": r"$\mathrm{Lado}\ +$"},
    "-": {"fmt": "o", "color": "#D62728", "offset": (5,   5), "label": r"$\mathrm{Lado}\ -$"},
}


class FreqAnalyzerVisualize:
    """Matplotlib visualizer and .jpg exporter for FreqAnalyzer."""

    def __init__(self, analyzer):
        self.analyzer = analyzer
        applyMatplotlibStyle()

    # ---- Helpers privados

    def _resolve_sides(self, side):
        if side == "both":
            return ("-", "+")
        if side in ("+", "-"):
            return (side,)
        raise ValueError(f"Invalid side '{side}'. Expected '+', '-', or 'both'.")

    def _setup_axes(self, ax, xlabel, ylabel, title):
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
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
            print(f"  [plot] {os.path.relpath(path, self.analyzer.base_dir)}", flush=True)

    def _draw_parameter(self, ax, param, grouped=False, side="both", annotate=True):
        if param not in self.analyzer.PARAMETERS:
            raise ValueError(f"Unknown parameter '{param}'. Expected one of {list(self.analyzer.PARAMETERS.keys())}.")

        meta     = self.analyzer.PARAMETERS[param]
        symbol   = meta["symbol"]
        unit     = meta["unit"]
        x_symbol = meta["x_symbol"]
        x_unit   = meta["x_unit"]

        if grouped:
            gr = self.analyzer.grouped[param]
            ax.errorbar(
                gr["x"],
                gr["y"],
                yerr    = gr["err"],
                fmt     = "D",
                color   = "#DF6262",
                capsize = 4,
                markersize = 10,
                label   = rf"$\mathrm{{Promedio}}\ ({gr['source']})$",
            )
            ref = self.analyzer.get_reference_series(param)
            if ref is not None:
                rx, ry, rlabel = ref
                ax.plot(
                    rx,
                    ry,
                    marker     = "x",
                    markersize = 10,
                    linestyle  = "none",
                    color      = "#1F2937",
                    label      = rlabel,
                )
        else:
            by_side = self.analyzer.series[param]
            for s in self._resolve_sides(side):
                sd = by_side[s]
                if not sd["x"]:
                    continue
                st = _SIDE_STYLE[s]
                ax.errorbar(
                    sd["x"],
                    sd["y"],
                    yerr    = sd["err"],
                    fmt     = st["fmt"],
                    color   = st["color"],
                    capsize = 4,
                    markersize = 9,
                    label   = st["label"],
                )
                if annotate:
                    for x, y, lbl in zip(sd["x"], sd["y"], sd["labels"]):
                        ax.annotate(lbl, (x, y), xytext=st["offset"], textcoords="offset points", fontsize=11)

        x_ticks = self.analyzer.grouped[param]["x"]
        if x_ticks:
            ax.set_xticks(x_ticks)
            ax.set_xticklabels([f"{x:.3g}" for x in x_ticks])

        ylabel = rf"${symbol}\ {unit}$" if unit else rf"${symbol}$"
        self._setup_axes(
            ax,
            rf"${x_symbol}\ {x_unit}$",
            ylabel,
            rf"${symbol}\ \mathrm{{vs.}}\ {x_symbol}$",
        )

    # ---- Api

    def parameter(self, param, grouped=False, side="both", annotate=True):
        """Plot a global physical parameter across samples (individual or grouped by thickness)."""
        fig, ax = plt.subplots(figsize=(20, 10))
        self._draw_parameter(ax, param, grouped=grouped, side=side, annotate=annotate)
        self._finish_figure(fig, ax)

    def export_all(self, verbose=True):
        """Clean DatosV2/Frecuencia/.plots/ and export individual and grouped .jpg figures."""
        plots_dir = os.path.join(self.analyzer.base_dir, ".plots")
        shutil.rmtree(plots_dir, ignore_errors=True)
        for sub in ("individual", "grouped"):
            os.makedirs(os.path.join(plots_dir, sub), exist_ok=True)

        for param in self.analyzer.PARAMETERS:
            for grouped, sub in ((False, "individual"), (True, "grouped")):
                fig = Figure(figsize=(20, 10))
                ax  = fig.add_subplot(111)
                self._draw_parameter(ax, param, grouped=grouped, side="both", annotate=True)
                self._save_figure(fig, ax, os.path.join(plots_dir, sub, f"{param}.jpg"), verbose=verbose)
