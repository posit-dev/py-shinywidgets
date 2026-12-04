import shutil
import subprocess
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

HERE = Path(__file__).parent
FILTER = HERE.parent / "_filters" / "images" / "images.lua"
FIXTURE = HERE / "fixtures" / "images"


@pytest.fixture(scope="module")
def soup(tmp_path_factory: pytest.TempPathFactory) -> BeautifulSoup:
    if shutil.which("quarto") is None:
        pytest.skip("quarto not installed")
    work = tmp_path_factory.mktemp("images")
    shutil.copytree(FIXTURE, work, dirs_exist_ok=True)
    shutil.copy(FILTER, work)
    subprocess.run(
        ["quarto", "render", "index.md", "--to", "html"],
        cwd=work,
        check=True,
        capture_output=True,
    )
    return BeautifulSoup((work / "index.html").read_text(), "html.parser")


def test_image_text_is_not_a_visible_caption(soup: BeautifulSoup) -> None:
    assert soup.find("figcaption") is None


def test_image_text_becomes_alt_text(soup: BeautifulSoup) -> None:
    alts = [img.get("alt") for img in soup.select("main img, body img")]
    assert alts == ["quickstart", "clicked before", "clicked after"]


def test_back_to_back_images_become_tabs(soup: BeautifulSoup) -> None:
    tabsets = soup.select(".panel-tabset")
    assert len(tabsets) == 1
    labels = [a.get_text(strip=True) for a in tabsets[0].select(".nav-link")]
    assert labels == ["clicked before", "clicked after"]
    assert [img.get("alt") for img in tabsets[0].select("img")] == labels
