"""Offline, keyboard-toggleable SVG plots from the same CSVs offered for download."""

import csv
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COLORS = ["#00756b", "#ab4c10", "#6054a0"]


def data(study):
    with (ROOT / "datasets" / f"{study}.csv").open() as f:
        return list(csv.DictReader(f))


def plot(study, mini=False):
    rows = data(study)
    if study == "REM-SIM-001":
        xs = list(range(12, 63, 10))
        groups = [
            r for r in rows if r["bias_V"] == "20.5" and r["pump_path"] == "ideal"
        ]
        labels = {"removed": "No loop", "open": "Open P1", "50ohm": "50 Ω"}
        traces = [
            (labels[r["port"]], [float(r[f"amp_{x}_mV"]) for x in xs]) for r in groups
        ]
        title = "Tank amplitude · mV"
        xname, top, caption = (
            "Window start · µs",
            14,
            "20.5 V model point, ideal pump. Each sample spans 3 µs.",
        )
    else:
        xs = [10, 30, 60, 120]
        traces = [
            (r["Assumed rectified mA"] + " mA", [float(r[f"{x} min V"]) for x in xs])
            for r in rows
            if r["Case"] in ("weak", "mid", "strong")
        ]
        title = "Storage voltage · V"
        xname, top, caption = (
            "Time · min",
            4,
            "0.47 F, initially discharged. Labels give assumed available rectifier current.",
        )
    height = 182 if mini else 238

    def xx(x):
        return round(54 + 530 * (x - xs[0]) / (xs[-1] - xs[0]), 2)

    def yy(y):
        return round(45 + height * (1 - y / top), 2)

    chart = [
        f'<figure class="plot"><svg viewBox="0 0 634 {height + 116}" role="img" aria-label="{title}. {caption}">',
        f'<text x="0" y="21">{title}</text>',
    ]
    for y in range(0, 15, 7 if mini else 2) if top == 14 else range(5):
        chart.append(
            f'<line x1="54" x2="586" y1="{yy(y)}" y2="{yy(y)}"/><text x="40" y="{yy(y) + 6}" text-anchor="end">{y}</text>'
        )
    for x in xs:
        chart.append(
            f'<text x="{xx(x)}" y="{height + 72}" text-anchor="middle">{x}</text>'
        )
    chart.append(
        f'<text x="320" y="{height + 108}" text-anchor="middle">{xname}</text>'
    )
    legend = []
    for i, (label, ys) in enumerate(traces):
        color = COLORS[i]
        points = " ".join(f"{xx(x)},{yy(y)}" for x, y in zip(xs, ys))
        chart.append(
            f'<g id="t{i}"><polyline fill="none" stroke="{color}" stroke-width="3" points="{points}"/>'
        )
        for x, y in zip(xs, ys):
            chart.append(
                f'<circle cx="{xx(x)}" cy="{yy(y)}" r="5" fill="{color}"><title>{label} · {x} → {y:g}</title></circle>'
            )
        chart.append("</g>")
        legend.append(
            f'<button type="button" data-trace="t{i}" style="--trace:{color}" aria-pressed="true">{label}</button>'
        )
    return (
        "".join(chart)
        + '</svg><div class="legend">'
        + "".join(legend)
        + "</div><figcaption>"
        + caption
        + "</figcaption></figure>"
    )


def table(headings, rows):
    head = "".join('<th scope="col">' + escape(t) + "</th>" for t in headings)
    body = "".join(
        "<tr>" + "".join("<td>" + escape(str(c)) + "</td>" for c in r) + "</tr>"
        for r in rows
    )
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def results(study):
    rows = data(study)
    if study == "REM-SIM-001":
        return table(
            ["Bias (V)", "Path", "Port", "MHz", "Q", "Final / initial"],
            [
                [
                    r["bias_V"],
                    r["pump_path"],
                    r["port"].replace("50ohm", "50 Ω"),
                    float(r["peak_Hz"]) / 1e6,
                    r["Q"],
                    format(float(r["amp_62_mV"]) / float(r["amp_12_mV"]), ".3g"),
                ]
                for r in rows
            ],
        )
    return table(
        ["Case", "mA", "10 min (V)", "30 min (V)", "60 min (V)", "120 min (V)"],
        [
            [
                r["Case"].replace("_", " "),
                r["Assumed rectified mA"],
                *[r[f"{x} min V"] for x in (10, 30, 60, 120)],
            ]
            for r in rows
        ],
    )
