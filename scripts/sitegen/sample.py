"""The invented sample document of the website.

One document, written here once, becomes the pictured scan (make_site_images.py), the Word
result in the hero demo and the app screenshots. It is our own text, so no third-party
material is shown on the site.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    """A small page with a title, a paragraph, a list and a table."""

    title: str
    sentences: tuple[str, ...]
    bullets: tuple[str, ...]
    header: tuple[str, str, str]
    rows: tuple[tuple[str, str, str], ...]
    file_name: str
    result_name: str
    folder: str


SAMPLES: dict[str, Sample] = {
    "en": Sample(
        title="Spring workshop: plan and budget",
        sentences=("Registration opens on 3 March.", "Places are limited to 24 people."),
        bullets=("Bring a laptop", "Lunch is included", "Certificates are sent by email"),
        header=("Item", "Qty", "Price"),
        rows=(
            ("Room hire", "1", "€180"),
            ("Coffee and lunch", "24", "€288"),
            ("Materials", "24", "€96"),
        ),
        file_name="workshop-plan.png",
        result_name="workshop-plan.docx",
        folder=r"C:\Users\Alex\Documents",
    ),
    "cs": Sample(
        title="Jarní workshop: plán a rozpočet",
        sentences=("Registrace začíná 3. března.", "Počet míst je omezen na 24 osob."),
        bullets=("Vezměte si notebook", "Oběd je v ceně", "Osvědčení pošleme e-mailem"),
        header=("Položka", "Počet", "Cena"),
        rows=(
            ("Pronájem sálu", "1", "4 500 Kč"),
            ("Káva a oběd", "24", "7 200 Kč"),
            ("Materiály", "24", "2 400 Kč"),
        ),
        file_name="plan-workshopu.png",
        result_name="plan-workshopu.docx",
        folder=r"C:\Users\Jana\Documents",
    ),
}
