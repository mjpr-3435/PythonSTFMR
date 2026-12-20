"""Markdown optimization report generator for CurrentSample (VS Code Preview)."""

import os

from PythonSTFMR.frequency.sample.report import (
    _GOLD,
    _PARAM_HTML,
    _UNIT_HTML,
    _badge,
    _color_by_subset,
    _color_frequency,
    _fmt_fixed,
    _fmt_fixed_err,
    _method_badge,
    _opt_bound_style,
    _rgba_style,
    _rmse_badge,
    _td,
)


# ---- Public API


def write_current_report(sample, filename="resumen_optimizacion.md"):
    """Write a color-coded Markdown optimization summary inside sample.work_dir."""
    content  = _build_current_report(sample)
    out_path = os.path.join(sample.work_dir, filename)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)
    return out_path


# ---- Helpers privados


def _build_current_report(sample):
    lines = []
    lines.extend(_render_header(sample))
    lines.extend(_render_metadata(sample))
    lines.extend(_render_physics_section(sample))
    lines.extend(_render_fits_section(sample))
    lines.extend(_render_rows_details(sample))
    return "\n".join(lines).rstrip() + "\n"


def _render_header(sample):
    etiqueta = sample.info.get("etiqueta") or sample.name
    return [
        f"# Resumen de optimización — {etiqueta}",
        "",
        f"> **Carpeta:** `{sample.work_dir}`",
        "",
    ]


def _render_metadata(sample):
    info         = sample.info
    props        = sample.props
    all_currents = sample.get_currents()
    active       = sample.get_active_currents()
    raw_excl     = info.get("excluded_currents", {})
    excl_map     = (
        {float(k): str(v).strip() for k, v in raw_excl.items()}
        if isinstance(raw_excl, dict)
        else {float(k): "" for k in raw_excl}
    )
    excluded     = sorted(excl_map)
    raw_broken   = info.get("broken", {})
    broken_map   = {float(k): str(v).strip() for k, v in raw_broken.items()} if isinstance(raw_broken, dict) else {}
    broken       = sorted(broken_map)
    v_inv        = sorted({float(k) for k in info.get("v_inverted", [])})
    h_inv        = bool(info.get("h_inverted", False))
    h_inv_pill   = _badge("h_inverted: true", "#f59e0b", "#451a03") if h_inv else _badge("h_inverted: false", "#334155", "#f8fafc")
    review_done  = bool(info.get("review_done", False))
    review_pill  = _badge("review_done: true", "#22c55e", "#052e16") if review_done else _badge("review_done: false", "#f59e0b", "#451a03")

    active_str   = ", ".join(f"{c*1e3:g}" for c in active) if active else "—"
    excluded_str = ", ".join(f"{c*1e3:g}" for c in excluded) if excluded else "Ninguna"
    broken_str   = ", ".join(f"{c*1e3:g}" for c in broken) if broken else "Ninguna"
    v_inv_str    = ", ".join(f"{c*1e3:g}" for c in v_inv) if v_inv else "Ninguna"

    fm_nm     = float(info.get("fm_grosor", 0.0)) * 1e9
    hm_nm     = float(info.get("hm_grosor", 0.0)) * 1e9
    ms_kam    = float(props.get("Ms", 0.0)) * 1e-3
    gamma_ghz = float(props.get("gamma", 0.0)) * 1e-9
    freq_ghz  = float(info.get("frecuencia_ghz", 0.0))
    pot_dbm   = info.get("potencia_dbm", "—")

    lines = [
        "## 1. Ficha de la muestra",
        "",
        f"{h_inv_pill} &nbsp; {review_pill}",
        "",
        "| Parámetro | Valor | Parámetro | Valor |",
        "| :--- | :--- | :--- | :--- |",
        f"| **Estructura** | `{info.get('estructura', '—')}` | **Frecuencia / Potencia** | `{freq_ghz:g} GHz` / `{pot_dbm} dBm` |",
        f"| **FM / HM** | `{info.get('fm', '—')}` ({fm_nm:g} nm) / `{info.get('hm', '—')}` ({hm_nm:g} nm) | **$g$ / $\\alpha_{{\\mathrm{{FMR}}}}$** | `{props.get('g', '—')}` / `{props.get('alphaFMR', '—')}` |",
        f"| **$M_s$ / $\\mu_0 M_s$** | `{ms_kam:.1f}` kA/m / `{props.get('Ms_T', 0):.4f}` T | **$\\gamma$** | `{gamma_ghz:.3f}` GHz/T |",
        f"| **Incluidas (mA)** | `{active_str}` | **Excluidas (mA)** | `{excluded_str}` |",
        f"| **Rotas / `broken` (mA)** | `{broken_str}` | **$V$ invertida (mA)** | `{v_inv_str}` |",
        f"| **Proporción usada** | `{len(active)}/{len(all_currents)}` | | |",
        "",
    ]

    left  = '<img src="plots/raw_full/raw_active.jpg" style="width:100%;border-radius:6px;">'
    right = '<img src="plots/raw_full/raw_original.jpg" style="width:100%;border-radius:6px;">'
    lines.extend([
        '<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;align-items:start;">',
        f"  <div>{left}</div>",
        f"  <div>{right}</div>",
        "</div>",
        "",
    ])

    if any(excl_map.values()):
        lines.extend([
            "| $I$ (mA) — Excluidas | Razón |",
            "| :--- | :--- |",
        ])
        for c in excluded:
            reason = excl_map[c].replace("|", "\\|") or "—"
            lines.append(f"| `{c*1e3:g}` | {reason} |")
        lines.append("")

    if broken:
        lines.extend([
            "| $I$ (mA) — Rotas (`broken`) | Razón |",
            "| :--- | :--- |",
        ])
        for c in broken:
            reason = broken_map[c].replace("|", "\\|") or "—"
            lines.append(f"| `{c*1e3:g}` | {reason} |")
        lines.append("")

    return lines


def _render_physics_section(sample):
    lines = ["## 2. Resumen por lado", ""]
    if not sample.physics:
        lines.extend([
            "> [!WARNING]",
            "> No hay corrientes activas para calcular estadísticas de $\\mu_0 H_r$ y $\\Delta H$.",
            "",
        ])
        return lines

    lines.extend([
        "| Lado | $\\mu_0 H_{r,\\mathrm{Kittel}}$ (mT) | $\\mu_0 \\langle H_r \\rangle$ (mT) | $\\langle \\Delta H \\rangle$ (mT) |",
        "| :---: | :--- | :--- | :--- |",
    ])

    for side in ("+", "-"):
        if side not in sample.physics:
            continue
        ph        = sample.physics[side]
        side_pill = _badge(side, "#0ea5e9" if side == "+" else "#ec4899", "#ffffff")
        lines.append(
            f"| {side_pill} "
            f"| `{ph['Hr_kittel'] * 1e3:.2f}` "
            f"| {_fmt_fixed_err(ph['Hr_mean'] * 1e3, ph['Hr_err'] * 1e3, 2)} "
            f"| {_fmt_fixed_err(ph['dH_mean'] * 1e3, ph['dH_err'] * 1e3, 2)} |"
        )

    lines.append("")
    return lines


def _render_side_fits_table(side, entries):
    side_pill = _badge(side, "#0ea5e9" if side == "+" else "#ec4899", "#ffffff")
    lines     = [f"### Lado {side_pill}", ""]

    currents_ma = [float(c) * 1e3 for c, _ in entries]
    vs_uv       = [float(fit["params"]["Vs"]) * 1e6 for _, fit in entries]
    va_uv       = [float(fit["params"]["Va"]) * 1e6 for _, fit in entries]
    hr_mt       = [float(fit["params"]["Hr"]) * 1e3 for _, fit in entries]
    dh_mt       = [float(fit["params"]["dH"]) * 1e3 for _, fit in entries]

    c_styles  = _color_frequency(currents_ma)
    vs_styles = _color_by_subset(vs_uv)
    va_styles = _color_by_subset(va_uv)
    hr_styles = _color_by_subset(hr_mt)
    dh_styles = _color_by_subset(dh_mt)

    headers = [
        "<i>I</i> (mA)", "Método", "Calidad", "RMSE (&mu;V)", "RMSE rel.",
        "<i>V</i><sub>S</sub> (&mu;V)", "<i>V</i><sub>A</sub> (&mu;V)",
        "&mu;<sub>0</sub><i>H</i><sub>r</sub> (mT)", "&Delta;<i>H</i> (mT)",
        "<i>B</i> (&mu;V/T)", "<i>C</i> (&mu;V)",
    ]
    lines.append("<table>")
    lines.append("  <thead><tr>" + "".join(f"<th>{h}</th>" for h in headers) + "</tr></thead>")
    lines.append("  <tbody>")

    for i, (current, fit) in enumerate(entries):
        p          = fit["params"]
        rmse       = fit["rmse"]
        badge, rel = _rmse_badge(rmse, p["Vs"], p["Va"])

        cells = [
            _td(f"<strong>{currents_ma[i]:g}</strong>", c_styles[i]),
            _td(_method_badge(fit["method"])),
            _td(badge),
            _td(f"<code>{float(rmse)*1e6:.3f}</code>"),
            _td(f"<code>{rel*100:.2f}%</code>"),
            _td(f"<code>{vs_uv[i]:.2f}</code>", vs_styles[i]),
            _td(f"<code>{va_uv[i]:.2f}</code>", va_styles[i]),
            _td(f"<code>{hr_mt[i]:.2f}</code>", hr_styles[i]),
            _td(f"<code>{dh_mt[i]:.2f}</code>", dh_styles[i]),
            _td(f"<code>{float(p['B'])*1e6:.2f}</code>"),
            _td(f"<code>{float(p['C'])*1e6:.2f}</code>"),
        ]
        lines.append("    <tr>" + "".join(cells) + "</tr>")

    lines.extend(["  </tbody>", "</table>", ""])
    return lines


def _render_parameter_plots(sample):
    param_sub = next(
        (
            sub for sub in ("both", "+", "-")
            if os.path.isdir(os.path.join(sample.work_dir, "plots", "parameters", sub))
        ),
        None,
    )
    if param_sub is None:
        return []

    imgs = [
        f"plots/parameters/{param_sub}/{fname}"
        for fname in ("Hr.jpg", "dH.jpg", "Vs.jpg", "Va.jpg", "Vs_Va.jpg")
        if os.path.isfile(os.path.join(sample.work_dir, "plots", "parameters", param_sub, fname))
    ]
    if not imgs:
        return []

    lines = [
        '<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;align-items:start;">',
    ]
    for rel in imgs:
        lines.append(f'  <div><img src="{rel}" style="width:100%;border-radius:6px;"></div>')
    lines.extend(["</div>", ""])
    return lines


def _render_fits_section(sample):
    lines = ["## 3. Fits por corriente y lado", ""]
    if not sample.fits:
        lines.extend(["> [!NOTE]", "> No se ejecutaron fits.", ""])
        return lines

    lines.extend(_render_parameter_plots(sample))

    for side in ("+", "-"):
        entries = [
            (current, sample.fits[current][side])
            for current in sorted(sample.fits.keys())
            if side in sample.fits[current]
        ]
        if entries:
            lines.extend(_render_side_fits_table(side, entries))

    return lines


def _render_side_diag_col(sample, current, side):
    side_pill = _badge(side, "#0ea5e9" if side == "+" else "#ec4899", "#ffffff")
    if side not in sample.fits.get(current, {}):
        return (
            f'  <div style="border:1px dashed #475569;border-radius:6px;padding:12px;color:#94a3b8;">'
            f'<strong>Lado {side_pill}</strong><br><br>No hay datos para este lado.</div>'
        )

    fit       = sample.fits[current][side]
    rows      = fit.get("rows", [])
    headers   = ["Parámetro", "Unidad", "Límite inf.", "Semilla", "Óptimo", "Límite sup.", "Estado"]
    lim_style = "background-color: rgba(148, 163, 184, 0.16)"
    p0_style  = _rgba_style(_GOLD, 0.30)

    parts = [
        "  <div>",
        f'    <p><strong>Lado {side_pill}</strong> — {_method_badge(fit["method"])}</p>',
        "    <table>",
        "      <thead><tr>" + "".join(f"<th>{h}</th>" for h in headers) + "</tr></thead>",
        "      <tbody>",
    ]
    for r in rows:
        ok_badge  = _badge("OK", "#22c55e", "#052e16") if r.get("ok") else _badge("LIMITE", "#ef4444", "#ffffff")
        lo_str    = "&minus;&infin;" if r["lo"] is None else f"<code>{_fmt_fixed(r['lo'], 3)}</code>"
        hi_str    = "+&infin;" if r["hi"] is None else f"<code>{_fmt_fixed(r['hi'], 3)}</code>"
        opt_style = _opt_bound_style(r)
        pname     = _PARAM_HTML.get(r["name"], f"<code>{r['name']}</code>")
        punit     = _UNIT_HTML.get(r["unit"], f"<code>{r['unit']}</code>")
        cells = [
            _td(pname, align="left"),
            _td(punit),
            _td(lo_str, lim_style),
            _td(f"<code>{_fmt_fixed(r['p0'], 3)}</code>", p0_style),
            _td(f"<strong><code>{_fmt_fixed(r['opt'], 3)}</code></strong>", opt_style),
            _td(hi_str, lim_style),
            _td(ok_badge),
        ]
        parts.append("        <tr>" + "".join(cells) + "</tr>")

    parts.extend(["      </tbody>", "    </table>"])
    tag      = "plus" if side == "+" else "minus"
    rel_plot = f"plots/fit/fit_{current*1e3:g}mA_{tag}.jpg"
    parts.append(f'    <img src="{rel_plot}" style="width:100%;border-radius:6px;margin-top:8px;">')
    parts.append("  </div>")
    return "\n".join(parts)


def _render_rows_details(sample):
    if not sample.fits:
        return []

    lines = [
        "## 4. Diagnóstico de límites y semillas (`rows`)",
        "",
    ]

    for current in sorted(sample.fits.keys()):
        lines.append(f"### {current*1e3:g} mA")
        lines.append("")
        lines.append('<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;align-items:start;">')
        lines.append(_render_side_diag_col(sample, current, "-"))
        lines.append(_render_side_diag_col(sample, current, "+"))
        lines.append("</div>")
        lines.append("")

    return lines
