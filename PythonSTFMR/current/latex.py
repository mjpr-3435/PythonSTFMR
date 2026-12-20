"""LaTeX (pgfplots/standalone) plot generator for CurrentSample."""

import os
import shutil

import numpy as np

from PythonSTFMR.latex import (
    AXIS_BASE_OPTIONS,
    CURVE_COLORS_PREAMBLE,
    build_standalone_doc,
    compile_tex_to_pdf,
    format_inline_table,
    run_parallel,
    tex_tag,
)
from PythonSTFMR.physics import stfmr, stfmr_A, stfmr_S
from PythonSTFMR.plotting import build_plasma_colors


_PARAM_SPECS = {
    "Vs"   : (r"$V_S$ ($\mu$V)",   r"$V_S$ vs. $I$",         1e6, lambda p: p["Vs"]),
    "Va"   : (r"$V_A$ ($\mu$V)",   r"$V_A$ vs. $I$",         1e6, lambda p: p["Va"]),
    "Hr"   : (r"$\mu_0 H_r$ (mT)", r"$H_r$ vs. $I$",         1e3, lambda p: p["Hr"]),
    "dH"   : (r"$\Delta H$ (mT)",  r"$\Delta H$ vs. $I$",    1e3, lambda p: p["dH"]),
    "Vs/Va": (r"$V_S / V_A$",      r"$V_S / V_A$ vs. $I$",   1.0, lambda p: p["Vs"] / p["Va"]),
}

_SIDE_COLOR = {"+": "curve_plus", "-": "curve_minus"}


class CurrentSampleLatex:
    """Builds inline-data pgfplots standalone PDFs inside DatosV2/Corriente/<name>/latex/."""

    def __init__(self, sample):
        self.sample    = sample
        self.latex_dir = os.path.join(sample.work_dir, "latex")

    # ---- Helpers privados

    def _resolve_sides(self, side):
        if side == "both":
            return ("+", "-")
        if side in ("+", "-"):
            return (side,)
        raise ValueError(f"Invalid side '{side}'. Expected '+', '-', or 'both'.")

    def _match_key(self, current, mapping):
        target = round(float(current), 9)
        for k in mapping:
            if round(float(k), 9) == target:
                return k
        return None

    def _base_title(self):
        return self.sample.info.get("etiqueta") or self.sample.name

    def _out_path(self, subdir, filename):
        return os.path.join(self.latex_dir, subdir, filename)

    def _side_color(self, side, sides):
        return "curve_color" if len(sides) == 1 else _SIDE_COLOR[side]

    def _axis_block(self, title, xlabel, ylabel, extra_opts="", plots=""):
        opts = [
            AXIS_BASE_OPTIONS,
            f"    title               = {{{title}}},",
            f"    xlabel              = {{{xlabel}}},",
            f"    ylabel              = {{{ylabel}}},",
        ]
        if extra_opts:
            opts.append(extra_opts)
        return "\n".join([
            r"\begin{tikzpicture}",
            r"\begin{axis}[",
            *opts,
            r"]",
            plots,
            r"\end{axis}",
            r"\end{tikzpicture}",
        ])

    # ---- Api

    def raw_full(self, original=False):
        """Compile raw_active.pdf or raw_original.pdf under latex/raw_full/."""
        currents = self.sample.get_currents() if original else self.sample.active_currents
        if not currents:
            return None

        h_sign     = -1.0 if (original and self.sample.info.get("h_inverted", False)) else 1.0
        v_inv      = {round(float(k), 9) for k in self.sample.info.get("v_inverted", [])} if original else set()
        colors     = build_plasma_colors(len(currents))
        color_defs = []
        tables     = []
        plots      = []
        for idx, (current, rgb) in enumerate(zip(currents, colors)):
            tag     = tex_tag(idx)
            sw      = self.sample.sweeps[current]
            v_sign  = -1.0 if round(current, 9) in v_inv else 1.0
            macro   = f"rawtable{tag}"
            cname   = f"rawcol{tag}"
            r, g, b = (int(round(c * 255)) for c in rgb)
            color_defs.append(f"\\definecolor{{{cname}}}{{RGB}}{{{r},{g},{b}}}")
            tables.append(format_inline_table(macro, ("H", "V"), zip(sw["H"] * h_sign * 1e3, sw["V"] * v_sign * 1e6)))
            plots.append(
                f"    \\addplot[line width=1pt, mark=none, color={cname}] table[x=H, y=V] {{\\{macro}}};\n"
                f"    \\addlegendentry{{${current*1e3:g}\\,\\mathrm{{mA}}$}}"
            )

        sub  = "Raw (original)" if original else "Raw (activas)"
        axis = self._axis_block(
            f"{self._base_title()} -- {sub}",
            r"$\mu_0 H$ (mT)",
            r"$V_{\mathrm{mix}}$ ($\mu$V)",
            extra_opts="    enlarge x limits    = {abs=20},",
            plots="\n".join(plots),
        )
        doc   = build_standalone_doc("\n\n".join(tables) + "\n\n" + axis, preambles=("\n".join(color_defs),))
        fname = "raw_original.pdf" if original else "raw_active.pdf"
        return compile_tex_to_pdf(doc, self._out_path("raw_full", fname))

    def raw(self, current, side="both"):
        """Compile raw_<I>mA.pdf under latex/raw/."""
        key = self._match_key(current, self.sample.sweeps)
        if key is None:
            print(f"Corriente {float(current)*1e3:g} mA no encontrada en sweeps.")
            return None

        sweep  = self.sample.sweeps[key]
        sides  = self._resolve_sides(side)
        tables = []
        plots  = []

        for idx, s in enumerate(sides):
            H = sweep[f"{s}H"]
            V = sweep[f"{s}V"]
            if len(H) == 0:
                continue
            macro = f"rawside{tex_tag(idx)}"
            tables.append(format_inline_table(macro, ("H", "V"), zip(H * 1e3, V * 1e6)))
            color = _SIDE_COLOR[s]
            plots.append(
                f"    \\addplot[line width=1pt, mark=none, color={color}] table[x=H, y=V] {{\\{macro}}};\n"
                f"    \\addlegendentry{{${s}H$}}"
            )

        axis = self._axis_block(
            f"{self._base_title()} -- {key*1e3:g} mA (raw)",
            r"$\mu_0 H$ (mT)",
            r"$V_{\mathrm{mix}}$ ($\mu$V)",
            plots="\n".join(plots),
        )
        doc = build_standalone_doc("\n\n".join(tables) + "\n\n" + axis, preambles=(CURVE_COLORS_PREAMBLE,))
        return compile_tex_to_pdf(doc, self._out_path("raw", f"raw_{key*1e3:g}mA.pdf"))

    def fits(self, current, side="both", parts=("Vs", "Va", "fit", "raw")):
        """Compile fit_<I>mA[_plus|_minus].pdf under latex/fit/ for an active current."""
        key = self._match_key(current, self.sample.fits)
        if key is None:
            print(f"Corriente {float(current)*1e3:g} mA no está en las corrientes activas.")
            return None

        sweep  = self.sample.sweeps[key]
        sides  = self._resolve_sides(side)
        tables = []
        plots  = []

        for idx, s in enumerate(sides):
            if s not in self.sample.fits[key]:
                continue
            H     = sweep[f"{s}H"]
            V     = sweep[f"{s}V"]
            p     = self.sample.fits[key][s]["params"]
            h_d   = np.linspace(H.min(), H.max(), 250)
            color = _SIDE_COLOR[s]

            if "raw" in parts:
                m_raw = f"fitraw{tex_tag(idx)}"
                tables.append(format_inline_table(m_raw, ("H", "V"), zip(H * 1e3, V * 1e6)))
                plots.append(
                    f"    \\addplot[only marks, mark=*, mark size=1.4pt, color={color}, opacity=0.6] "
                    f"table[x=H, y=V] {{\\{m_raw}}};\n"
                    f"    \\addlegendentry{{$\\mathrm{{raw}}\\ ({s})$}}"
                )

            if any(k in parts for k in ("fit", "Vs", "Va")):
                m_fit = f"fitcurve{tex_tag(idx)}"
                y_fit = stfmr(h_d, p["Vs"], p["Va"], p["Hr"], p["dH"], p["B"], p["C"], extras=True) * 1e6
                y_s   = stfmr_S(h_d, p["Vs"], p["Hr"], p["dH"]) * 1e6
                y_a   = stfmr_A(h_d, p["Va"], p["Hr"], p["dH"]) * 1e6
                tables.append(format_inline_table(m_fit, ("H", "Fit", "Vs", "Va"), zip(h_d * 1e3, y_fit, y_s, y_a)))

                if "fit" in parts:
                    plots.append(
                        f"    \\addplot[no marks, line width=1.2pt, color={color}] table[x=H, y=Fit] {{\\{m_fit}}};\n"
                        f"    \\addlegendentry{{$\\mathrm{{fit}}\\ ({s})$}}"
                    )
                if "Vs" in parts:
                    plots.append(
                        f"    \\addplot[no marks, dashed, line width=0.9pt, color=curve_vs] table[x=H, y=Vs] {{\\{m_fit}}};\n"
                        f"    \\addlegendentry{{$V_S\\ ({s})$}}"
                    )
                if "Va" in parts:
                    plots.append(
                        f"    \\addplot[no marks, dotted, line width=0.9pt, color=curve_va] table[x=H, y=Va] {{\\{m_fit}}};\n"
                        f"    \\addlegendentry{{$V_A\\ ({s})$}}"
                    )

        axis = self._axis_block(
            f"{self._base_title()} -- {key*1e3:g} mA (fit)",
            r"$\mu_0 H$ (mT)",
            r"$V_{\mathrm{mix}}$ ($\mu$V)",
            plots="\n".join(plots),
        )
        doc    = build_standalone_doc("\n\n".join(tables) + "\n\n" + axis, preambles=(CURVE_COLORS_PREAMBLE,))
        suffix = "" if side == "both" else ("_plus" if side == "+" else "_minus")
        return compile_tex_to_pdf(doc, self._out_path("fit", f"fit_{key*1e3:g}mA{suffix}.pdf"))

    def opt_parameters(self, side="both", parameters=("Vs", "Va", "Hr", "dH", "Vs/Va")):
        """Compile one PDF per requested fit parameter under latex/parameters/<side>/."""
        sides = self._resolve_sides(side)
        out   = {}

        for param in parameters:
            if param not in _PARAM_SPECS:
                raise ValueError(f"Unknown parameter '{param}'. Expected one of {list(_PARAM_SPECS.keys())}.")

            ylabel, subtitle, scale, getter = _PARAM_SPECS[param]
            tables = []
            plots  = []

            for idx, s in enumerate(sides):
                currents = [c for c in self.sample.active_currents if s in self.sample.fits.get(c, {})]
                if not currents:
                    continue
                x     = np.asarray(currents, dtype=float) * 1e3
                y     = np.asarray([getter(self.sample.fits[c][s]["params"]) * scale for c in currents])
                macro = f"param{tex_tag(idx)}"
                color = self._side_color(s, sides)
                tables.append(format_inline_table(macro, ("I", "val"), zip(x, y)))
                plots.append(
                    f"    \\addplot[only marks, mark=*, mark size=1.8pt, color={color}] table[x=I, y=val] {{\\{macro}}};\n"
                    f"    \\addlegendentry{{${s}H$}}\n"
                    f"    \\addplot[no marks, line width=1pt, dashed, color={color}] table[x=I, y=val] {{\\{macro}}};"
                )

            axis = self._axis_block(
                f"{self._base_title()} -- {subtitle}",
                r"$I$ (mA)",
                ylabel,
                extra_opts="    enlarge x limits    = {abs=0.2},",
                plots="\n".join(plots),
            )
            doc        = build_standalone_doc("\n\n".join(tables) + "\n\n" + axis, preambles=(CURVE_COLORS_PREAMBLE,))
            fname      = f"{param.replace('/', '_')}.pdf"
            subdir     = os.path.join("parameters", side)
            out[param] = compile_tex_to_pdf(doc, self._out_path(subdir, fname))

        return out

    def export_all(self):
        """Clean latex/ and compile all .pdf figures in parallel under raw_full/, raw/, fit/, and parameters/."""
        shutil.rmtree(self.latex_dir, ignore_errors=True)
        for sub in ("raw_full", "raw", "fit", "parameters"):
            os.makedirs(os.path.join(self.latex_dir, sub), exist_ok=True)

        tasks = [
            (self.raw_full, (), {"original": False}),
            (self.raw_full, (), {"original": True}),
        ]
        for current in self.sample.get_currents():
            tasks.append((self.raw, (current,), {"side": "both"}))

        for current in sorted(self.sample.fits.keys()):
            for side in ("-", "+"):
                if side in self.sample.fits[current]:
                    tasks.append((self.fits, (current,), {"side": side}))

        if self.sample.fits:
            avail_param_sides = [
                s for s in ("+", "-")
                if any(s in self.sample.fits.get(c, {}) for c in self.sample.active_currents)
            ]
            param_sides = [*avail_param_sides, "both"] if len(avail_param_sides) == 2 else avail_param_sides
            for s in param_sides:
                tasks.append((self.opt_parameters, (), {"side": s}))

        run_parallel(tasks)
