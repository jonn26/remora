"""Read finished Remora sessions into a private review queue. No instrument imports."""

import hashlib
import json
import math
import re
from datetime import date, datetime

# Input names and units are explicit. Do not forward titles, event text, paths,
# manifest data, arbitrary units, photographs or other experiment configuration.
METRICS = {
    "f0_Hz": ("Resonance", "Hz"),
    "f0": ("Resonance", "Hz"),
    "f_res_Hz": ("Resonance", "Hz"),
    "peak_Hz": ("Resonance", "Hz"),
    "Q": ("Loaded Q", ""),
    "loaded_Q": ("Loaded Q", ""),
    "Q_loaded": ("Loaded Q", ""),
    "S11_dB": ("Reflection", "dB"),
    "cap_V": ("Storage voltage", "V"),
    "bias_V": ("Bias", "V"),
    "hold_V": ("HOLD", "V"),
    "power_mW": ("Load power", "mW"),
    "net_storage_uW": ("Net storage", "µW"),
    "frequency_Hz": ("Frequency", "Hz"),
    "bandwidth_Hz": ("Bandwidth", "Hz"),
    "height_mm": ("Link height", "mm"),
}
RUN = re.compile(
    r"\d{4}-\d{2}-\d{2}_\d{4,6}_remora(?:[-._][a-z0-9_.-]+)?$", re.IGNORECASE
)
OUTCOMES = {
    "done": "Completed",
    "aborted": "Aborted",
    "refused": "Preflight refused",
    "failed": "Failed",
}


def extract(folder):
    source = folder / "run.json"
    if (
        not RUN.fullmatch(folder.name)
        or folder.is_symlink()
        or source.is_symlink()
        or not source.is_file()
    ):
        return None
    if source.stat().st_size > 4_000_000:
        raise ValueError("Unexpected run metadata size")
    obj = json.loads(source.read_text())
    if obj.get("id") != folder.name or not re.fullmatch(
        "remora(?:[._-][a-z0-9._-]+)?", obj.get("slug", ""), re.IGNORECASE
    ):
        return None
    if obj["slug"].lower() != folder.name.split("_", 2)[2].lower():
        return None
    status = obj.get("status")
    if status not in OUTCOMES or not obj.get("ended"):
        return None
    end = datetime.fromisoformat(obj["ended"])
    date.fromisoformat(folder.name[:10])
    key = hashlib.sha256(folder.name.encode()).hexdigest()[:10].upper()
    rid = "REM-LAB-" + folder.name[:10].replace("-", "") + "-" + key
    metrics = []
    for name, (label, unit) in METRICS.items():
        item = obj.get("metrics", {}).get(name, {})
        value = item.get("value")
        if type(value) not in (int, float) or not math.isfinite(value):
            continue
        given = item.get("unit") or ""
        if given not in ("", unit, unit.replace("µ", "u")) or (
            not given and unit and "_" not in name
        ):
            continue
        metrics.append([label, value, unit])
    summary = f"{OUTCOMES[status]} at {end:%H:%M} local time. "
    if metrics:
        summary += (
            "Last recorded values include "
            + ", ".join(f"{n.lower()} {v:g} {u}".rstrip() for n, v, u in metrics[:3])
            + "."
        )
    else:
        summary += "No recognised numeric readings were exported."
    if obj.get("changed_during_run"):
        summary += " The setup changed during the run."
    return {
        "id": rid,
        "date": end.date().isoformat(),
        "kind": "Bench log",
        "title": f"Bench session · {key[:6]}",
        "summary": summary,
        "outcome": OUTCOMES[status],
        "metrics": metrics,
        "draft": True,
    }


def scan(runs, queue, approved):
    queue.mkdir(exist_ok=True, parents=True)
    errors = 0
    if runs.is_dir():
        for folder in sorted(runs.iterdir()):
            try:
                entry = extract(folder)
            except (OSError, ValueError, TypeError, AttributeError, OverflowError):
                errors += 1
                continue
            if not entry or entry["id"] in approved:
                continue
            target = queue / (entry["id"] + ".json")
            if not target.exists():
                # An accepted snapshot stays fixed even if a run on disk changes later.
                tmp = target.with_suffix(".tmp")
                tmp.write_text(
                    json.dumps(entry, ensure_ascii=False, indent=2, allow_nan=False)
                    + "\n"
                )
                tmp.replace(target)
    if errors:
        print(
            f"{errors} unreadable Remora record(s) skipped. Check the local run archive."
        )
    return [
        json.loads(f.read_text())
        for f in sorted(queue.glob("REM-LAB-*.json"))
        if f.stem not in approved
    ]


def digests(folder, items):
    """Generate dated summaries and an editorial starting point, preserving manual notes."""
    days, weeks = {}, {}
    for r in sorted(items, key=lambda r: r["date"]):
        day = r["date"]
        week = date.fromisoformat(day).strftime("%G-W%V")
        days.setdefault(day, []).append(r)
        weeks.setdefault(week, []).append(r)
    for group, periods in [("daily", days), ("weekly", weeks)]:
        dest = folder / group
        dest.mkdir(exist_ok=True, parents=True)
        for period, rows in periods.items():
            title = "Research digest" if group == "daily" else "Journal outline"
            lines = [
                f"# {title} · {period}",
                "",
                "Private working draft. Generated from the notebook.",
                "",
            ]
            for r in rows:
                lines += [
                    f"## {r['title']}",
                    "",
                    f"{r['date']} · {r['kind']} · {r.get('id', r.get('target', ''))}",
                    "",
                    r["summary"],
                    "",
                ]
            if group == "weekly":
                lines += [
                    "## Before publication",
                    "",
                    "Which assumption changed? What could explain the result instead? Which measurement would distinguish the two?",
                    "",
                ]
            path = dest / (period + ".md")
            content = "\n".join(lines)
            if not path.exists() or path.read_text() != content:
                path.write_text(content)


def public_record(sid, data):
    """Rebuild display text from the three allowed fields in a routine entry."""
    if (
        not re.fullmatch(r"REM-LAB-[0-9]{8}-[0-9A-F]{10}", sid)
        or set(data) != {"date", "outcome", "metrics"}
        or date.fromisoformat(data["date"]).isoformat() != data["date"]
        or data["outcome"] not in OUTCOMES.values()
        or not isinstance(data["metrics"], list)
    ):
        raise ValueError("Invalid automatic entry")
    for label, value, unit in data["metrics"]:
        if (
            (label, unit) not in METRICS.values()
            or type(value) not in (int, float)
            or not math.isfinite(value)
        ):
            raise ValueError("Invalid automatic reading")
    count = len(data["metrics"])
    readings = "one numeric reading" if count == 1 else f"{count} numeric readings"
    return dict(
        data,
        id=sid,
        kind="Bench log",
        automatic=True,
        title=f"Bench session · {sid[-10:-4]}",
        summary=f"{data['outcome']}. Automatic log with {readings}. Awaiting review.",
    )
