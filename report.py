"""One printable page per person: chart, solar returns and dashas.

Open the HTML file in a browser and use Print, Save as PDF.
"""
from datetime import timedelta
from html import escape

from vedic_chart import SIGNS, dasha_rows, dms, to_svg

STYLE = """
body{font:14px/1.5 sans-serif;color:#222;max-width:1000px;margin:24px auto;
padding:0 16px}h1,h2,h3{color:#7a2e1d}table{border-collapse:collapse;
width:100%;margin:12px 0}th,td{text-align:left;padding:4px 8px;
border-bottom:1px solid #ddd}th{background:#f6ece4}
.charts{display:flex;gap:24px;flex-wrap:wrap}.charts figure{margin:0;
width:320px}figcaption{font-weight:bold;margin-bottom:6px}
.warn{background:#fff4cc;padding:8px}.wide{overflow-x:auto}
@media print{h2{break-before:page}tr,figure{break-inside:avoid}
thead{display:table-header-group}body{margin:0;font-size:11px}}
"""


def table(head, rows):
    cells = "".join(f"<th>{escape(str(h))}</th>" for h in head)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in r)
                   + "</tr>" for r in rows)
    return (f'<div class="wide"><table><thead><tr>{cells}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>")


def planet_table(chart):
    rows = [("Lagna", chart["lagna"], 1, "")]
    rows += [(n, p, p["house"], ", ".join(p["status"]))
             for n, p in chart["planets"].items()]
    return table(["Graha", "Sign", "Degree", "House", "Nakshatra", "Pada",
                  "Nakshatra lord", "Navamsa", "Status"],
                 [(n, p["sign"], dms(p["degree"]), h, p["nakshatra"],
                   p["pada"], p["nakshatra_lord"], p["navamsa"], s)
                  for n, p, h, s in rows])


def navamsa(chart):
    """The D9 chart in the shape to_svg expects."""
    first = SIGNS.index(chart["lagna"]["navamsa"])
    return {"lagna": {"sign": SIGNS[first]},
            "planets": {n: {"house": (SIGNS.index(p["navamsa"]) - first)
                            % 12 + 1}
                        for n, p in chart["planets"].items()}}


def figure(title, chart):
    return (f"<figure><figcaption>{escape(title)}</figcaption>"
            f"{to_svg(chart)}</figure>")


def dasha_table(moon_lon, birth, since, until, levels):
    names = ["Mahadasha", "Antardasha", "Pratyantar", "Sookshma",
             "Prana"][:levels]
    clock = "%d %b %Y %H:%M" if levels > 3 else "%d %b %Y"
    return table(names + ["Start", "End"],
                 [(*lords, a.strftime(clock), b.strftime(clock))
                  for lords, a, b in
                  dasha_rows(moon_lon, birth, since, until, levels)])


def build(name, birth, utc_offset, natal, returns, since, until, levels=5,
          moon_lon=None):
    """moon_lon overrides the calculated Moon for the dasha dates."""
    moon = natal["planets"]["Moon"]
    if moon_lon is None:
        moon_lon = moon["longitude"]
    out = ['<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
           '<meta name="viewport" content="width=device-width">'
           f"<title>{escape(name)}</title><style>{STYLE}</style></head><body>"
           f"<h1>{escape(name)}</h1><p>Born {birth:%d %b %Y, %H:%M} local "
           f"time. Rashi: {moon['sign']}. Lagna: {natal['lagna']['sign']}. "
           f"Lahiri ayanamsa {dms(natal['ayanamsa'])}.</p>",
           '<div class="charts">', figure("Birth chart (D1)", natal),
           figure("Navamsa (D9)", navamsa(natal)), "</div>",
           planet_table(natal)]
    for r in returns:
        local = r["moment_utc"] + timedelta(hours=utc_offset)
        out += [f"<h2>Solar return from {local:%d %b %Y}</h2>"
                f"<p>Exact at {local:%d %b %Y, %H:%M} (birthplace time). "
                f"Muntha in {r['muntha']}.</p>", '<div class="charts">']
        out += [figure(place, c) for place, c in r["charts"].items()]
        out.append("</div>")
        for place, c in r["charts"].items():
            out.append(f"<h3>{escape(place)}: Muntha in house "
                       f"{c['muntha_house']}</h3>")
            if c["warning"]:
                out.append(f'<p class="warn">{escape(c["warning"])}</p>')
            out.append(planet_table(c))
        out += ["<h3>Mudda dasha</h3>",
                table(["Lord", "Start", "End"],
                      [(m["lord"],
                        f"{m['start'] + timedelta(hours=utc_offset):%d %b %Y}",
                        f"{m['end'] + timedelta(hours=utc_offset):%d %b %Y}")
                       for m in r["mudda"]])]
    out.append(f"<h2>Vimshottari dasha, {since:%d %b %Y} to {until:%d %b %Y}"
               "</h2><p>Times are birthplace time. Check them against your "
               "astrologer's software before relying on the short periods."
               "</p>")
    if levels > 3:
        out += ["<h3>Pratyantars at a glance</h3>",
                dasha_table(moon_lon, birth, since, until, 3),
                f"<h3>All {levels} levels</h3>"]
    out.append(dasha_table(moon_lon, birth, since, until, levels))
    return "\n".join(out + ["</body></html>", ""])
