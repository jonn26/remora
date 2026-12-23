"""Render public records or a private review in a clean, disposable Quarto project."""

import csv
import datetime as dt
import hashlib
import itertools
import json
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from email.utils import format_datetime
from html import escape as e
from pathlib import Path
from xml.etree import ElementTree as ET

from labnotes import public_record
from plots import plot, results, table
from revision import allowed

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "website"
BOARDS = [
    (
        "receiver",
        "N1-B",
        "Receiver",
        "The tank, detector and seven latching relays share one board. The reference, passive, assisted, frozen and direct settings all use the same helix.",
    ),
    (
        "controller",
        "N2 · RU1",
        "Controller",
        "The revised supervisor footprint has 1.00 mm plated holes. The logger and relay supply occupy separate domains. The radio firmware is still pending.",
    ),
    (
        "link",
        "P1",
        "Printed link",
        "Two broad turns on an 86 mm disk couple the coil to an external port. Probe and Match share copper and use different capacitors.",
    ),
    (
        "pickup",
        "A5",
        "Upper pickup",
        "This tilting disk can assist the receiver, drive a known load or charge the storage capacitor. Each role uses its own component population.",
    ),
    (
        "wire",
        "W1",
        "Wire reference",
        "A separate wire loop on its own carriage provides a comparison for the printed Link. Remove both for the unloaded baseline.",
    ),
    (
        "pump",
        "I1 · separate study",
        "Pump adapter",
        "A separate attenuating transformer adapter samples an RF input for the Direct path. Its model is included for comparison. Amplified operation remains unqualified.",
    ),
]


TWIN = [
    ("rb01", "RB01", "Passive carrier"),
    ("rb02", "RB02", "Vector feedback"),
    ("rb03", "RB03", "Trip and inhibit"),
]


def twin_page():
    body = (WEB / "twin.qmd").read_text()
    for folder, code, label in TWIN:
        links = (
            f'<div class="twin-files"><a class="enlarge" href="files/{folder}.png" aria-label="Enlarge {code}">'
            f'<img loading="lazy" src="files/{folder}.png" alt="{code} {label}, top view"><span>Enlarge ↗</span></a>'
            f'<a href="files/{folder}.zip">KiCad ↓</a><a href="files/{code}.step">STEP</a>'
            f'<a href="files/{folder}.pdf">Schematic</a><a href="files/{folder}-fit.pdf">1:1 fit</a>'
            f'<a href="files/{folder}-bom.csv">BOM</a></div>'
        )
        body = body.replace(f"@@{folder}@@", raw(links))

    def rows(name):
        with (ROOT / "simulations/twin" / (name + ".csv")).open() as src:
            return list(csv.DictReader(src))

    sweep = [[int(r["centres_mm"]), float(r["abs_k"])] for r in rows("spacing")]
    options = "".join(
        f'<option value="{float(r["Q"])}"{" selected" if r["P1_ohm"] == "330" else ""}>'
        f"{int(r['P1_ohm'])} Ω</option>"
        for r in rows("loads")
    )
    runs = [
        [
            f"{float(r['seed_Hz']) / 1e6:.3f} MHz",
            f"{float(r['source_Hz']) / 1e6:.3f} MHz",
            f"{float(r['peak_B_V']) * 1000:.0f} mV",
        ]
        for r in rows("seed")
        if r["gain"] == "2.65" and r["step_ns"] == "0.35"
    ]
    results = table(["Starting tone", "Later frequency", "Receiver peak"], runs)
    return (
        body.replace("@@sweep@@", json.dumps(sweep, allow_nan=False))
        .replace("@@loads@@", options)
        .replace("@@seed@@", raw(results))
    )


def read(path):
    return json.loads(path.read_text())


def records():
    meta = read(WEB / "records.json")
    studies = []
    for f in sorted((ROOT / "experiments").glob("REM-*.json")):
        r = read(f)
        studies.append(r)
        if not re.fullmatch(r"REM-(SIM|LAB)-[A-Z0-9-]+", r["id"]):
            raise ValueError("Invalid study ID")
        if r["id"].startswith("REM-SIM-") != (r["kind"] == "Simulation"):
            raise ValueError("Evidence category mismatch")
        if r.get("draft") or r["id"] != f.stem:
            raise ValueError("Private or mismatched study in reviewed records")
    reviewed = {r["id"] for r in studies}
    for f in sorted((ROOT / "bench").glob("REM-LAB-*.json")):
        if f.is_symlink():
            raise ValueError("Unexpected bench symlink")
        if f.stem not in reviewed:
            studies.append(public_record(f.stem, read(f)))
    return meta, studies


def pretty(day):
    return dt.date.fromisoformat(day).strftime("%d %b %Y").lstrip("0")


def raw(html):
    return "\n\n```{=html}\n" + html + "\n```\n\n"


def stamp(row):
    kind = e(row["kind"])
    return f'<time datetime="{row["date"]}">{pretty(row["date"])}</time><span class="tag" data-kind="{kind}">{kind}</span>'


def post(r):
    return f'<a class="record" href="{r["target"]}.html">{stamp(r)}<h3>{e(r["title"])} ↗</h3><p>{e(r["summary"])}</p></a>'


def tile(r, slug, category):
    return (
        f'<a class="tile" href="{slug}.html"><img src="assets/{r.get("image", "Detail.png")}" alt="">'
        f"{stamp(dict(r, kind=category))}<h2>{e(r['title'])} ↗</h2><p>{e(r['summary'])}</p></a>"
    )


def notebook(rows):
    kinds = ["All", *sorted({r["kind"] for r in rows})]
    s = (
        '<div class="filters" aria-label="Filter by entry type">'
        + "".join(
            f'<button data-kind="{e(k)}" aria-pressed="{str(k == "All").lower()}">{e(k)}</button>'
            for k in kinds
        )
        + "</div>"
    )
    for day, group in itertools.groupby(rows, key=lambda x: x["date"]):
        s += f'<section class="day"><h2>{pretty(day)}</h2><div>'
        for r in group:
            s += (
                f'<div class="entry" data-kind="{e(r["kind"])}"><span class="tag" data-kind="{e(r["kind"])}">{e(r["kind"])}</span>'
                f'<h3><a href="{r["target"]}.html">{e(r["title"])} ↗</a></h3><p>{e(r["summary"])}</p></div>'
            )
        s += "</div></section>"
    return s


def viewer_size():
    return f"{(ROOT / 'mechanical/Explore.html').stat().st_size / 1e6:.1f} MB"


def hardware():
    s = '<div class="download"><a href="files/Explore.html">3D model · @@size@@ ↗</a><a href="files/hardware.zip">All KiCad projects ↓</a><a href="https://github.com/jonn26/remora/releases/tag/v0.1">Gerbers &amp; drills · v0.1 ↗</a><a href="files/Assembly.csv">Station BOM ↓</a><a href="files/mechanical.zip">Print files ↓</a><a href="files/control.zip">Controller tests ↓</a></div><div class="boardgrid">'.replace(
        "@@size@@", viewer_size()
    )
    for folder, code, name, body in BOARDS:
        s += (
            f'<section class="board"><a class="enlarge" href="files/{folder}.png" aria-label="Enlarge {e(code)} board"><img src="files/{folder}.png" alt="{e(code)} circuit board"><span>Enlarge ↗</span></a><div class="eyebrow">{e(code)}</div><h2>{name}</h2><p>{body}</p>'
            f'<a href="files/{folder}.pdf">Schematic</a><a href="files/{folder}-fit.pdf">1:1 fit</a><a href="files/{folder}.zip">KiCad source ↓</a></section>'
        )
    return (
        s
        + '</div><p>The assembly render illustrates geometry. Use the revised N2 layout and RU1 drawing for pad details. The separate I1 parts list is inside its source archive.</p><p><a href="build.html">Read the prototype fit guide →</a> &nbsp; <a href="files/SHA256SUMS">File checksums</a></p>'
    )


def rss(out, rows, url):
    root = ET.Element("rss", version="2.0")
    ch = ET.SubElement(root, "channel")
    ET.SubElement(ch, "title").text = "Remora · Research notebook and journal"
    ET.SubElement(ch, "link").text = url + "index.html"
    ET.SubElement(ch, "description").text = "Open hardware for resonance research"
    for r in sorted(rows, key=lambda r: r["date"], reverse=True):
        item = ET.SubElement(ch, "item")
        for key, val in [
            ("title", r["title"]),
            ("description", r["summary"]),
            ("link", url + r["target"] + ".html"),
        ]:
            ET.SubElement(item, key).text = val
        guid = (
            r.get("id") or hashlib.sha256((r["date"] + r["title"]).encode()).hexdigest()
        )
        ET.SubElement(item, "guid", isPermaLink="false").text = guid
        ET.SubElement(item, "pubDate").text = format_datetime(
            dt.datetime.fromisoformat(r["date"] + "T12:00:00+00:00"), usegmt=True
        )
    ET.ElementTree(root).write(out / "feed.xml", encoding="utf-8", xml_declaration=True)


def bundle(dest, items, approved):
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(approved):
            if any(
                name == item or name.startswith(item + "/")
                for item in [*items, "LICENSE.md", "LICENSES"]
            ):
                z.writestr(
                    zipfile.ZipInfo(name),
                    (ROOT / name).read_bytes(),
                    compress_type=zipfile.ZIP_DEFLATED,
                )


def exports(out, studies):
    approved = allowed() | {"LICENSE.md"}
    for r in studies:
        if r.get("automatic"):
            approved.add(f"bench/{r['id']}.json")
        elif not r.get("draft"):
            approved.update(
                f"experiments/{r['id']}.{suffix}" for suffix in ("json", "qmd")
            )
            if r["kind"] == "Simulation":
                approved.add(f"datasets/{r['id']}.csv")
    for name in approved:
        if (ROOT / name).resolve() != ROOT / name:
            raise ValueError("Unexpected symlink in export")
    d = out / "files"
    d.mkdir()
    for folder, *_ in BOARDS:
        board = ROOT / "hardware" / folder
        for name, end in [
            ("Board.png", ".png"),
            ("Fit_1to1.pdf", "-fit.pdf"),
            ("Schematic.pdf", ".pdf"),
        ]:
            shutil.copyfile(board / name, d / (folder + end))
        bundle(
            d / (folder + ".zip"),
            [
                "hardware/" + folder,
                "hardware/Assembly.csv",
                "hardware/Links.csv",
                "hardware/A5_Population.csv",
                "hardware/README.md",
            ],
            approved,
        )
    for folder, code, _ in TWIN:
        prefix = "hardware/" + folder
        bundle(d / (folder + ".zip"), [prefix, "hardware/Twin.md"], approved)
        for src, dest in [
            ("Board.png", folder + ".png"),
            ("Fit_1to1.pdf", folder + "-fit.pdf"),
            ("Schematic.pdf", folder + ".pdf"),
            ("Connections.csv", folder + "-bom.csv"),
            (code + ".step", code + ".step"),
        ]:
            relative = prefix + "/" + src
            if relative not in approved:
                raise ValueError("Unreviewed file " + relative)
            shutil.copyfile(ROOT / relative, d / dest)
    for file in ["Twin.html", "Twin.glb", "Stack.step", "Spacer_11p04.stl", "fit.txt"]:
        relative = "mechanical/twin/" + file
        if relative not in approved:
            raise ValueError("Unreviewed file " + relative)
        shutil.copyfile(
            ROOT / relative, d / ("twin-fit.txt" if file == "fit.txt" else file)
        )
    bundle(
        d / "twin.zip",
        ["hardware/" + folder for folder, *_ in TWIN]
        + ["hardware/Twin.md", "mechanical/twin"],
        approved,
    )
    for file in [
        "hardware/Assembly.csv",
        "hardware/A5_Population.csv",
        "hardware/Links.csv",
        "hardware/N2_assembly_map.pdf",
        "hardware/RU1_fit.pdf",
        "hardware/TP13_detail.svg",
        "firmware/control/States.csv",
        "mechanical/Hardware.csv",
        "mechanical/Tube_pattern.pdf",
        "mechanical/Explore.html",
        "LICENSE.md",
    ]:
        shutil.copyfile(ROOT / file, d / Path(file).name)
    (d / "LICENSE.md").rename(d / "LICENSE.txt")
    for name in approved:
        if name.startswith("LICENSES/"):
            shutil.copyfile(ROOT / name, d / Path(name).name)
    for r in studies:
        if r["kind"] == "Simulation":
            f = ROOT / "datasets" / (r["id"] + ".csv")
            shutil.copyfile(f, d / f.name)
        else:
            with (d / (r["id"] + ".csv")).open("w", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(["quantity", "last_value", "unit"])
                writer.writerows(r["metrics"])
    bundle(
        d / "research.zip",
        ["simulations", "datasets", "experiments", "bench"],
        approved,
    )
    bundle(d / "twin-model.zip", ["simulations/twin", "simulations/link"], approved)
    bundle(d / "warning.zip", ["simulations/warning"], approved)
    for name in ("forecasts.csv", "stations.csv"):
        shutil.copyfile(ROOT / "simulations/warning" / name, d / name)
    bundle(d / "control.zip", ["firmware"], approved)
    bundle(d / "hardware.zip", ["hardware"], approved)
    bundle(d / "mechanical.zip", ["mechanical"], approved)
    sums = "".join(
        hashlib.sha256(f.read_bytes()).hexdigest() + "  " + f.name + "\n"
        for f in sorted(d.iterdir())
    )
    (d / "SHA256SUMS").write_text(sums)


def generate(work, extra):
    meta, studies = records()
    studies += extra
    for r in extra:
        if not re.fullmatch(r"REM-LAB-[0-9]{8}-[0-9A-F]{10}", r["id"]) or not r.get(
            "draft"
        ):
            raise ValueError("Unexpected bench draft")
    articles = sorted(meta["articles"], key=lambda r: r["date"], reverse=True)
    studies.sort(key=lambda r: r["date"], reverse=True)
    rows = sorted(
        meta["notes"] + [dict(r, target=r["id"]) for r in studies],
        key=lambda r: r["date"],
        reverse=True,
    )
    search = []
    images = {
        r.get("id", r.get("slug")): r.get("image", "Detail.png")
        for r in studies + articles
    }
    images.update(
        hardware="Assembly.png",
        theory="Detail.png",
        build="P1_mount.png",
        twin="Twin_pair.png",
    )

    def page(slug, title, section, kicker, lead, body, wide=False):
        if not re.fullmatch("[a-zA-Z0-9-]+", slug) or (work / (slug + ".qmd")).exists():
            raise ValueError("Duplicate or invalid page " + slug)
        front = (
            "---\npagetitle: "
            + json.dumps(title, ensure_ascii=False)
            + "\nnavgroup: "
            + section
            + "\n---\n"
        )
        if slug != "index":
            css = "wrap page" if wide else "wrap page prose"
            body = (
                raw(
                    f'<article class="{css}"><div class="eyebrow">{e(kicker)}</div><h1>{e(title)}</h1><p class="lead">{e(lead)}</p>'
                )
                + body
                + raw("</article>")
            )
        (work / (slug + ".qmd")).write_text(front + body)
        text = re.sub(r"<[^>]*>", " ", body)
        search.append(
            {
                "title": title,
                "url": slug + ".html",
                "description": lead
                or "Explore an open 6.78 MHz receiver, download its circuit designs and follow the simulations and bench notebook.",
                "image": images.get(slug, "Charged_station.png"),
                "text": f"{title} {slug} {section} {text}".lower(),
            }
        )

    home = (WEB / "home.html").read_text()
    if extra:
        home = (
            '<div class="local">Local review · Includes private bench drafts</div>'
            + home
        )
    replacements = {
        "stage": e(meta["stage"]),
        "size": viewer_size(),
        "status": e(meta["status"]),
        "latest": "".join(map(post, rows[:3])),
        "mini": plot("REM-SIM-003", True),
        "article": articles[0]["slug"],
        "heading": e(articles[0]["title"]),
        "teaser": e(articles[0]["summary"]),
    }
    for k, v in replacements.items():
        home = home.replace("@@" + k + "@@", v)
    page("index", "Adaptive resonance research", "index", "", "", raw(home))
    page(
        "hardware",
        "Inside the receiver",
        "hardware",
        "Design files · KiCad 9",
        "Five station boards and a separate pump adapter. Every layout is a prototype. Physical fit, operating limits and RF performance still need measurement.",
        raw(
            '<p class="notice"><a href="twin.html">What can two helices do together? →</a> '
            "Meet the three A0 boards and try changing the coil spacing and receiver load in the model.</p>"
            + hardware()
        ),
        True,
    )
    page(
        "twin",
        "A second helix for Remora",
        "hardware",
        "Twin station A0 · Design study · Unbuilt",
        "Can two coils find a better frequency on their own? Three new boards would let us test whether wireless power stays steady as the receiver moves.",
        twin_page(),
    )
    page(
        "notebook",
        "Lab notebook",
        "notebook",
        "Chronological record",
        "Dated decisions, simulations and test outcomes. Choose a category to follow one part of the investigation.",
        raw(notebook(rows)),
        True,
    )
    for name, title, heading, lead in [
        (
            "theory",
            "How Remora tunes",
            "Operating principle",
            "One coil lets us compare several ways to tune a receiver without changing its position.",
        ),
        (
            "build",
            "Prototype fit guide",
            "N1-B / N2 RU1 / P1",
            "A guide to the mechanical stack, component choices and unpowered checks.",
        ),
        (
            "licenses",
            "Licenses and credits",
            "Reuse",
            "The design is available for commercial and personal reuse under permissive terms.",
        ),
        (
            "roadmap",
            "Research roadmap",
            meta["stage"],
            meta["status"]
            + ". The first goal is to measure the receiver without letting the measurement dominate it.",
        ),
    ]:
        content = (WEB / (name + ".qmd")).read_text().replace("@@size@@", viewer_size())
        if name == "theory":
            content = content.replace("@@tuning@@", raw(plot("REM-SIM-003")))
        page(name, title, name, heading, lead, content)
    page(
        "journal",
        "Journal",
        "journal",
        "Longer reads",
        "The questions behind the designs and what changed our minds.",
        raw(
            '<div class="tiles">'
            + "".join(tile(r, r["slug"], "Journal") for r in articles)
            + "</div>"
        ),
        True,
    )
    for r in articles:
        body = (WEB / "journal" / (r["slug"] + ".qmd")).read_text()
        page(
            r["slug"],
            r["title"],
            "journal",
            "Journal   /   " + pretty(r["date"]),
            r["summary"],
            body + raw('<p><a href="journal.html">← All articles</a></p>'),
        )
    page(
        "experiments",
        "Experiments",
        "experiments",
        "Evidence archive",
        "Each record separates model predictions from physical observations. Download the data and check the calculations independently.",
        raw(
            '<div class="tiles">'
            + "".join(tile(r, r["id"], r["kind"]) for r in studies)
            + "</div>"
        ),
        True,
    )
    for r in studies:
        sid = r["id"]
        if r["kind"] == "Simulation":
            body = raw(plot(sid)) + (
                ROOT / "experiments" / (sid + ".qmd")
            ).read_text().replace("@@table@@", raw(results(sid)))
            body += raw(
                f'<div class="download"><a href="files/{sid}.csv">Data CSV ↓</a><a href="files/research.zip">Models and datasets ↓</a><a href="files/SHA256SUMS">Checksums</a></div>'
            )
        else:
            body = raw(
                "<h2>Run status</h2><p>"
                + e(r["outcome"])
                + "</p>"
                + table(["Quantity", "Last value", "Unit"], r["metrics"])
                + f'<p><a href="files/{sid}.csv">Download session summary ↓</a></p>'
            )
            if r.get("draft"):
                body += raw(
                    '<p class="notice">Private draft. Check calibration, context and uncertainty before promotion.</p>'
                )
            elif r.get("automatic"):
                body += raw(
                    '<p class="notice">Automatic snapshot of the last recorded values. Calibration, uncertainty and interpretation are pending review. An outcome describes the run, not the quality of its readings.</p>'
                )
            else:
                body += (ROOT / "experiments" / (sid + ".qmd")).read_text()
        page(
            sid,
            r["title"],
            "experiments",
            sid + "   /   " + r["kind"] + "   /   " + pretty(r["date"]),
            r["summary"],
            body,
        )
    return studies, rows + [dict(r, target=r["slug"]) for r in articles], search


def build(extra=None, public_url=None):
    quarto = (
        os.getenv("QUARTO")
        or shutil.which("quarto")
        or str(Path.home() / ".cache/remora-review/quarto/bin/quarto")
    )
    if public_url and (
        not re.fullmatch(r"https://[a-zA-Z0-9.-]+(/[a-zA-Z0-9_./-]*)?", public_url)
        or extra
    ):
        raise ValueError(
            "Public builds require an HTTPS base URL and no private drafts."
        )
    dest = ROOT / ("public-site" if public_url else "review")
    with tempfile.TemporaryDirectory(prefix=".review-", dir=ROOT) as temp:
        work = Path(temp)
        for f in ["_quarto.yml", "frame.html"]:
            shutil.copyfile(WEB / f, work / f)
        studies, feed, search = generate(work, extra or [])
        subprocess.run([quarto, "render"], cwd=work, check=True)
        out = work / "_site"
        (out / "search.json").unlink(missing_ok=True)
        base = (public_url or "https://jonn26.github.io/remora/").rstrip("/") + "/"
        for entry in search:
            f = out / entry["url"]
            html = f.read_text()
            if not html.lower().startswith("<!doctype"):
                html = "<!doctype html>\n" + html
            description, image = (
                e(entry.pop("description")),
                e(base + "assets/" + entry.pop("image")),
            )
            url = base + ("" if entry["url"] == "index.html" else entry["url"])
            tags = [
                f'<meta name="description" content="{description}">',
                f'<meta property="og:title" content="{e(entry["title"])} · Remora">',
                f'<meta property="og:description" content="{description}">',
                f'<meta property="og:image" content="{image}">',
                f'<meta property="og:url" content="{url}">',
                '<meta property="og:site_name" content="Remora">',
                '<meta property="og:type" content="website">',
                '<meta name="twitter:card" content="summary_large_image">',
                f'<meta name="twitter:image" content="{image}">',
            ]
            f.write_text(html.replace("</head>", "\n".join(tags) + "\n</head>", 1))
        (out / "assets").mkdir(exist_ok=True)
        for src in sorted(allowed()):
            if src.startswith("website/assets/"):
                shutil.copyfile(ROOT / src, out / "assets" / Path(src).name)
        (out / "assets/search-data.js").write_text(
            "window.remoraPages = " + json.dumps(search) + ";\n"
        )
        exports(out, studies)
        rss(
            out,
            feed,
            public_url.rstrip("/") + "/" if public_url else dest.as_uri() + "/",
        )
        from verify import validate

        validate(out, local=not public_url)
        if dest.exists():
            dest.rename(work / "previous")
        try:
            out.rename(dest)
        except OSError:
            if (work / "previous").exists():
                (work / "previous").rename(dest)
            raise
    print(f"{len(search)} pages built in {dest.name}/")
