"""LaTeX (pgfplots/standalone) plot generator for FreqSample."""

import os
import shutil

import numpy as np

from PythonSTFMR.constants import mu0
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
    "Vs"   : (r"$V_S$ ($\mu$V)",   r"$V_S$ vs. $f$",         1e6, lambda p: p["Vs"]),
    "Va"   : (r"$V_A$ ($\mu$V)",   r"$V_A$ vs. $f$",         1e6, lambda p: p["Va"]),
    "Hr"   : (r"$\mu_0 H_r$ (mT)", r"$H_r$ vs. $f$",         1e3, lambda p: p["Hr"]),
    "dH"   : (r"$\Delta H$ (mT)",  r"$\Delta H$ vs. $f$",    1e3, lambda p: p["dH"]),
    "Vs/Va": (r"$V_S / V_A$",      r"$V_S / V_A$ vs. $f$",   1.0, lambda p: p["Vs"] / p["Va"]),
}

_SIDE_COLOR = {"+": "curve_plus", "-": "curve_minus"}
_SIDE_MARK  = {"+": "triangle*",  "-": "triangle*"}


class FreqSampleLatex:
    """Builds inline-data pgfplots standalone PDFs inside DatosV2/Frecuencia/<name>/latex/."""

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
        freqs = self.sample.get_frequencies() if original else self.sample.active_frequencies
        if not freqs:
            return None

        h_sign     = -1.0 if (original and self.sample.info.get("h_inverted", False)) else 1.0
        v_inv      = {float(k) for k in self.sample.info.get("v_inverted", [])} if original else set()
        colors     = build_plasma_colors(len(freqs))
        color_defs = []
        tables     = []
        plots      = []
        for idx, (freq, rgb) in enumerate(zip(freqs, colors)):
            tag    = tex_tag(idx)
            sw     = self.sample.sweeps[freq]
            v_sign = -1.0 if freq in v_inv else 1.0
            macro  = f"rawtable{tag}"
            cname  = f"rawcol{tag}"
            r, g, b = (int(round(c * 255)) for c in rgb)
            color_defs.append(f"\\definecolor{{{cname}}}{{RGB}}{{{r},{g},{b}}}")
            tables.append(format_inline_table(macro, ("H", "V"), zip(sw["H"] * h_sign * 1e3, sw["V"] * v_sign * 1e6)))
            plots.append(
                f"    \\addplot[line width=1pt, mark=none, color={cname}] table[x=H, y=V] {{\\{macro}}};\n"
                f"    \\addlegendentry{{${freq/1e9:g}\\,\\mathrm{{GHz}}$}}"
            )

        sub   = "Raw (original)" if original else "Raw (activas)"
        axis  = self._axis_block(
            f"{self._base_title()} -- {sub}",
            r"$\mu_0 H$ (mT)",
            r"$V_{\mathrm{mix}}$ ($\mu$V)",
            extra_opts = "    enlarge x limits    = {abs=20},",
            plots      = "\n".join(plots),
        )
        doc   = build_standalone_doc("\n\n".join(tables) + "\n\n" + axis, preambles=("\n".join(color_defs),))
        fname = "raw_original.pdf" if original else "raw_active.pdf"
        return compile_tex_to_pdf(doc, self._out_path("raw_full", fname))

    def raw(self, freq, side="both"):
        """Compile raw_<f>GHz.pdf under latex/raw/."""
        freq = float(freq)
        if freq not in self.sample.sweeps:
            print(f"Frecuencia {freq/1e9:g} GHz no encontrada en sweeps.")
            return None

        sweep  = self.sample.sweeps[freq]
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
            f"{self._base_title()} -- {freq/1e9:g} GHz (raw)",
            r"$\mu_0 H$ (mT)",
            r"$V_{\mathrm{mix}}$ ($\mu$V)",
            plots="\n".join(plots),
        )
        doc = build_standalone_doc("\n\n".join(tables) + "\n\n" + axis, preambles=(CURVE_COLORS_PREAMBLE,))
        return compile_tex_to_pdf(doc, self._out_path("raw", f"raw_{freq/1e9:g}GHz.pdf"))

    def fits(self, freq, side="both", parts=("Vs", "Va", "fit", "raw")):
        """Compile fit_<f>GHz[_plus|_minus].pdf under latex/fit/ for an active frequency."""
        freq = float(freq)
        if freq not in self.sample.active_frequencies or freq not in self.sample.fits:
            print(f"Frecuencia {freq/1e9:g} GHz no está en las frecuencias activas.")
            return None

        sweep  = self.sample.sweeps[freq]
        sides  = self._resolve_sides(side)
        tables = []
        plots  = []

        for idx, s in enumerate(sides):
            if s not in self.sample.fits[freq]:
                continue
            H     = sweep[f"{s}H"]
            V     = sweep[f"{s}V"]
            p     = self.sample.fits[freq][s]["params"]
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

        axis   = self._axis_block(
            f"{self._base_title()} -- {freq/1e9:g} GHz (fit)",
            r"$\mu_0 H$ (mT)",
            r"$V_{\mathrm{mix}}$ ($\mu$V)",
            plots="\n".join(plots),
        )
        doc    = build_standalone_doc("\n\n".join(tables) + "\n\n" + axis, preambles=(CURVE_COLORS_PREAMBLE,))
        suffix = "" if side == "both" else ("_plus" if side == "+" else "_minus")
        return compile_tex_to_pdf(doc, self._out_path("fit", f"fit_{freq/1e9:g}GHz{suffix}.pdf"))

    def opt_parameters(self, side="both", parameters=("Vs", "Va", "Hr", "dH", "Vs/Va")):
        """Compile one PDF per requested fit parameter under latex/parameters/."""
        sides = self._resolve_sides(side)
        out   = {}

        for param in parameters:
            if param not in _PARAM_SPECS:
                raise ValueError(f"Unknown parameter '{param}'. Expected one of {list(_PARAM_SPECS.keys())}.")

            ylabel, subtitle, scale, getter = _PARAM_SPECS[param]
            tables = []
            plots  = []

            for idx, s in enumerate(sides):
                freqs = [f for f in self.sample.active_frequencies if s in self.sample.fits.get(f, {})]
                if not freqs:
                    continue
                x     = np.asarray(freqs) * 1e-9
                y     = np.asarray([getter(self.sample.fits[f][s]["params"]) * scale for f in freqs])
                macro = f"param{tex_tag(idx)}"
                color = self._side_color(s, sides)
                tables.append(format_inline_table(macro, ("f", "val"), zip(x, y)))
                plots.append(
                    f"    \\addplot[only marks, mark=*, mark size=1.8pt, color={color}] table[x=f, y=val] {{\\{macro}}};\n"
                    f"    \\addlegendentry{{${s}H$}}\n"
                    f"    \\addplot[no marks, line width=1pt, dashed, color={color}] table[x=f, y=val] {{\\{macro}}};"
                )

            axis = self._axis_block(
                f"{self._base_title()} -- {subtitle}",
                r"$f$ (GHz)",
                ylabel,
                extra_opts="    enlarge x limits    = {abs=1},",
                plots="\n".join(plots),
            )
            doc        = build_standalone_doc("\n\n".join(tables) + "\n\n" + axis, preambles=(CURVE_COLORS_PREAMBLE,))
            fname      = f"{param.replace('/', '_')}.pdf"
            subdir     = os.path.join("parameters", side)
            out[param] = compile_tex_to_pdf(doc, self._out_path(subdir, fname))

        return out

    def opt_linewidth(self, side="both"):
        """Compile linewidth.pdf under latex/physics/."""
        sides  = self._resolve_sides(side)
        gamma  = self.sample.props["gamma"]
        tables = []
        plots  = []

        for idx, s in enumerate(sides):
            if s not in self.sample.physics:
                continue
            ph      = self.sample.physics[s]
            freqs   = [f for f in self.sample.active_frequencies if s in self.sample.fits.get(f, {})]
            f_arr   = np.asarray(freqs)
            dh_mt   = np.asarray([self.sample.fits[f][s]["params"]["dH"] * 1e3 for f in freqs])
            f_grid  = np.linspace(f_arr.min(), f_arr.max(), 100)
            dh_line = (ph["dH0"] + (ph["alpha"] / gamma) * f_grid) * 1e3
            color   = self._side_color(s, sides)

            m_pts, m_fit = f"lwpts{tex_tag(idx)}", f"lwfit{tex_tag(idx)}"
            tables.append(format_inline_table(m_pts, ("f", "dH"), zip(f_arr * 1e-9, dh_mt)))
            tables.append(format_inline_table(m_fit, ("f", "fit"), zip(f_grid * 1e-9, dh_line)))
            plots.append(
                f"    \\addplot[only marks, mark=*, mark size=1.8pt, color={color}] table[x=f, y=dH] {{\\{m_pts}}};\n"
                f"    \\addlegendentry{{${s}H$}}\n"
                f"    \\addplot[no marks, dashed, line width=1pt, color={color}] table[x=f, y=fit] {{\\{m_fit}}};\n"
                f"    \\addlegendentry{{$\\alpha={ph['alpha']:.5f}$}}"
            )

        axis = self._axis_block(
            f"{self._base_title()} -- Linewidth",
            r"$f$ (GHz)",
            r"$\mu_0 \Delta H$ (mT)",
            plots="\n".join(plots),
        )
        doc    = build_standalone_doc("\n\n".join(tables) + "\n\n" + axis, preambles=(CURVE_COLORS_PREAMBLE,))
        subdir = os.path.join("physics", side)
        return compile_tex_to_pdf(doc, self._out_path(subdir, "linewidth.pdf"))

    def opt_kittel(self, side="both"):
        """Compile kittel.pdf under latex/physics/."""
        sides  = self._resolve_sides(side)
        gamma  = self.sample.props["gamma"]
        tables = []
        plots  = []

        for idx, s in enumerate(sides):
            if s not in self.sample.physics:
                continue
            ph      = self.sample.physics[s]
            freqs   = [f for f in self.sample.active_frequencies if s in self.sample.fits.get(f, {})]
            f_ghz   = np.asarray(freqs) * 1e-9
            hr_t    = np.asarray([abs(self.sample.fits[f][s]["params"]["Hr"]) for f in freqs])
            hr_grid = np.linspace(hr_t.min(), hr_t.max(), 100) / mu0
            f_fit   = mu0 * np.sqrt(hr_grid * (hr_grid + ph["M_eff"])) * gamma * 1e-9
            color   = self._side_color(s, sides)

            m_pts, m_fit = f"ktpts{tex_tag(idx)}", f"ktfit{tex_tag(idx)}"
            tables.append(format_inline_table(m_pts, ("Hr", "f"), zip(hr_t * 1e3, f_ghz)))
            tables.append(format_inline_table(m_fit, ("Hr", "fit"), zip(hr_grid * mu0 * 1e3, f_fit)))
            plots.append(
                f"    \\addplot[only marks, mark=*, mark size=1.8pt, color={color}] table[x=Hr, y=f] {{\\{m_pts}}};\n"
                f"    \\addlegendentry{{${s}H$}}\n"
                f"    \\addplot[no marks, dashed, line width=1pt, color={color}] table[x=Hr, y=fit] {{\\{m_fit}}};\n"
                f"    \\addlegendentry{{$M_{{\\mathrm{{eff}}}}={ph['M_eff']*1e-3:.1f}\\,\\mathrm{{kA/m}}$}}"
            )

        axis = self._axis_block(
            f"{self._base_title()} -- Kittel",
            r"$\mu_0 |H_r|$ (mT)",
            r"$f$ (GHz)",
            plots="\n".join(plots),
        )
        doc    = build_standalone_doc("\n\n".join(tables) + "\n\n" + axis, preambles=(CURVE_COLORS_PREAMBLE,))
        subdir = os.path.join("physics", side)
        return compile_tex_to_pdf(doc, self._out_path(subdir, "kittel.pdf"))

    def she_angle(self, side="both"):
        """Compile she_angle.pdf under latex/physics/."""
        sides  = self._resolve_sides(side)
        tables = []
        plots  = []

        for idx, s in enumerate(sides):
            if s not in self.sample.physics:
                continue
            ph      = self.sample.physics[s]
            by_freq = ph["sheAngle_by_freq"]
            f_ghz   = np.asarray(list(by_freq.keys())) * 1e-9
            she     = np.asarray(list(by_freq.values()))
            mean    = ph["sheAngle"]
            err     = ph["sheAngle_err"]
            color   = self._side_color(s, sides)

            m_pts, m_mean = f"shepts{tex_tag(idx)}", f"shemean{tex_tag(idx)}"
            tables.append(format_inline_table(m_pts, ("f", "she"), zip(f_ghz, she)))
            tables.append(format_inline_table(m_mean, ("f", "mean"), [(f_ghz.min(), mean), (f_ghz.max(), mean)]))
            plots.append(
                f"    \\addplot[only marks, mark=*, mark size=1.8pt, color={color}] table[x=f, y=she] {{\\{m_pts}}};\n"
                f"    \\addlegendentry{{${s}H$}}\n"
                f"    \\addplot[no marks, dashed, line width=1pt, color={color}] table[x=f, y=mean] {{\\{m_mean}}};\n"
                f"    \\addlegendentry{{${mean:.3f}\\pm{err:.3f}$}}"
            )

        axis = self._axis_block(
            f"{self._base_title()} -- Spin Hall Angle",
            r"$f$ (GHz)",
            r"$\theta_{\mathrm{SHE}}$",
            plots="\n".join(plots),
        )
        doc    = build_standalone_doc("\n\n".join(tables) + "\n\n" + axis, preambles=(CURVE_COLORS_PREAMBLE,))
        subdir = os.path.join("physics", side)
        return compile_tex_to_pdf(doc, self._out_path(subdir, "she_angle.pdf"))

    def export_all(self):
        """Clean latex/ and compile all .pdf figures in parallel under raw_full/, raw/, fit/, parameters/, and physics/."""
        shutil.rmtree(self.latex_dir, ignore_errors=True)
        for sub in ("raw_full", "raw", "fit", "parameters", "physics"):
            os.makedirs(os.path.join(self.latex_dir, sub), exist_ok=True)

        tasks = [
            (self.raw_full, (), {"original": False}),
            (self.raw_full, (), {"original": True}),
        ]
        for freq in self.sample.get_frequencies():
            tasks.append((self.raw, (freq,), {"side": "both"}))

        for freq in sorted(self.sample.fits.keys()):
            for side in ("-", "+"):
                if side in self.sample.fits[freq]:
                    tasks.append((self.fits, (freq,), {"side": side}))

        if self.sample.fits:
            avail_param_sides = [
                s for s in ("+", "-")
                if any(s in self.sample.fits.get(f, {}) for f in self.sample.active_frequencies)
            ]
            param_sides = [*avail_param_sides, "both"] if len(avail_param_sides) == 2 else avail_param_sides
            for s in param_sides:
                tasks.append((self.opt_parameters, (), {"side": s}))

        if self.sample.physics:
            avail_phys_sides = [s for s in ("+", "-") if s in self.sample.physics]
            phys_sides       = [*avail_phys_sides, "both"] if len(avail_phys_sides) == 2 else avail_phys_sides
            for s in phys_sides:
                tasks.append((self.opt_linewidth, (), {"side": s}))
                tasks.append((self.opt_kittel, (), {"side": s}))
                tasks.append((self.she_angle, (), {"side": s}))

        run_parallel(tasks)
