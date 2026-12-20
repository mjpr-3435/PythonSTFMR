"""Markdown global report generator for FreqAnalyzer (VS Code Preview)."""

import os

from PythonSTFMR.frequency.sample.report import _badge, _color_text, _fmt_fixed_err


# ---- Public API


def write_analyzer_report(analyzer, filename="resumen_frecuencia.md"):
    """Write a global multi-sample Markdown summary inside analyzer.base_dir."""
    content  = _build_analyzer_report(analyzer)
    out_path = os.path.join(analyzer.base_dir, filename)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)
    return out_path


# ---- Helpers privados


def _build_analyzer_report(analyzer):
    lines = [
        "# Resumen global — Frecuencia",
        "",
        f"> **Carpeta:** `{analyzer.base_dir}` &nbsp;|&nbsp; **Muestras:** `{len(analyzer.samples)}`",
        "",
        "## 1. Resumen por muestra",
        "",
        "| Muestra | $t_{\\mathrm{FM}}$ (nm) | Potencia | Lado | $\\alpha$ | $\\Delta H_0$ (mT) | $M_{\\mathrm{eff}}$ (kA/m) | $\\theta_{\\mathrm{SHE}}$ | $\\theta_{\\mathrm{SHE}}^{-1}$ | `review_done` |",
        "| :--- | :---: | :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: |",
    ]

    for sample in analyzer.samples:
        info        = sample.info
        t_fm_nm     = float(info["fm_grosor"]) * 1e9
        pot         = info.get("potencia_dbm", "—")
        review_done = bool(info.get("review_done", False))
        rev_badge   = _badge("true", "#22c55e", "#052e16") if review_done else _badge("false", "#f59e0b", "#451a03")
        link        = f"[{sample.name}]({sample.name.replace(' ', '%20')}/resumen_optimizacion.md)"

        for side in ("+", "-"):
            if side not in sample.physics:
                continue
            ph        = sample.physics[side]
            side_pill = _badge(side, "#0ea5e9" if side == "+" else "#ec4899", "#ffffff")
            inv_str   = (
                _color_text(ph["inv_sheAngle"], "#f87171", bold=True)
                if isinstance(ph["inv_sheAngle"], str)
                else _fmt_fixed_err(ph["inv_sheAngle"], ph["inv_sheAngle_err"], 3)
            )
            lines.append(
                f"| {link} "
                f"| `{t_fm_nm:g}` "
                f"| `{pot} dBm` "
                f"| {side_pill} "
                f"| {_fmt_fixed_err(ph['alpha'], ph['alpha_err'], 5)} "
                f"| {_fmt_fixed_err(ph['dH0'] * 1e3, ph['dH0_err'] * 1e3, 3)} "
                f"| {_fmt_fixed_err(ph['M_eff'] * 1e-3, ph['M_eff_err'] * 1e-3, 2)} "
                f"| {_fmt_fixed_err(ph['sheAngle'], ph['sheAngle_err'], 3)} "
                f"| {inv_str} "
                f"| {rev_badge} |"
            )

    lines.append("")
    if analyzer.div_zero_entries:
        affected = ", ".join(f"`{name}` (`{side}`)" for name, side in analyzer.div_zero_entries)
        lines.extend([
            "> [!WARNING]",
            f"> Se omitieron del cálculo de $\\theta_{{\\mathrm{{SHE}}}}^{{-1}}$ por `Divided By Zero`: {affected}.",
            "",
        ])

    lines.extend(["## 2. Promedios agrupados por grosor", ""])
    for param, meta in analyzer.PARAMETERS.items():
        gr = analyzer.grouped.get(param)
        if not gr or not gr["x"]:
            continue
        x_hdr = "$t_{\\mathrm{FM}}^{-1}$ ($\\mathrm{nm}^{-1}$)" if meta.get("inv_x") else "$t_{\\mathrm{FM}}$ (nm)"
        lines.extend([
            f"### ${meta['symbol']}$ ({gr['source']})",
            "",
            f"| {x_hdr} | Media | Desv. estándar | $N$ |",
            "| :---: | :--- | :--- | :---: |",
        ])
        digits = 5 if param == "alpha" else (2 if param == "M_eff" else 3)
        for x, y, err, cnt in zip(gr["x"], gr["y"], gr["err"], gr["count"]):
            lines.append(f"| `{x:.4g}` | `{y:.{digits}f}` | `{err:.{digits}f}` | `{cnt}` |")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"
