"""Matplotlib styling configuration for thesis and paper figures."""

import logging

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np


# ---- Public API

def build_plasma_colors(n):
    """Return n RGB tuples sampled across the thesis plasma colormap range."""
    if n <= 0:
        return []
    cmap = plt.get_cmap("plasma")
    vals = np.linspace(0.0, 0.85, n)
    return [cmap(v)[:3] for v in vals]


def build_plasma_hex(n):
    """Return n hex color strings matching build_plasma_colors(n)."""
    return [mcolors.to_hex(rgb) for rgb in build_plasma_colors(n)]


def applyMatplotlibStyle():
    """Apply thesis Matplotlib rcParams and default legend placement."""
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

    plt.rcParams.update({
        "text.usetex"     : False,
        "font.family"     : "serif",
        "font.serif"      : ["CMU Serif"],
        "mathtext.fontset": "cm",
        "axes.grid"       : True,
        "grid.alpha"      : 0.3,

        "axes.labelsize"  : 40,
        "xtick.labelsize" : 24,
        "ytick.labelsize" : 24,
        "legend.fontsize" : 24,
        "axes.titlesize"  : 32,

        # --- fondo ---
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor"  : "#FFFFFF",

        # --- texto y ejes ---
        "text.color"      : "black",
        "axes.labelcolor" : "black",
        "axes.edgecolor"  : "black",
        "xtick.color"     : "black",
        "ytick.color"     : "black",
        "grid.color"      : "black",
        "legend.edgecolor": "black",

        "pdf.fonttype"    : 42,
        "ps.fonttype"     : 42,
    })

    def legend(*args, **kwargs):
        if "bbox_to_anchor" not in kwargs:
            kwargs["bbox_to_anchor"] = (1.02, 0.5)
        if "loc" not in kwargs:
            kwargs["loc"] = "center left"
        if "frameon" not in kwargs:
            kwargs["frameon"] = False
        return _ORIGINAL_LEGEND(*args, **kwargs)

    plt.legend = legend


# ---- Helpers privados

_ORIGINAL_LEGEND = plt.legend
