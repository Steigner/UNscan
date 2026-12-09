# Model catalogue maintenance

The UNscan website hosts the model catalogue. The app ships no copy of it.
The monthly check opens an issue for maintainers to review.

## How the data flows

```text
Docling's catalogue page -+
Installed Docling --------+
Hugging Face API ---------+--> scripts/build_model_catalog.py
scripts/model_notes.json -+        |
scripts/catalog_ocr.py ---+        v
                            site/models.json
```

The script writes `site/models.json`, and GitHub Pages publishes it. The website serves the same
file for every language and every app version.

In Settings, under Updates, "Load the latest model list from the website" is off by default. The
choice is saved as `online_catalog` in `settings.json`. With the switch off, there is no
"Add a model…" button and the catalogue makes no network requests. The app offers only its two
default models. Any extra models already installed stay visible in Settings and can still be
used or deleted.

With the switch on, "Add a model…" reads the website's `models.json` each time the user opens it.
If the request fails or the list cannot be read, the app shows an error with "Try again".
If a user tries to download a model that their version of Docling does not know, the app reports
"This model needs a newer version of the app."

## The monthly check

`.github/workflows/catalog-watch.yml` runs at 04:23 UTC on the first of each month. To run it by
hand, open Actions, select "Model catalogue check" and click "Run workflow". GitHub disables
scheduled workflows after 60 days without repository activity, so the check is monthly.

It uses `windows-latest` like `tests.yml`, with the small CPU-only PyTorch build from the lockfile.
It runs `uv sync --frozen`, then `uv run python scripts/build_model_catalog.py --check --report catalog-report.md`.
The workflow has `contents: read` and `issues: write` permissions.

| Exit code | Meaning | Workflow action |
|---|---|---|
| 0 | Up to date | A month without changes is silent. |
| 1 | Differences found | Opens "Model catalogue changed" with `catalog-diff`. |
| 2 | Could not build | Opens "Model catalogue check failed" with `catalog-check-failed` and fails the run. |

Any exception while building or comparing returns 2. Docling's page layout might have changed or
a website might be unreachable. A failed Hugging Face lookup also returns 2 because the sizes and
licences would be wrong. A report that cannot be written also returns 2, even when the check
found differences. The workflow treats code 2, and code 1 without a report, as a failed check.

If an open issue already has the label, the workflow updates its description and adds a comment
to that issue. The report is in English because the repository is public. It shows the locked
Docling version and the latest on PyPI, and ends with a link to the run.

The check matches models by `id` and reports additions and removals. It compares all entry fields
except `params_m`, which is derived from `params`. It reports a changed `size_mb` value only when
the download size changes by more than 10 %. A size that appears or disappears is always
reported. It compares all top-level fields except `generated`.
The comparison, the report and the check are in `scripts/catalog_diff.py` (the build script
passes the PyPI lookup in). `tests/test_catalog_diff.py` tests them without network access.

## Run it yourself

From the repository root, check for differences or write the report to a file.

```bash
uv run python scripts/build_model_catalog.py --check
uv run python scripts/build_model_catalog.py --check --report catalog-report.md
```

To update the catalogue, rebuild it and then regenerate the site. Run the tests before
committing.

```bash
uv run python scripts/build_model_catalog.py
uv run python scripts/build_site.py
uv run pytest
```

## What to do with an issue

| What changed | What we do | New app release? |
|---|---|---|
| Information only: notes, sizes, licences, or a new model that the Docling in this repository already knows | Update `scripts/model_notes.json` (with translations), rebuild the catalogue and site, and commit. After GitHub Pages publishes them, users who enabled the list see the changes the next time they open it. | No |
| A new model needs a newer Docling (`in_docling: false`) | Nothing at once: the app lists it as needing a newer version. Later: upgrade Docling, run the tests and one real conversion, then release. | Yes |
| A model was removed or renamed, or its repository changed | First check what happens to a copy that users already downloaded (its `<id>.ready` marker), then update the catalogue. | Depends |

- For information-only changes, review the notes and translations, then rebuild the site after
  the catalogue so the published pages match the data.
- When upgrading Docling, run `uv lock --upgrade-package docling`, the tests and one real
  conversion with the new model. Rebuild the catalogue and site, then release.
- For a removal, rename or repository change, check whether an existing `<id>.ready` marker still
  points to a usable download before updating the catalogue.

## Notes and translations

`scripts/catalog_ocr.py` holds the facts about the two OCR engines the app can run (key, measured
download size, licence); re-measure the size when Docling changes their files.

In `scripts/model_notes.json`, give each entry a `note` of one or two short English sentences.
Put the other 9 languages in `notes` using `cs`, `de`, `es`, `fr`, `it`, `pl`, `pt-BR`,
`zh-CN` and `ja`. Optional fields are `fit` to override the laptop rating and `remote_code`
to describe remote code requirements per engine.

The build script copies `notes` into every model in `models.json`. It warns about missing
translations and unknown language codes and continues the build. The app shows the note in the
interface language and uses English if the translation is missing. Installed models keep their
notes in `<id>.json`. The format stays at `schema: 1`. Older apps ignore `notes`.

The translations were machine-made on 2026-11-30. Native speakers can improve them by pull request.

## The address is a contract

`CATALOG_URL` in `src/unscan/catalog.py` is `https://steigner.github.io/UNscan/models.json`.
Released apps keep asking that address. GitHub Pages does not redirect it after a repository
rename. If the old address stops answering, released apps lose access to the list because they
ship no copy. With a custom domain, the `github.io` address redirects and continues to work.
The repository got its final name, `UNscan`, before the first public release; don't rename it
again.

## Before a release

Run `uv run python scripts/build_model_catalog.py --check` to check the website list. If there
are differences, rebuild the catalogue and site and commit them.

## First run

The workflow and GitHub Pages are waiting for the first push of `main`. After that push,
run "Model catalogue check" once by hand to see it work. The workflow creates its labels.
