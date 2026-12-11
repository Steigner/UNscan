# Documentation

Start here. Every document covers one topic and stays under 150 lines.

| Document | Read it to learn |
|---|---|
| [product.md](product.md) | What we build, for whom and why |
| [architecture.md](architecture.md) | How the app is put together: modules, data flow, exports |
| [browser.md](browser.md) | The built-in browser: capturing pages behind a sign-in, sign-ins, safety rules |
| [ocr-and-models.md](ocr-and-models.md) | The OCR pipelines (Fast and Thorough), model download and offline mode |
| [rules.md](rules.md) | How we write code and docs (KISS rules) |
| [build-and-release.md](build-and-release.md) | How the Windows, macOS and Linux installers are built and published |
| [website.md](website.md) | The static project website: how it is built, published and optimised for search |
| [catalog-maintenance.md](catalog-maintenance.md) | The model catalogue: the monthly check, its issues, notes and translations |
| [roadmap.md](roadmap.md) | Milestones, open questions and the decision log |

## Status

- Phase: public releases. Version 0.1.0 came out on 2026-12-08 and 0.2.0 on 2026-12-11; 0.2.1 is
  prepared (see [CHANGELOG.md](../CHANGELOG.md)).
- Name: **UNscan** (see [product.md](product.md#name-and-icon)). `<App>` in these docs stands for it.

## Terms

- **Docling**: an open-source library (IBM) that reads documents and returns a structured
  `DoclingDocument`.
- **Hare**: the fast speed. Docling's standard pipeline: layout model, table model, OCR.
- **Turtle**: the slow speed meant for hard inputs. The GLM-OCR vision-language model through
  Docling, also called the heavy caliber.
- **Model download**: the main moment the app goes online. The user agrees to each one. Other
  network uses are the opt-in version check, the opt-in latest model list, the Ko-fi pop-up, links
  and the built-in browser.
  See [rules.md](rules.md#offline-and-privacy).
