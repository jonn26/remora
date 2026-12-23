# Running the Remora notebook

## Local review

Open `review/index.html` after a build. The local refresh job checks the notebook sources and the sibling lab archive every five minutes while the user service manager is running. It rebuilds only when the source snapshot or draft queue changes. Refresh an open browser tab after a change.

The [user timer](tools/remora-review.timer) and [service template](tools/remora-review.service.in) are optional for other installations. Run `bash tools/install-timer.sh` once on a trusted Linux checkout to install them. The service runs this checkout's Python as your user, with network sockets restricted to the local Unix family. Disable the timer before moving the checkout or switching to untrusted branches. Check or pause the timer with these commands.

```sh
systemctl --user list-timers remora-review.timer
systemctl --user disable --now remora-review.timer
```

Use `systemctl --user enable --now remora-review.timer` to resume. To remove the installation after disabling, remove only the two remora-review unit files from your user systemd directory and run `systemctl --user daemon-reload`. A manual rebuild is always available with `python3 -B tools/remora.py review`.

## What a bench run produces

Use a labrun slug such as `remora-link-baseline`. The importer recognises the Remora prefix followed by a separator, matching both the folder and the run's own metadata. It reads only the finished run summary. A completed, refused, failed or aborted run with an end time gets a stable ID. A completed session simply means the run ended. It makes no judgment about the hypothesis.

Use named numeric metrics such as `f0_Hz`, `loaded_Q`, `S11_dB`, `height_mm`, `cap_V` and `bias_V`. The full field and unit list is in [labnotes.py](tools/labnotes.py). Initial imports keep the last recognised values, the date, local end time, outcome and a change flag. They omit host details, original titles, notes, photos, events, manifests, copied code and credentials. Full sweep data and photographs stay in the original archive pending a deliberate selection.

* `.private/queue/` holds first-import snapshots. Review the corresponding experiment page, CSV and home-page draft banner locally.
* `.private/daily/` holds daily digests. `.private/weekly/` holds weekly journal outlines. These update with the entries for each date. Keep edited prose outside the generated folders.
* The review never commits, pushes, deploys, runs the experiment scripts or controls the bench. All local output stays outside Git. A synced workspace may still replicate ignored files to your own synced devices.

## Optional automatic publication

A separate [publisher](tools/publish.py) checks the local archive every five minutes while the user service manager runs. It reads finished Remora summaries directly. The first snapshot of each run adds one JSON file in `bench/` on GitHub. The only fields are the end date, standard outcome and approved numeric readings with fixed labels and units. The filename uses the start date and a short digest of the run identifier. The public entry is labeled automatic and awaiting review. A bad reading or a failed session can appear publicly before anyone reviews it.

The publisher does not copy the private queue, clock times, change flags, prose, configuration, paths or attachments. It uses a separate bare Git repository, fetches main and appends only new entry files. It never stages local changes or force-pushes. If a push fails, the next cycle retries from the latest main. Local state records delivered IDs so a removed entry stays removed. Pull from main before preparing later edits to a published session.

For the maintainer of this repository only, [the installer](tools/install-publisher.sh) expects a dedicated write-enabled repository deploy key at `~/.config/remora-publisher/key` and verified GitHub host keys in the same directory's `known_hosts`. Keep the private key outside the checkout, with permissions 0600. The key can write to this repository, so the file restrictions depend on the publisher code. Run `bash tools/install-publisher.sh /path/to/lab_runs` once after reviewing the code. It installs fixed copies under `~/.local/share/remora-publisher` and sets the first eligible run date to the installation date. Updates to the installed code require a separate review and replacement.

```sh
systemctl --user status remora-publish.timer
journalctl --user -u remora-publish.service -n 20
systemctl --user disable --now remora-publish.timer
systemctl --user stop remora-publish.service
```

Disabling this timer leaves local review running. To revoke access, remove the dedicated deploy key from the repository's settings. A pause delays publication. Eligible runs created during the pause are included after restart. Keep private work outside the Remora run namespace.

## Moving a result into the source tree

1. Select a draft or a published automatic entry by its ID. A reviewed record with the same ID supersedes the automatic one on the site. Inspect its numeric values, field names and outcome. Edit its title and summary in the private JSON if desired. Keep the ID and evidence fields intact.
2. Create `experiments/<ID>.qmd` with the question, fixture revision, calibration, method, evidence, uncertainty and limits. Include anomalies, unsuccessful trials and corrections. Keep any additional draft material under `.private/` until reviewed.
3. Run `python3 -B tools/remora.py promote --id <ID>`. This creates the reviewed JSON beside the report and rebuilds locally. It refuses to overwrite a reviewed record. The new record belongs to the public source set once promoted. Review the diff before committing.
4. For an article, put Markdown in `website/journal/<slug>.qmd` and add its title, date, summary, slug and approved image to [records.json](website/records.json). Design notes live under notes. The same file holds the short project status. Edit the [roadmap](website/roadmap.qmd) when the next scientific decision changes.

The site derives its notebook, article listings, homepage excerpts, search index and RSS from the same dated entries. Add new simulation records with an ID, JSON metadata, a report, a matching CSV, explicit plotting and table logic in [plots.py](tools/plots.py) and a replay check. Add reviewed supporting files to the [download list](tools/downloads.txt). Each plot uses the units and subset appropriate to that study.

## Publication boundary

Only `python3 -B tools/remora.py public --base-url https://jonn26.github.io/remora/` builds the separate public output. This is a local dry run. The public command never reads the lab archive or private queue. It produces `public-site/` and performs no upload. Never serve the whole workspace or copy the private review into a public branch.

The [Pages workflow](.github/workflows/pages.yml) is gated by a repository variable named `REMORA_PUBLISH`. For this project it is enabled. A main-branch push or manual dispatch deploys the public build. Review every tracked change before pushing. Making a GitHub repository public exposes tracked content even when Pages is disabled.

See [GitHub's Pages workflow documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) and the [Quarto publishing guide](https://quarto.org/docs/publishing/github-pages.html).
