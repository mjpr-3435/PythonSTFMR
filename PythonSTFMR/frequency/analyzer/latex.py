"""Multi-sample LaTeX (pgfplots/standalone) generator for FreqAnalyzer."""

import os
import shutil

from PythonSTFMR.latex import (
    AXIS_BASE_OPTIONS,
    CURVE_COLORS_PREAMBLE,
    build_standalone_doc,
    compile_tex_to_pdf,
    format_inline_table,
    run_parallel,
    tex_tag,
)


_SIDE_COLOR = {"+": "curve_plus", "-": "curve_minus"}


class FreqAnalyzerLatex:
    """Builds inline-data pgfplots standalone PDFs inside DatosV2/Frecuencia/latex/."""

    def __init__(self, analyzer):
        self.analyzer  = analyzer
        self.latex_dir = os.path.join(analyzer.base_dir, ".latex")

    # ---- Helpers privados

    def _resolve_sides(self, side):
        if side == "both":
            return ("-", "+")
        if side in ("+", "-"):
            return (side,)
        raise ValueError(f"Invalid side '{side}'. Expected '+', '-', or 'both'.")

    def _out_path(self, subdir, filename):
        return os.path.join(self.latex_dir, subdir, filename)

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

    def parameter(self, param, grouped=False, side="both"):
        """Compile individual or grouped parameter PDF under DatosV2/Frecuencia/latex/."""
        if param not in self.analyzer.PARAMETERS:
            raise ValueError(f"Unknown parameter '{param}'. Expected one of {list(self.analyzer.PARAMETERS.keys())}.")

        meta     = self.analyzer.PARAMETERS[param]
        symbol   = meta["symbol"]
        unit     = meta["unit"]
        x_symbol = meta["x_symbol"]
        x_unit   = meta["x_unit"]
        tables   = []
        plots    = []

        if grouped:
            gr    = self.analyzer.grouped[param]
            macro = "grpdata"
            tables.append(format_inline_table(macro, ("x", "y", "err"), zip(gr["x"], gr["y"], gr["err"])))
            plots.append(
                f"    \\addplot[only marks, mark=diamond*, mark size=2.2pt, color=curve_color, "
                f"error bars/.cd, y dir=both, y explicit] table[x=x, y=y, y error=err] {{\\{macro}}};\n"
                f"    \\addlegendentry{{$\\mathrm{{Promedio}}\\ ({gr['source']})$}}"
            )
            ref = self.analyzer.get_reference_series(param)
            if ref is not None:
                rx, ry, rlabel = ref
                tables.append(format_inline_table("refdata", ("x", "y"), zip(rx, ry)))
                plots.append(
                    f"    \\addplot[only marks, mark=x, mark size=2.4pt, color=black] "
                    f"table[x=x, y=y] {{\\refdata}};\n"
                    f"    \\addlegendentry{{{rlabel}}}"
                )
            subdir = "grouped"
        else:
            by_side = self.analyzer.series[param]
            for idx, s in enumerate(self._resolve_sides(side)):
                sd = by_side[s]
                if not sd["x"]:
                    continue
                macro = f"inddata{tex_tag(idx)}"
                color = _SIDE_COLOR[s]
                mark  = "square*" if s == "+" else "*"
                tables.append(format_inline_table(macro, ("x", "y", "err"), zip(sd["x"], sd["y"], sd["err"])))
                plots.append(
                    f"    \\addplot[only marks, mark={mark}, mark size=1.8pt, color={color}, "
                    f"error bars/.cd, y dir=both, y explicit] table[x=x, y=y, y error=err] {{\\{macro}}};\n"
                    f"    \\addlegendentry{{$\\mathrm{{Lado}}\\ {s}$}}"
                )
            subdir = "individual"

        x_ticks    = self.analyzer.grouped[param]["x"]
        extra_opts = ""
        if x_ticks:
            tick_vals  = ",".join(f"{x:.4g}" for x in x_ticks)
            tick_lbls  = ",".join(f"{x:.3g}" for x in x_ticks)
            extra_opts = f"    xtick               = {{{tick_vals}}},\n    xticklabels         = {{{tick_lbls}}},"

        ylabel = f"${symbol}\\ {unit}$" if unit else f"${symbol}$"
        axis   = self._axis_block(
            f"${symbol}$ vs. ${x_symbol}$",
            f"${x_symbol}\\ {x_unit}$",
            ylabel,
            extra_opts=extra_opts,
            plots="\n".join(plots),
        )
        doc = build_standalone_doc("\n\n".join(tables) + "\n\n" + axis, preambles=(CURVE_COLORS_PREAMBLE,))
        return compile_tex_to_pdf(doc, self._out_path(subdir, f"{param}.pdf"))

    def export_all(self):
        """Clean DatosV2/Frecuencia/.latex/ and compile individual and grouped .pdf figures in parallel."""
        shutil.rmtree(self.latex_dir, ignore_errors=True)
        for sub in ("individual", "grouped"):
            os.makedirs(os.path.join(self.latex_dir, sub), exist_ok=True)

        tasks = []
        for param in self.analyzer.PARAMETERS:
            tasks.append((self.parameter, (param,), {"grouped": False, "side": "both"}))
            tasks.append((self.parameter, (param,), {"grouped": True,  "side": "both"}))

        run_parallel(tasks)
