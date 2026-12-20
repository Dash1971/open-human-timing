"""Render the four sections from the released measurements."""

import csv
import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ROOT = Path(__file__).parent
URL = (
    "https://github.com/Dash1971/open-human-timing/blob/codex/clock-ceiling-experiment"
)


def rows(file):
    with (ROOT / "tempo" / (file + ".csv")).open() as f:
        return [r for r in csv.DictReader(f) if r.get("model", "v3") == "v3"]


def label(k):
    if "+" not in k:
        return "All positions" if k == "all" else k.title()
    base, inc = k.split("+")
    return f"{int(base) // 60}+{inc}"


def rounded(x, places=2):
    return Decimal(str(x)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def curve(tc, points):
    series = [[float(r[k + "_p50"]) for r in points] for k in ("human", "model")]
    step = next(
        x
        for x in (0.25, 0.5, 1, 2, 3, 4, 5, 6, 8, 10, 15, 20, 30, 60)
        if max(map(max, series)) <= x * 3
    )

    def x(i):
        return 53 + i * 58

    def y(v):
        return 204 - 174 * v / (step * 3)

    desc = " ".join(
        f"Moves {r['first']}–{r['last']}, human {rounded(h)}, Tempo {rounded(m)} seconds."
        for r, h, m in zip(points, *series)
    )
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 610 260" role="img" aria-label="Median move times in {label(tc)}. {desc}" font-size="18" font-family="Arial,sans-serif" fill="#c5d9df">'
    ]
    for i in range(4):
        yy = y(i * step)
        svg.append(
            f'<path d="M53 {yy}H575" stroke="#476474"/><text x="43" text-anchor="end" y="{yy + 6}">{i * step:g}s</text>'
        )
    for i in (0, 1, 3, 5, 7, 9):
        svg.append(
            f'<text text-anchor="middle" x="{x(i)}" y="232">{points[i]["last"]}</text>'
        )
    svg.append('<text text-anchor="middle" x="314" y="254">Move number</text>')
    for values, color, dash in zip(series, ("#f7c184", "#69decb"), ("none", "9 6")):
        path = " ".join(f"{x(i)},{y(v):.1f}" for i, v in enumerate(values))
        svg.append(
            f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="4" stroke-linejoin="round" stroke-dasharray="{dash}"/>'
        )
        for i, v in enumerate(values):
            svg.append(
                f'<circle cx="{x(i)}" cy="{y(v):.1f}" r="4.5" fill="{color}" stroke="#17394b"><title>{points[i]["first"]}–{points[i]["last"]} · {rounded(v)} s</title></circle>'
            )
    return "".join(svg) + "</svg>"


def bar(name, v, limit, cls=""):
    return f'<div class="bar {cls}"><span>{name}</span><i style="width:{100 * v / limit:.2f}%"></i><b>{v:.2f} s</b></div>'


def results(r):
    parts = [
        f'<p class="detail">{int(r["positions"]):,} positions from {r["games"]} games</p>'
    ]
    names = {
        "human": "Lichess players",
        "tempo": "Tempo v1",
        "ponder": "Maia Ponder",
        "mute": "Mute Chess<small> · random</small>",
        "mobile": "Mobile Maia<small> · random</small>",
    }
    for field, title in [
        ("", "Mean seconds per move"),
        ("_crps", "Forecast error · lower is better"),
    ]:
        parts.append(f'<div class="plot"><h3>{title}</h3>')
        values = {k: float(r[k + field]) for k in names if k + field in r}
        for k, v in values.items():
            cls = {"human": "ref", "tempo": "ours", "ponder": ""}.get(k, "previous")
            parts.append(bar(names[k], v, max(values.values()), cls))
        parts.append("</div>")
    return "".join(parts)


def render():
    timeline = rows("timeline")
    tc = list(dict.fromkeys(r["control"] for r in timeline))
    pace = {key: curve(key, [r for r in timeline if r["control"] == key]) for key in tc}
    groups = {r["control"]: results(r) for r in rows("comparison")}
    assert len(pace) == 11 and set(pace) <= set(groups)

    def options(items, selected):
        return "".join(
            f'<option value="{k}"{" selected" if k == selected else ""}>{label(k)}</option>'
            for k in items
        )

    flags = []
    for r in rows("validation/scores"):
        if r["pool"] != "Bullet":
            continue
        a, b = float(r["human"]), float(r["simulated"])
        flags.append(
            f'<div class="dotrow"><strong>{label(r["control"])}</strong><div class="rail"><i style="left:{b / 0.6 * 100:.2f}%;width:{(a - b) / 0.6 * 100:.2f}%"></i></div><b>{rounded(a * 100, 1)}%</b><b>{rounded(b * 100, 1)}%</b></div>'
        )
    choices = "".join(
        bar(r["choice"], float(r["human_mean"]), 4)
        for r in rows("difficulty")
        if r["control"] == "60+1"
    )
    html = (ROOT / "tempo.inc").read_text()
    for key, value in {
        "CLOCKS": options(pace, "60+1"),
        "GROUPS": options(groups, "all"),
        "CURVE": pace["60+1"],
        "RESULTS": groups["all"],
        "CHOICES": choices,
        "FLAGS": "".join(flags),
        "URL": URL,
        "VIEWS": json.dumps({"pace": pace, "sample": groups}, ensure_ascii=False),
    }.items():
        html = html.replace("@@" + key + "@@", value)
    assert "@@" not in html
    (ROOT / "tempo.html").write_text(html)


if __name__ == "__main__":
    render()
