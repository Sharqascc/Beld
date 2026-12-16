"""Self-contained HTML client report bundling SVG + tables."""
from datetime import datetime
from html import escape


def _fmt_inr(v):
    try:
        n = int(round(float(v)))
    except Exception:
        return str(v)
    s = str(n)
    if len(s) <= 3:
        return "Rs " + s
    last3 = s[-3:]
    rest = s[:-3]
    groups = []
    while len(rest) > 2:
        groups.append(rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.append(rest)
    return "Rs " + ",".join(reversed(groups)) + "," + last3


def build_html_report(plan, svg_text):
    meta = getattr(plan, "metadata", None) or {}
    sched = meta.get("room_schedule") or {}
    rep = meta.get("compliance_report") or {}
    cost = meta.get("cost_estimate") or {}

    parts = []
    parts.append('<!DOCTYPE html>')
    parts.append('<html lang="en"><head><meta charset="utf-8">')
    parts.append('<title>Floor Plan Report</title>')
    parts.append('<style>')
    parts.append("""
body{font-family:'Helvetica Neue',Arial,sans-serif;max-width:1200px;margin:40px auto;padding:0 20px;color:#222;}
h1{font-weight:700;color:#222;border-bottom:2px solid #222;padding-bottom:8px;}
h2{font-weight:600;color:#444;margin-top:32px;}
table{border-collapse:collapse;width:100%;margin:12px 0;font-size:14px;}
th,td{border:1px solid #ddd;padding:8px 12px;text-align:left;}
th{background:#f5f5f5;font-weight:600;}
.pass{color:#070;font-weight:700;}
.fail{color:#c00;font-weight:700;}
svg{max-width:100%;height:auto;border:1px solid #ddd;margin:20px 0;background:#fafafa;}
.meta{color:#888;font-size:12px;}
mat-swatch{display:inline-block;width:24px;height:24px;border:1px solid #999;vertical-align:middle;margin-right:8px;}
.mat-row{margin:6px 0;}
""")
    parts.append('</style></head><body>')

    parts.append('<h1>Floor Plan Report</h1>')
    parts.append(f'<p class="meta">Generated: {datetime.now().strftime("%Y-%m-%d %H:%M")} — Beld</p>')

    # Brief info from metadata
    brief = meta.get("brief_text") or ""
    if brief:
        parts.append(f'<p><b>Brief:</b> {escape(brief)}</p>')
    else:
        parts.append('<p><b>Brief:</b> 2 bedroom house, 500 m² plot, Vadodara, '
                     'one car parking, open kitchen, natural light.</p>')

    # Floor plan SVG
    parts.append('<h2>Floor Plan</h2>')
    parts.append(svg_text)

    # Room schedule
    if sched and sched.get("entries"):
        parts.append('<h2>Room Schedule</h2>')
        parts.append('<table><thead><tr>'
                     '<th>Room</th><th>Type</th><th>Width (m)</th><th>Depth (m)</th>'
                     '<th>Area (m²)</th><th>Orientation</th></tr></thead><tbody>')
        for e in sched["entries"]:
            parts.append(
                f'<tr><td>{escape(str(e.get("name","")))}</td>'
                f'<td>{escape(str(e.get("type","")))}</td>'
                f'<td>{e.get("width_m",0):.2f}</td>'
                f'<td>{e.get("depth_m",0):.2f}</td>'
                f'<td>{e.get("area_m2",0):.2f}</td>'
                f'<td>{escape(str(e.get("orientation","")))}</td></tr>'
            )
        parts.append('</tbody></table>')
        parts.append(f'<p class="meta">Total built-up: '
                     f'<b>{sched.get("total_area_m2",0):.1f} m²</b> '
                     f'across {sched.get("n_rooms",0)} rooms.</p>')

    # Compliance
    if rep:
        parts.append(f'<h2>Compliance ({escape(rep.get("authority",""))})</h2>')
        if rep.get("passed"):
            parts.append(f'<p class="pass">PASS — {rep.get("n_rules",0)} rules checked</p>')
        else:
            parts.append(f'<p class="fail">FAIL — {rep.get("n_errors",0)} of '
                         f'{rep.get("n_rules",0)} rules</p>')
        rules = rep.get("rules", [])
        if rules:
            parts.append('<table><thead><tr><th>Code</th><th>Description</th>'
                         '<th>Limit</th><th>Actual</th><th>Result</th></tr></thead><tbody>')
            for r in rules:
                res = '<span class="pass">PASS</span>' if r.get("passed") else '<span class="fail">FAIL</span>'
                parts.append(
                    f'<tr><td>{escape(str(r.get("code","")))}</td>'
                    f'<td>{escape(str(r.get("description","")))}</td>'
                    f'<td>{escape(str(r.get("limit","")))}</td>'
                    f'<td>{escape(str(r.get("actual","")))}</td>'
                    f'<td>{res}</td></tr>'
                )
            parts.append('</tbody></table>')

    # Cost estimate
    if cost:
        parts.append('<h2>Cost Estimate</h2>')
        parts.append(f'<p>Built-up: <b>{cost.get("built_up_m2",0):.1f} m²</b> '
                     f'({cost.get("built_up_sqft",0):.0f} sqft) at '
                     f'<b>Rs {cost.get("rate_per_sqft",0):.0f}/sqft</b></p>')
        parts.append(f'<p style="font-size:20px;font-weight:700;">'
                     f'Total: {_fmt_inr(cost.get("total_inr",0))}</p>')
        bd = cost.get("breakdown") or {}
        parts.append('<table><thead><tr><th>Category</th><th>Amount</th></tr></thead><tbody>')
        for k, v in bd.items():
            parts.append(f'<tr><td>{escape(k.capitalize())}</td><td>{_fmt_inr(v)}</td></tr>')
        parts.append('</tbody></table>')

    # Material palette
    from beld.presentation import MATERIALS
    parts.append('<h2>Material Palette</h2>')
    for m in MATERIALS:
        parts.append(
            f'<div class="mat-row"><span class="mat-swatch" '
            f'style="background:{escape(m["color"])}"></span>'
            f'<b>{escape(m["name"])}</b> — {escape(m["use"])}</div>'
        )

    parts.append('<footer class="meta" style="margin-top:40px;padding-top:20px;'
                 'border-top:1px solid #ddd;">Generated by Beld — print to PDF '
                 '(Ctrl+P) for client handover.</footer>')
    parts.append('</body></html>')
    return "\n".join(parts)


def write_html_report(plan, svg_text, path):
    html = build_html_report(plan, svg_text)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path
