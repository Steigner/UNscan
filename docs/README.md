# Documentation

Start here. Every document covers one topic and stays under 150 lines.

| Document | Read it to learn |
|---|---|
| [product.md](product.md) | What we build, for whom and why |
| [architecture.md](architecture.md) | How the app is put together: modules, data flow, exports |
| [ocr-and-models.md](ocr-and-models.md) | The OCR pipelines (Fast and Thorough), model download and offline mode |
| [rules.md](rules.md) | How we write code and docs (KISS rules) |
| [build-and-release.md](build-and-release.md) | How the Windows, macOS and Linux installers are built and published |
| [website.md](website.md) | The static project website: how it is built, published and optimised for search |
| [catalog-maintenance.md](catalog-maintenance.md) | The model catalogue: the monthly check, its issues, notes and translations |
| [roadmap.md](roadmap.md) | Milestones, open questions and the decision log |

## Status

- Phase: building v1 (2026-11-22).
- Name: **Unscan** (see [product.md](product.md#name-and-icon)). `<App>` in these docs stands for it.
- Sample inputs for testing live in `data/`.
- An earlier prototype (CustomTkinter + Docling + PyInstaller) is kept in a git stash named
  `pre-brainstorm: puvodni OCR-TextGrab kod + data (2026-11-22)`. Use it only as a reference.
  Find it with `git stash list`, then read a file with `git show 'stash@{N}^3:<path>'`.

## Terms

- **Docling**: an open-source library (IBM) that reads documents and returns a structured
  `DoclingDocument`.
- **Hare**: the fast speed. Docling's standard pipeline: layout model, table model, OCR.
- **Turtle**: the slow speed meant for hard inputs. The GLM-OCR vision-language model through
  Docling, also called the heavy caliber.
- **Model download**: the main moment the app goes online. The user agrees to each one. Other
  network uses are the opt-in version check, the opt-in latest model list and the Ko-fi pop-up.
  See [rules.md](rules.md#offline-and-privacy).
