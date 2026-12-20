"""Markdown optimization report generator for FreqSample (VS Code Preview)."""

import os


_GREEN = (162, 201, 176)
_RED   = (232, 168, 168)
_GOLD  = (214, 184,  90)


# ---- Public API


def write_optimization_report(sample, filename="resumen_optimizacion.md"):
    """Write a color-coded Markdown optimization summary inside sample.work_dir."""
    content  = _build_optimization_report(sample)
    out_path = os.path.join(sample.work_dir, filename)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)
    return out_path


# ---- Helpers privados


def _build_optimization_report(sample):
    lines = []
    lines.extend(_render_header(sample))
    lines.extend(_render_metadata(sample))
    lines.extend(_render_physics_section(sample))
    lines.extend(_render_fits_section(sample))
    lines.extend(_render_rows_details(sample))
    return "\n".join(lines).rstrip() + "\n"


def _badge(text, bg, fg="#0f172a"):
    return (
        f'<span style="background:{bg};color:{fg};'
        f'padding:1px 6px;border-radius:4px;font-weight:600;font-size:0.85em;">'
        f"{text}</span>"
    )


def _color_text(text, color, bold=False):
    weight = "font-weight:600;" if bold else ""
    return f'<span style="color:{color};{weight}">{text}</span>'


def _fmt_sci(val, digits=3):
    if isinstance(val, str):
        return _color_text(val, "#f87171", bold=True)
    if val is None:
        return "—"
    return f"{float(val):.{digits}e}"


def _fmt_fixed(val, digits=3):
    if isinstance(val, str):
        return _color_text(val, "#f87171", bold=True)
    if val is None:
        return "—"
    return f"{float(val):.{digits}f}"


def _fmt_fixed_err(val, err, digits=3):
    if isinstance(val, str):
        return _color_text(val, "#f87171", bold=True)
    return f"`{float(val):.{digits}f}` ± `{float(err):.{digits}f}`"


def _rgba_style(rgb, alpha):
    fg = "#000000" if alpha >= 0.55 else "#f8fafc"
    return f"background-color: rgba({rgb[0]}, {rgb[1]}, {rgb[2]}, {alpha:.3f}); color: {fg}"


def _color_by_subset(values):
    pos = [v for v in values if v > 0]
    neg = [v for v in values if v < 0]

    max_pos = max(pos) if pos else None
    min_pos = min(pos) if pos else None
    max_neg = min(neg) if neg else None
    min_neg = max(neg) if neg else None

    styles = []
    for v in values:
        if v > 0 and max_pos is not None:
            alpha = 0.3 + 0.7 * (v - min_pos) / (max_pos - min_pos) if max_pos != min_pos else 1.0
            styles.append(_rgba_style(_GREEN, alpha))
        elif v < 0 and max_neg is not None:
            alpha = 0.3 + 0.7 * (abs(v) - abs(min_neg)) / (abs(max_neg) - abs(min_neg)) if max_neg != min_neg else 1.0
            styles.append(_rgba_style(_RED, alpha))
        else:
            styles.append("")
    return styles


def _color_frequency(values):
    if not values:
        return []
    vmin = min(values)
    vmax = max(values)
    styles = []
    for v in values:
        alpha = 0.3 + 0.7 * (v - vmin) / (vmax - vmin) if vmax != vmin else 1.0
        styles.append(_rgba_style(_GOLD, alpha))
    return styles


def _rmse_badge(rmse, vs, va):
    scale = max(abs(float(vs)) + abs(float(va)), 1e-15)
    rel   = float(rmse) / scale
    if rel < 0.05:
        return _badge("OK", "#22c55e", "#052e16"), rel
    if rel < 0.15:
        return _badge("REVISAR", "#f59e0b", "#451a03"), rel
    return _badge("ALTO", "#ef4444", "#ffffff"), rel


def _method_badge(method):
    if method == "caso1":
        return _badge("caso1", "#38bdf8", "#082f49")
    return _badge(str(method), "#a78bfa", "#2e1065")


def _td(content, cell_style="", align="center"):
    extra = f"{cell_style};" if cell_style else ""
    return f'<td style="text-align:{align};{extra}padding:4px 8px;">{content}</td>'


def _render_header(sample):
    etiqueta = sample.info.get("etiqueta") or sample.name
    return [
        f"# Resumen de optimización — {etiqueta}",
        "",
        f"> **Carpeta:** `{sample.work_dir}`",
        "",
    ]


def _render_metadata(sample):
    info        = sample.info
    props       = sample.props
    all_freqs   = sample.get_frequencies()
    active      = sample.get_active_frequencies()
    raw_excl    = info.get("excluded_frequencies", {})
    excl_map    = (
        {float(k): str(v).strip() for k, v in raw_excl.items()}
        if isinstance(raw_excl, dict)
        else {float(k): "" for k in raw_excl}
    )
    excluded    = sorted(excl_map)
    raw_broken  = info.get("broken", {})
    broken_map  = {float(k): str(v).strip() for k, v in raw_broken.items()} if isinstance(raw_broken, dict) else {}
    broken      = sorted(broken_map)
    v_inv       = sorted({float(k) for k in info.get("v_inverted", [])})
    h_inv       = bool(info.get("h_inverted", False))
    h_inv_pill  = _badge("h_inverted: true", "#f59e0b", "#451a03") if h_inv else _badge("h_inverted: false", "#334155", "#f8fafc")
    review_done = bool(info.get("review_done", False))
    review_pill = _badge("review_done: true", "#22c55e", "#052e16") if review_done else _badge("review_done: false", "#f59e0b", "#451a03")

    active_str   = ", ".join(f"{f/1e9:g}" for f in active) if active else "—"
    excluded_str = ", ".join(f"{f/1e9:g}" for f in excluded) if excluded else "Ninguna"
    broken_str   = ", ".join(f"{f/1e9:g}" for f in broken) if broken else "Ninguna"
    v_inv_str    = ", ".join(f"{f/1e9:g}" for f in v_inv) if v_inv else "Ninguna"

    fm_nm     = float(info.get("fm_grosor", 0.0)) * 1e9
    hm_nm     = float(info.get("hm_grosor", 0.0)) * 1e9
    ms_kam    = float(props.get("Ms", 0.0)) * 1e-3
    gamma_ghz = float(props.get("gamma", 0.0)) * 1e-9

    lines = [
        "## 1. Ficha de la muestra",
        "",
        f"{h_inv_pill} &nbsp; {review_pill}",
        "",
        "| Parámetro | Valor | Parámetro | Valor |",
        "| :--- | :--- | :--- | :--- |",
        f"| **Estructura** | `{info.get('estructura', '—')}` | **Potencia** | `{info.get('potencia_dbm', '—')} dBm` |",
        f"| **FM / HM** | `{info.get('fm', '—')}` ({fm_nm:g} nm) / `{info.get('hm', '—')}` ({hm_nm:g} nm) | **$g$ / $\\alpha_{{\\mathrm{{FMR}}}}$** | `{props.get('g', '—')}` / `{props.get('alphaFMR', '—')}` |",
        f"| **$M_s$ / $\\mu_0 M_s$** | `{ms_kam:.1f}` kA/m / `{props.get('Ms_T', 0):.4f}` T | **$\\gamma$** | `{gamma_ghz:.3f}` GHz/T |",
        f"| **Incluidas (GHz)** | `{active_str}` | **Excluidas (GHz)** | `{excluded_str}` |",
        f"| **Rotas / `broken` (GHz)** | `{broken_str}` | **$V$ invertida (GHz)** | `{v_inv_str}` |",
        f"| **Proporción usada** | `{len(active)}/{len(all_freqs)}` | | |",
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
            "| $f$ (GHz) — Excluidas | Razón |",
            "| :--- | :--- |",
        ])
        for f in excluded:
            reason = excl_map[f].replace("|", "\\|") or "—"
            lines.append(f"| `{f/1e9:g}` | {reason} |")
        lines.append("")

    if broken:
        lines.extend([
            "| $f$ (GHz) — Rotas (`broken`) | Razón |",
            "| :--- | :--- |",
        ])
        for f in broken:
            reason = broken_map[f].replace("|", "\\|") or "—"
            lines.append(f"| `{f/1e9:g}` | {reason} |")
        lines.append("")

    return lines


def _render_physics_section(sample):
    lines = ["## 2. Física global por lado", ""]
    if not sample.physics:
        lines.extend([
            "> [!WARNING]",
            "> No hay suficientes frecuencias activas (< 2) para ajustar $\\alpha$, $M_{\\mathrm{eff}}$ y $\\theta_{\\mathrm{SHE}}$.",
            "",
        ])
        return lines

    lines.extend([
        "| Lado | $\\alpha$ | $\\Delta H_0$ (mT) | $M_{\\mathrm{eff}}$ (kA/m) | $\\theta_{\\mathrm{SHE}}$ | $\\theta_{\\mathrm{SHE}}^{-1}$ |",
        "| :---: | :--- | :--- | :--- | :--- | :--- |",
    ])

    has_div_zero = False
    for side in ("+", "-"):
        if side not in sample.physics:
            continue
        ph = sample.physics[side]
        if isinstance(ph["inv_sheAngle"], str):
            has_div_zero = True
            inv_str = _color_text(ph["inv_sheAngle"], "#f87171", bold=True)
        else:
            inv_str = _fmt_fixed_err(ph["inv_sheAngle"], ph["inv_sheAngle_err"], 3)

        side_pill = _badge(side, "#0ea5e9" if side == "+" else "#ec4899", "#ffffff")
        lines.append(
            f"| {side_pill} "
            f"| {_fmt_fixed_err(ph['alpha'], ph['alpha_err'], 5)} "
            f"| {_fmt_fixed_err(ph['dH0'] * 1e3, ph['dH0_err'] * 1e3, 3)} "
            f"| {_fmt_fixed_err(ph['M_eff'] * 1e-3, ph['M_eff_err'] * 1e-3, 2)} "
            f"| {_fmt_fixed_err(ph['sheAngle'], ph['sheAngle_err'], 3)} "
            f"| {inv_str} |"
        )

    lines.append("")
    if has_div_zero:
        lines.extend([
            "> [!WARNING]",
            "> Se detectó `Divided By Zero` en `inv_sheAngle` porque la media de `sheAngle` resultó 0.",
            "",
        ])
    return lines


def _render_side_fits_table(side, entries, she_lookup):
    side_pill = _badge(side, "#0ea5e9" if side == "+" else "#ec4899", "#ffffff")
    lines = [f"### Lado {side_pill}", ""]

    freqs_ghz = [float(freq) / 1e9 for freq, _ in entries]
    vs_uv     = [float(fit["params"]["Vs"]) * 1e6 for _, fit in entries]
    va_uv     = [float(fit["params"]["Va"]) * 1e6 for _, fit in entries]
    hr_mt     = [float(fit["params"]["Hr"]) * 1e3 for _, fit in entries]
    dh_mt     = [float(fit["params"]["dH"]) * 1e3 for _, fit in entries]

    f_styles  = _color_frequency(freqs_ghz)
    vs_styles = _color_by_subset(vs_uv)
    va_styles = _color_by_subset(va_uv)
    hr_styles = _color_by_subset(hr_mt)
    dh_styles = _color_by_subset(dh_mt)

    headers = [
        "<i>f</i> (GHz)", "Método", "Calidad", "RMSE (&mu;V)", "RMSE rel.",
        "<i>V</i><sub>S</sub> (&mu;V)", "<i>V</i><sub>A</sub> (&mu;V)",
        "&mu;<sub>0</sub><i>H</i><sub>r</sub> (mT)", "&Delta;<i>H</i> (mT)",
        "<i>B</i> (&mu;V/T)", "<i>C</i> (&mu;V)", "&theta;<sub>SHE</sub>",
    ]
    lines.append("<table>")
    lines.append("  <thead><tr>" + "".join(f"<th>{h}</th>" for h in headers) + "</tr></thead>")
    lines.append("  <tbody>")

    for i, (freq, fit) in enumerate(entries):
        p          = fit["params"]
        rmse       = fit["rmse"]
        badge, rel = _rmse_badge(rmse, p["Vs"], p["Va"])
        she_val    = she_lookup.get((float(freq), side))
        she_str    = f"<code>{_fmt_fixed(she_val, 3)}</code>" if she_val is not None else "—"

        cells = [
            _td(f"<strong>{freqs_ghz[i]:.3f}</strong>", f_styles[i]),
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
            _td(she_str),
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
    lines = ["## 3. Fits por frecuencia y lado", ""]
    if not sample.fits:
        lines.extend(["> [!NOTE]", "> No se ejecutaron fits.", ""])
        return lines

    lines.extend(_render_parameter_plots(sample))

    she_lookup = {}
    for side, ph in sample.physics.items():
        for freq, she_val in ph.get("sheAngle_by_freq", {}).items():
            she_lookup[(float(freq), side)] = she_val

    for side in ("+", "-"):
        entries = [
            (freq, sample.fits[freq][side])
            for freq in sorted(sample.fits.keys())
            if side in sample.fits[freq]
        ]
        if entries:
            lines.extend(_render_side_fits_table(side, entries, she_lookup))

    return lines


def _opt_bound_style(r):
    if not r.get("ok"):
        return _rgba_style(_RED, 0.75)

    opt = float(r["opt"])
    lo  = None if r["lo"] is None else float(r["lo"])
    hi  = None if r["hi"] is None else float(r["hi"])

    near_lo = lo is not None and abs(opt - lo) <= max(abs(lo) * 0.02, 1e-6)
    near_hi = hi is not None and abs(hi - opt) <= max(abs(hi) * 0.02, 1e-6)
    if near_lo or near_hi:
        return _rgba_style(_GOLD, 0.55)
    return _rgba_style(_GREEN, 0.45)


_PARAM_HTML = {
    "Vs": "<i>V</i><sub>S</sub>",
    "Va": "<i>V</i><sub>A</sub>",
    "Hr": "&mu;<sub>0</sub><i>H</i><sub>r</sub>",
    "dH": "&Delta;<i>H</i>",
    "B" : "<i>B</i>",
    "C" : "<i>C</i>",
}

_UNIT_HTML = {
    "μV"  : "&mu;V",
    "mT"  : "mT",
    "μV/T": "&mu;V/T",
}


def _render_side_diag_col(sample, freq, side):
    side_pill = _badge(side, "#0ea5e9" if side == "+" else "#ec4899", "#ffffff")
    if side not in sample.fits.get(freq, {}):
        return (
            f'  <div style="border:1px dashed #475569;border-radius:6px;padding:12px;color:#94a3b8;">'
            f'<strong>Lado {side_pill}</strong><br><br>No hay datos para este lado.</div>'
        )

    fit       = sample.fits[freq][side]
    rows      = fit.get("rows", [])
    headers   = ["Parámetro", "Unidad", "Límite inf.", "Semilla", "Óptimo", "Límite sup.", "Estado"]
    lim_style = "background-color: rgba(148, 163, 184, 0.16)"
    p0_style  = _rgba_style(_GOLD, 0.30)

    parts = [
        f'  <div>',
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
    rel_plot = f"plots/fit/fit_{freq/1e9:g}GHz_{tag}.jpg"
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

    for freq in sorted(sample.fits.keys()):
        lines.append(f"### {freq/1e9:g} GHz")
        lines.append("")
        lines.append('<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;align-items:start;">')
        lines.append(_render_side_diag_col(sample, freq, "-"))
        lines.append(_render_side_diag_col(sample, freq, "+"))
        lines.append("</div>")
        lines.append("")

    return lines
