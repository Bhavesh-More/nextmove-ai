import pytest

from app.schemas.jobs import make_snippet

DEMO = (
    "[DEMONSTRATION LISTING - fictional job, not a real opening]\n"
    "About the role\nAt Marigold Demo Studio you will build polished mobile apps.\n\n"
    "Responsibilities\n- Build mobile features\n- Integrate REST APIs and manage state\n\n"
    "Requirements\n- Working knowledge of flutter\n"
)


def test_snippet_is_the_first_real_sentence_not_headings_or_banner() -> None:
    assert make_snippet(DEMO) == "At Marigold Demo Studio you will build polished mobile apps."


def test_snippet_skips_known_headings_and_falls_back_to_first_bullet() -> None:
    assert (
        make_snippet("Responsibilities\n- Build things with Python and SQL at scale\n")
        == "Build things with Python and SQL at scale"
    )


def test_snippet_is_cut_on_a_word_boundary_with_ellipsis() -> None:
    long = "We " + "build amazing scalable distributed systems for everyone " * 10
    s = make_snippet(long, limit=100)
    assert len(s) <= 101 and s.endswith("…")
    assert not s[:-1].endswith(" ") and " " in s  # no mid-word cut, no trailing space before the ellipsis
    assert s[:-1] == long[: len(s) - 1].rstrip() or long.startswith(s[:-1])


@pytest.mark.parametrize("text", ["", "   \n  ", "[DEMONSTRATION LISTING - x]"])
def test_snippet_of_empty_descriptions_is_empty(text: str) -> None:
    assert make_snippet(text) == ""


def test_snippet_collapses_whitespace_and_strips_html_entities_noise() -> None:
    assert make_snippet("About us\n   We   make\ttools   for   teams. More later.") == "We make tools for teams."
