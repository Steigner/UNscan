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
    folder: str = r"C:\Users\Alex\Documents"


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
    "de": Sample(
        title="Frühlingsworkshop: Ablauf und Budget",
        sentences=("Die Anmeldung beginnt am 3. März.", "Es gibt 24 Plätze."),
        bullets=("Bitte Laptop mitbringen", "Mittagessen inklusive", "Zertifikat per E-Mail"),
        header=("Posten", "Anzahl", "Preis"),
        rows=(
            ("Raummiete", "1", "180 €"),
            ("Kaffee und Essen", "24", "288 €"),
            ("Material", "24", "96 €"),
        ),
        file_name="fruehlingsworkshop.png",
        result_name="fruehlingsworkshop.docx",
    ),
    "es": Sample(
        title="Taller de primavera: plan y presupuesto",
        sentences=("La inscripción abre el 3 de marzo.", "Hay 24 plazas disponibles."),
        bullets=("Trae tu computadora", "Almuerzo incluido", "Certificado por correo"),
        header=("Concepto", "Cantidad", "Precio"),
        rows=(
            ("Alquiler de sala", "1", "180 €"),
            ("Café y almuerzo", "24", "288 €"),
            ("Materiales", "24", "96 €"),
        ),
        file_name="taller-de-primavera.png",
        result_name="taller-de-primavera.docx",
    ),
    "fr": Sample(
        title="Atelier de printemps : programme et budget",
        sentences=("Les inscriptions ouvrent le 3 mars.", "Il y a 24 places."),
        bullets=("Apportez un ordinateur portable", "Déjeuner compris", "Attestation par e-mail"),
        header=("Poste", "Quantité", "Prix"),
        rows=(
            ("Location de salle", "1", "180 €"),
            ("Café et déjeuner", "24", "288 €"),
            ("Fournitures", "24", "96 €"),
        ),
        file_name="atelier-de-printemps.png",
        result_name="atelier-de-printemps.docx",
    ),
    "it": Sample(
        title="Laboratorio di primavera: piano e budget",
        sentences=("Le iscrizioni aprono il 3 marzo.", "I posti disponibili sono 24."),
        bullets=("Porta un portatile", "Pranzo incluso", "Attestato via e-mail"),
        header=("Voce", "Quantità", "Prezzo"),
        rows=(
            ("Affitto sala", "1", "180 €"),
            ("Caffè e pranzo", "24", "288 €"),
            ("Materiali", "24", "96 €"),
        ),
        file_name="laboratorio-di-primavera.png",
        result_name="laboratorio-di-primavera.docx",
    ),
    "pl": Sample(
        title="Wiosenne warsztaty: plan i budżet",
        sentences=("Zapisy rozpoczynają się 3 marca.", "Dostępne są 24 miejsca."),
        bullets=("Zabierz laptop", "Obiad w cenie", "Certyfikat prześlemy e-mailem"),
        header=("Pozycja", "Liczba", "Cena"),
        rows=(
            ("Wynajem sali", "1", "780 zł"),
            ("Kawa i obiad", "24", "1 200 zł"),
            ("Materiały", "24", "420 zł"),
        ),
        file_name="wiosenne-warsztaty.png",
        result_name="wiosenne-warsztaty.docx",
    ),
    "pt-BR": Sample(
        title="Oficina de primavera: plano e orçamento",
        sentences=("As inscrições abrem em 3 de março.", "Há 24 vagas."),
        bullets=("Traga um notebook", "Almoço incluído", "Certificado por e-mail"),
        header=("Item", "Quant.", "Preço"),
        rows=(
            ("Aluguel da sala", "1", "R$ 900"),
            ("Café e almoço", "24", "R$ 1.440"),
            ("Materiais", "24", "R$ 480"),
        ),
        file_name="oficina-de-primavera.png",
        result_name="oficina-de-primavera.docx",
    ),
    "zh-CN": Sample(
        title="春季工作坊：安排与预算",
        sentences=("3 月 3 日开始报名。", "名额限 24 人。"),
        bullets=("请携带笔记本电脑", "提供午餐", "证书通过电子邮件发送"),
        header=("项目", "数量", "费用"),
        rows=(("场地租赁", "1", "¥ 900"), ("咖啡和午餐", "24", "¥ 1,440"), ("材料", "24", "¥ 480")),
        file_name="春季工作坊.png",
        result_name="春季工作坊.docx",
    ),
    "ja": Sample(
        title="春の講習会：日程と予算",
        sentences=("受付は 3 月 3 日からです。", "定員は 24 名です。"),
        bullets=("ノートパソコンを持参", "昼食付き", "修了証はメールで送付"),
        header=("項目", "数量", "費用"),
        rows=(
            ("会場費", "1", "18,000 円"),
            ("コーヒーと昼食", "24", "28,800 円"),
            ("資料代", "24", "9,600 円"),
        ),
        file_name="春の講習会.png",
        result_name="春の講習会.docx",
    ),
}


def sample_language(language: str) -> str:
    """Choose a sample the built-in Fast recognizer can read."""
    return language if language in SAMPLES else "en"
