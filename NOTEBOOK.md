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

## Moving a result into the source tree

1. Select a draft by its ID. Inspect its numeric values, field names and outcome. Edit its title and summary in the private JSON if desired. Keep the ID and evidence fields intact.
2. Create `experiments/<ID>.qmd` with the question, fixture revision, calibration, method, evidence, uncertainty and limits. Include anomalies, unsuccessful trials and corrections. Keep any additional draft material under `.private/` until reviewed.
3. Run `python3 -B tools/remora.py promote --id <ID>`. This creates the reviewed JSON beside the report and rebuilds locally. It refuses to overwrite a reviewed record. The new record belongs to the public source set once promoted. Review the diff before committing.
4. For an article, put Markdown in `website/journal/<slug>.qmd` and add its title, date, summary, slug and approved image to [records.json](website/records.json). Design notes live under notes. The same file holds the short project status. Edit the [roadmap](website/roadmap.qmd) when the next scientific decision changes.

The site derives its notebook, article listings, homepage excerpts, search index and RSS from the same dated entries. Add new simulation records with an ID, JSON metadata, a report, a matching CSV, explicit plotting and table logic in [plots.py](tools/plots.py) and a replay check. Add reviewed supporting files to the [download list](tools/downloads.txt). The two existing plots intentionally select different subsets and units.

## Publication boundary

Only `python3 -B tools/remora.py public --base-url https://example.invalid/remora/` builds the separate public output. This is a local dry run. Replace the example address with the eventual site address for a real RSS feed. The public command never reads the lab archive or private queue. It produces `public-site/` and performs no upload. Never serve the whole workspace or copy the private review into a public branch.

The [Pages workflow](.github/workflows/pages.yml) is gated by a repository variable named `REMORA_PUBLISH`. After reviewing the **entire tracked repository**, including all article drafts and license notices, the eventual maintainer can choose GitHub Actions as the Pages source and set the variable to `true`. Only then can a main-branch push or manual dispatch deploy the public build. Making a GitHub repository public exposes tracked content even when Pages is disabled.

See [GitHub's Pages workflow documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) and the [Quarto publishing guide](https://quarto.org/docs/publishing/github-pages.html).
