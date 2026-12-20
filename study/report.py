"""Build the self-contained reports from checked-in summaries."""

import csv
import json
from pathlib import Path

HERE = Path(__file__).parent


def build(name, files):
    data = {}
    folder = name if name in ("bullet", "reserve") else "results"
    for key in files.split():
        with (HERE / folder / f"{key}.csv").open() as f:
            rows = list(csv.DictReader(f))
            if key.startswith("test-") and key != "test-summary":
                rows = [r for r in rows if r["mode"] in ("model", "reserve", "earlier")]
            if name == "bullet":
                rows = [r for r in rows if r.get("split", "fresh") == "fresh"]
            data[key] = rows
    html = (HERE / "template.html").read_text()
    if name == "bullet":
        html = html.replace("January–June 2026", "2025 validation sample").replace(
            "@@TITLE@@", "Bullet under pressure"
        )
    if name == "reserve":
        html = (
            html.replace("January–June 2026", "2025 sample")
            .replace("@@TITLE@@", "When the clock runs out")
            .replace("experiment/study", "experiment/study/reserve")
        )
    html = html.replace(
        "@@TITLE@@",
        "How chess players spend time"
        if name == "human"
        else "A clock for human-like chess",
    )
    html = html.replace("@@CONTENT@@", (HERE / f"{name}.inc").read_text())
    (HERE / f"{name}.html").write_text(
        html.replace("@@DATA@@", json.dumps(data, separators=(",", ":")))
    )


if __name__ == "__main__":
    build(
        "human", "counts human-games human-clocks human-turns human-matched human-speed"
    )
    build(
        "model",
        "test-summary test-controls test-turns test-clocks speed-check flag-check",
    )
    build("bullet", "summary pressure paired styles phases continuation")
    build(
        "reserve",
        "overview metrics phases personalities pace one-side horizons latency expiry",
    )
