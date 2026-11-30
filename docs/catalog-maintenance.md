# Model catalogue maintenance

Unscan ships a model catalogue and publishes the same list on its website.
The monthly check opens an issue for maintainers to review.

## How the data flows

```text
Docling's catalogue page -+
Installed Docling --------+
Hugging Face API ---------+--> scripts/build_model_catalog.py
scripts/model_notes.json -+        |                   |
                                   v                   v
                            site/models.json    src/unscan/assets/models.json
```

`site/models.json` is the source of truth and GitHub Pages publishes it. The script writes both
copies in one run. A test checks that they are identical. The website has a single `models.json`
endpoint for all languages.

In Settings, under Updates, "Load the latest model list from the website" is off by default. The
choice is saved as `online_catalog` in `settings.json`. When it is off, "Add a model…" uses the
bundled copy offline and its footer says so. Users get catalogue changes with the next app release.
When it is on, opening the list reads the website's `models.json`. If the request fails, the app
uses the bundled copy. The app never reads Docling's catalogue page.

## The monthly check

`.github/workflows/catalog-watch.yml` runs at 04:23 UTC on the first of each month. To run it by
hand, open Actions, select "Model catalogue check" and click "Run workflow". GitHub disables
scheduled workflows after 60 days without repository activity, so the check is monthly.

It uses `windows-latest` like `ci.yml`, with the small CPU-only PyTorch build from the lockfile.
It runs `uv sync --frozen`, then `uv run python scripts/build_model_catalog.py --check --report catalog-report.md`.
The workflow has `contents: read` and `issues: write` permissions.

| Exit code | Meaning | Workflow action |
|---|---|---|
| 0 | Up to date | A month without changes is silent. |
| 1 | Differences found | Opens "Model catalogue changed" with `catalog-diff`. |
| 2 | Could not build | Opens "Model catalogue check failed" with `catalog-check-failed` and fails the run. |

Any exception while building or comparing returns 2. Docling's page layout might have changed or
a website might be unreachable. A failed Hugging Face lookup also returns 2 because the sizes and
licences would be wrong. The workflow treats every outcome except "code 1 with a report" as a
failed check.

If an open issue already has the label, the workflow updates its description and adds a comment
to that issue. The report is in English because the repository is public. It shows the locked
Docling version and the latest on PyPI, and ends with a link to the run.

The check matches models by `id` and reports additions and removals. It compares all entry fields
except `params_m`, which is derived from `params`. It reports a `size_mb` change only when the
download size changes by more than 10 %. It compares all top-level fields except `generated`.
The comparison, the report and the check are in `scripts/catalog_diff.py` (the build script
passes the PyPI lookup in). `tests/test_catalog_diff.py` tests them without network access.

## Run it yourself

From the repository root, check for differences or write the report to a file.

```bash
uv run python scripts/build_model_catalog.py --check
uv run python scripts/build_model_catalog.py --check --report catalog-report.md
```

To update the catalogue, rebuild both copies and then regenerate the site. Run the tests before
committing.

```bash
uv run python scripts/build_model_catalog.py
uv run python scripts/build_site.py
uv run pytest
```

## What to do with an issue

| What changed | What we do | New app release? |
|---|---|---|
| Information only: notes, sizes, licences, or a new model that the Docling in this repository already knows | Update `scripts/model_notes.json` (with translations), run `uv run python scripts/build_model_catalog.py` and commit. GitHub Pages publishes it; apps that load the latest model list see it at once, the others with the next release. | No |
| A new model needs a newer Docling (`in_docling: false`) | Nothing at once: the app lists it as needing a newer version. Later: upgrade Docling, run the tests and one real conversion, then release. | Yes |
| A model was removed or renamed, or its repository changed | First check what happens to a copy that users already downloaded (its `<id>.ready` marker), then update the catalogue. | Depends |

- For information-only changes, review the notes and translations, then rebuild the site after
  the catalogue so the published pages match the data.
- When upgrading Docling, run `uv lock --upgrade-package docling`, the tests and one real
  conversion with the new model. Rebuild the catalogue and site, then release.
- For a removal, rename or repository change, check whether an existing `<id>.ready` marker still
  points to a usable download before updating the catalogue.

## Notes and translations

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

`CATALOG_URL` in `src/unscan/catalog.py` is `https://steigner.github.io/OCR-TextGrab/models.json`.
Released apps keep asking that address. GitHub Pages does not redirect it after a repository
rename. Older apps with the switch on then keep working with their bundled list. With a custom
domain, the `github.io` address redirects and continues to work. Decide the final address
before the first public release.

## Before a release

Run `uv run python scripts/build_model_catalog.py --check` and make sure it reports that the
catalogue is up to date. If there are differences, rebuild the catalogue and site and commit
them so the bundled copy is current.

## First run

The workflow and GitHub Pages are waiting for the first push of `main`. After that push,
run "Model catalogue check" once by hand to see it work. The workflow creates its labels.
