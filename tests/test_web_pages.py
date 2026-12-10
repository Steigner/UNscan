"""Verify that HTML cleaning keeps the article, readable text and bounded pictures."""

import base64
from io import BytesIO
from pathlib import Path

import pytest
from bs4 import BeautifulSoup
from PIL import Image, PngImagePlugin

from unscan import links, web_pages
from unscan.convert import ConversionError, convert_html
from unscan.links import Fetched, PictureBudget
from unscan.web_pages import clean_page, refresh_address


@pytest.mark.parametrize(
    ("meta", "expected"),
    [
        ('<meta http-equiv="refresh" content="0;url=/x">', "https://example.test/x"),
        ('<meta http-equiv="ReFrEsH" content="0; URL=\'/x\'">', "https://example.test/x"),
        ('<meta http-equiv="refresh" content="0,url=x">', "https://example.test/a/x"),
        ("<meta http-equiv='refresh' content='1;url=\"x\"'>", "https://example.test/a/x"),
        ('<meta http-equiv="refresh" content="5;url=http://other.test/x">', "http://other.test/x"),
        ('<meta http-equiv="refresh" content="0;url=café">', "https://example.test/a/café"),
        ('<meta http-equiv="refresh" content="30;url=/x">', ""),
        ('<meta http-equiv="refresh" content="0;url=javascript:alert(1)">', ""),
        ('<meta http-equiv="refresh" content="0;url=data:text/html,hi">', ""),
        ('<meta http-equiv="refresh" content="0;url=file:///x">', ""),
        ('<meta http-equiv="refresh" content="0;url=/a/page">', ""),
        ('<meta http-equiv="refresh" content="0;url=#section">', ""),
        ("", ""),
        (" " * (64 * 1024) + '<meta http-equiv="refresh" content="0;url=/x">', ""),
    ],
)
def test_refresh_address(tmp_path: Path, meta: str, expected: str) -> None:
    path = tmp_path / "page.html"
    path.write_bytes(f"<!doctype html><head>{meta}</head><p>Page text</p>".encode("cp1252"))
    fetched = Fetched(path, "HTML", "https://example.test/a/page", "text/html", "cp1252")
    assert refresh_address(fetched) == expected


@pytest.mark.parametrize(
    "wrapper", ["<main>{}</main>", '<div role="main">{}</div>', "<article>{}</article>"]
)
def test_cleaning_preserves_the_article(
    tmp_path: Path, wrapper: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "page.html"
    addresses = []

    def fetch(
        url: str, folder: Path, cancel: object, *, pictures: PictureBudget, allow_private: bool
    ) -> Fetched:
        addresses.append(url)
        image = folder / "picture.png"
        Image.new("RGB", (50, 50), "red").save(image)
        return Fetched(image, "PNG", url, "image/png")

    monkeypatch.setattr(links, "fetch", fetch)
    body = (
        '<header><h1>Café</h1><ul><li>drop</li></ul><input type="checkbox"></header>'
        "<p>Keep this text.</p><script>drop</script>"
        '<div role="search">drop</div><nav><button>drop</button></nav><aside>drop</aside>'
        "<iframe>drop</iframe><form>drop</form><footer><p>Keep the note.</p></footer>"
        '<img src="tiny.png" width="47px"><img src="file:///C:/private.png">'
        '<img src="../relative.png"><img src="//cdn.test/picture.png">'
        + '<img src="big.png" height="100">'
        * 50
    )
    path.write_bytes(
        (
            "<title>Café</title><body><header>drop</header>Outside"
            + wrapper.format(body)
            + "<footer>drop</footer></body>"
        ).encode("cp1252")
    )
    title = clean_page(Fetched(path, "HTML", "http://example.test/a/page", "text/html", "cp1252"))
    assert title == "Café"
    html = path.read_text(encoding="utf-8")
    assert "Keep this text." in html and "Outside" not in html and "drop" not in html
    # The article's own header and footer stay: they hold its title and notes.
    assert "<h1>Café</h1>" in html and "Keep the note." in html
    images = BeautifulSoup(html, "html.parser").find_all("img")
    assert len(images) == len(addresses) == 40
    assert all(image["src"].startswith("data:image/png;base64,") for image in images)
    assert addresses[:2] == [
        "http://example.test/relative.png",
        "http://cdn.test/picture.png",
    ]


@pytest.mark.parametrize(
    ("base", "address"),
    [
        ("../media/", "https://example.test/media/card.png"),
        ("//cdn.test/images/", "https://cdn.test/images/card.png"),
        ("file:///pictures/", "https://example.test/a/card.png"),
        ("http://[", "https://example.test/a/card.png"),
    ],
)
def test_images_use_the_first_web_base(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, base: str, address: str
) -> None:
    path = tmp_path / "page.html"
    path.write_text(
        f'<head><base href="{base}"><base href="/second/"></head><main><img src="card.png"></main>',
        encoding="utf-8",
    )

    def fetch(
        url: str, folder: Path, cancel: object, *, pictures: PictureBudget, allow_private: bool
    ) -> Fetched:
        assert url == address
        picture = folder / "card.png"
        Image.new("RGB", (50, 50)).save(picture)
        return Fetched(picture, "PNG", url, "image/png")

    monkeypatch.setattr(links, "fetch", fetch)
    clean_page(Fetched(path, "HTML", "https://example.test/a/page", "text/html"))
    assert "data:image/png;base64," in path.read_text(encoding="utf-8")


def test_table_spans_are_clamped_with_nested_tables_counted_separately(tmp_path: Path) -> None:
    path = tmp_path / "page.html"
    path.write_text(
        '<table><tfoot><tr><th id="footer" rowspan="100">Foot</th></tr></tfoot>'
        '<tbody><tr><td id="outer" rowspan="100" colspan="'
        + "9"
        * 5000
        + '"><table><tr><td id="inner" rowspan="100">Inner</td></tr></table></td></tr>'
        "<tr><td>Body</td></tr></tbody></table>",
        encoding="utf-8",
    )
    clean_page(Fetched(path, "HTML", "https://example.test/page", "text/html"))
    soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
    assert soup.find(id="outer")["colspan"] == "1000"
    assert soup.find(id="outer")["rowspan"] == "3"
    assert soup.find(id="inner")["rowspan"] == "1"
    assert soup.find(id="footer")["rowspan"] == "1"


def test_sparse_table_exceeds_expanded_cell_limit(tmp_path: Path) -> None:
    path = tmp_path / "page.html"
    html = (
        "<table><tr><td colspan='99999999'>Wide cell</td></tr>"
        + "<tr><td>x</td></tr>" * 250
        + "</table>"
    )
    path.write_text(html, encoding="utf-8")
    with pytest.raises(ConversionError, match="250,000 expanded cells") as failure:
        clean_page(Fetched(path, "HTML", "https://example.test/page", "text/html"))
    assert failure.value.text_key == "error.link_too_big"
    assert path.read_text(encoding="utf-8") == html


def test_table_size_accounts_for_cells_shifted_by_rowspans(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "page.html"
    path.write_text(
        '<table><tr><td rowspan="2" colspan="2">A</td><td>B</td></tr>'
        '<tr><td>C</td><td colspan="2">D</td></tr></table>',
        encoding="utf-8",
    )
    monkeypatch.setattr(web_pages, "_TABLE_CELL_LIMIT", 6)
    with pytest.raises(ConversionError, match="6 expanded cells"):
        clean_page(Fetched(path, "HTML", "https://example.test/page", "text/html"))


def test_picture_pixel_limits_apply_before_decode_and_count_only_kept_images(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "page.html"
    images = []
    for side in (80, 55, 60, 50, 40):
        with BytesIO() as buffer:
            Image.new("RGB", (side, side)).save(buffer, "PNG")
            encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        images.append(f'<img alt="{side}" src="data:image/png;base64,{encoded}">')
    path.write_text(f"<main>{''.join(images)}</main>", encoding="utf-8")
    budget = PictureBudget(remaining_pixels=5500)
    monkeypatch.setattr(web_pages, "PictureBudget", lambda: budget)
    monkeypatch.setattr(web_pages, "_PICTURE_PIXEL_LIMIT", 4000)
    decoded = []
    load = PngImagePlugin.PngImageFile.load

    def check_load(picture: PngImagePlugin.PngImageFile) -> object:
        decoded.append(picture.width)
        if picture.width == 55:
            raise OSError("Unreadable picture")
        return load(picture)

    monkeypatch.setattr(PngImagePlugin.PngImageFile, "load", check_load)
    clean_page(Fetched(path, "HTML", "https://example.test/page", "text/html"))
    soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
    assert [image["alt"] for image in soup.find_all("img")] == ["60", "40"]
    assert decoded == [55, 60, 40]
    assert budget.remaining_pixels == 300


@pytest.mark.parametrize(
    ("article", "keeps_main"),
    [
        ("<article><h1>README</h1><p>" + "Story text. " * 20 + "</p></article>", False),
        # A short article is a reader's comment: the main content around it stays.
        ("<article><p>Nice post!</p></article>", True),
    ],
)
def test_one_article_with_most_text_wins_over_main(
    tmp_path: Path, article: str, keeps_main: bool
) -> None:
    path = tmp_path / "page.html"
    path.write_text(
        f"<main><h2>Latest commit</h2><p>Commit 1a2b3c, History</p>{article}</main>",
        encoding="utf-8",
    )
    clean_page(Fetched(path, "HTML", "https://example.test/page", "text/html"))
    html = path.read_text(encoding="utf-8")
    assert "Story text." in html or "Nice post!" in html
    assert ("Latest commit" in html) == keeps_main


def test_html_backend_keeps_text_before_headings_and_embeds_images(tmp_path: Path) -> None:
    path = tmp_path / "page.html"
    buffer = BytesIO()
    Image.new("RGB", (50, 50), "red").save(buffer, "PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    path.write_text(
        '<meta charset="utf-8"><title>A title</title><main><p>Lead paragraph of the page</p>'
        f'<article><p>Introduction</p><h1>Café</h1><img src="data:image/png;base64,{encoded}">'
        "<table><tr><th>Quantity</th></tr><tr><td>12</td></tr></table></article></main>",
        encoding="utf-8",
    )
    fetched = Fetched(path, "HTML", "https://example.test/page", "text/html")
    doc = convert_html(fetched, None, None)
    assert doc.name == "A title"
    assert "Introduction" in doc.export_to_markdown()
    assert "Lead paragraph" in doc.export_to_markdown()
    assert "Café" in doc.export_to_markdown()
    assert doc.pictures[0].image.pil_image.size == (50, 50)
    assert doc.tables[0].data.table_cells[1].text == "12"


def test_empty_web_page_raises_link_empty(tmp_path: Path) -> None:
    path = tmp_path / "page.html"
    path.write_text(
        "<title>App</title><main><p> </p><script>app()</script>"
        '<img src="data:image/png;base64,AAAA"></main>',
        encoding="utf-8",
    )
    with pytest.raises(ConversionError) as failure:
        convert_html(Fetched(path, "HTML", "https://example.test/app", "text/html"), None, None)
    assert failure.value.text_key == "error.link_empty"
    assert failure.value.details
