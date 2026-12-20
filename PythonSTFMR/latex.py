"""Shared pgfplots/standalone LaTeX builders and pdflatex compiler."""

from concurrent.futures import ThreadPoolExecutor, as_completed
import os
import shutil
import subprocess
import tempfile


LATEX_TRASH_DIR = ".latex_trash"

FUSION_PREAMBLE = r"""\definecolor{fusion1}{RGB}{12,7,134}
\definecolor{fusion2}{RGB}{58,4,154}
\definecolor{fusion3}{RGB}{94,0,165}
\definecolor{fusion4}{RGB}{127,3,167}
\definecolor{fusion5}{RGB}{158,25,156}
\definecolor{fusion6}{RGB}{183,48,138}
\definecolor{fusion7}{RGB}{205,73,117}
\definecolor{fusion8}{RGB}{223,98,98}
\definecolor{fusion9}{RGB}{239,125,79}
\definecolor{fusion10}{RGB}{249,153,61}
\definecolor{fusion11}{RGB}{253,185,43}

\pgfplotscreateplotcyclelist{fusion}{
    {fusion1},
    {fusion2},
    {fusion3},
    {fusion4},
    {fusion5},
    {fusion6},
    {fusion7},
    {fusion8},
    {fusion9},
    {fusion10},
    {fusion11},
}"""

CURVE_COLORS_PREAMBLE = r"""\definecolor{curve_color}{RGB}{223,98,98}
\definecolor{curve_plus}{RGB}{31,119,180}
\definecolor{curve_minus}{RGB}{214,39,40}
\definecolor{curve_vs}{RGB}{31,119,180}
\definecolor{curve_va}{RGB}{255,127,14}"""

AXIS_BASE_OPTIONS = r"""    width               = 12cm,
    height              = 8cm,
    grid                = both,
    grid style          = {line width=0.1pt, draw=gray!30},
    major grid style    = {line width=0.2pt, draw=gray!50},
    tick label style    = {font=\normalsize},
    label style         = {font=\Large},
    title style         = {font=\large},
    legend cell align   = left,
    legend style        = {
        draw        = none,
        fill        = white,
        font        = \normalsize,
        at          = {(1.02,0.98)},
        anchor      = north west
    },"""


# ---- Public API


def build_standalone_doc(body, preambles=()):
    """Wrap pgfplots tables and tikzpictures in a standalone LaTeX document."""
    extra = "\n\n".join(p for p in preambles if p)
    parts = [
        r"\documentclass[tikz]{standalone}",
        r"\usepackage{pgfplots}",
        r"\usepackage{pgfplotstable}",
        r"\pgfplotsset{compat=1.18}",
    ]
    if extra:
        parts.append(extra)
    parts.extend([
        r"\begin{document}",
        body,
        r"\end{document}",
    ])
    return "\n\n".join(parts) + "\n"


def tex_tag(idx):
    """Convert non-negative integer to letters-only TeX macro suffix (AA, AB, ...)."""
    return chr(ord("A") + (idx // 26)) + chr(ord("A") + (idx % 26))


def format_inline_table(macro_name, columns, rows):
    """Format a whitespace-separated inline \\pgfplotstableread block."""
    header = " ".join(columns)
    lines  = [f"\\pgfplotstableread{{", header]
    for row in rows:
        lines.append(" ".join(f"{val:.6g}" if isinstance(val, float) else str(val) for val in row))
    lines.append(f"}}\\{macro_name}")
    return "\n".join(lines)


def compile_tex_to_pdf(tex_source, out_pdf, trash_dir=LATEX_TRASH_DIR):
    """Write dummy.tex in an isolated job dir under trash_dir, compile, move PDF, and clean up."""
    os.makedirs(trash_dir, exist_ok=True)
    job_dir   = tempfile.mkdtemp(prefix="job_", dir=trash_dir)
    dummy_tex = os.path.join(job_dir, "dummy.tex")
    dummy_pdf = os.path.join(job_dir, "dummy.pdf")

    try:
        with open(dummy_tex, "w", encoding="utf-8") as f:
            f.write(tex_source)

        proc = subprocess.run(
            [
                "pdflatex",
                "-interaction=nonstopmode",
                "-halt-on-error",
                "dummy.tex",
            ],
            cwd            = job_dir,
            capture_output = True,
            text           = True,
            encoding       = "utf-8",
            errors         = "replace",
        )

        if proc.returncode != 0 or not os.path.exists(dummy_pdf):
            tail = "\n".join(proc.stdout.splitlines()[-25:])
            raise RuntimeError(f"pdflatex failed for {out_pdf}:\n{tail}")

        os.makedirs(os.path.dirname(out_pdf), exist_ok=True)
        shutil.move(dummy_pdf, out_pdf)
        return out_pdf
    finally:
        shutil.rmtree(job_dir, ignore_errors=True)


def run_parallel(tasks, max_workers=None, verbose=True):
    """Execute (fn, args, kwargs) LaTeX compilation tasks in parallel."""
    workers = max_workers or min(8, os.cpu_count() or 4)
    total   = len(tasks)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        future_map = {pool.submit(fn, *args, **kwargs): idx for idx, (fn, args, kwargs) in enumerate(tasks)}
        results    = [None] * total
        for done, fut in enumerate(as_completed(future_map), 1):
            idx = future_map[fut]
            res = fut.result()
            results[idx] = res
            if verbose:
                if isinstance(res, (list, tuple)):
                    label = ", ".join(os.path.basename(p) for p in res if p)
                elif isinstance(res, dict):
                    label = ", ".join(os.path.basename(p) for p in res.values() if p)
                elif res:
                    label = os.path.basename(res)
                else:
                    label = tasks[idx][0].__name__
                print(f"  [latex {done}/{total}] {label}", flush=True)
        return results
