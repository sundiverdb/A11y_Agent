"""Unit tests for the RGAA test titles and links."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from auditors import rgaa  # noqa: E402


@pytest.mark.parametrize("referential, count", [("RGAA_4_1_2", 258), ("RGAA_4_0", 257)])
def test_every_test_has_a_plain_title(referential: str, count: int) -> None:
    titles = rgaa._titles()[referential]
    assert len(titles) == count
    assert all(t.strip() and "](" not in t and "`" not in t for t in titles.values())


def test_versions_have_their_own_tests() -> None:
    assert rgaa.describe("RGAA_4_1_2", "1.8.6") and not rgaa.describe("RGAA_4_0", "1.8.6")


def test_renumbered_4_0_tests_link_to_the_same_test_in_4_1() -> None:
    """Test 10.4.2 of RGAA 4.0 became 10.4.1; its link must follow, its title must not."""
    old = rgaa.describe("RGAA_4_0", "10.4.2")
    assert old["help_url"] == rgaa.describe("RGAA_4_1_2", "10.4.1")["help_url"]
    assert "perte d'information" in old["title"]
    assert "notes-de-revision" in rgaa.describe("RGAA_4_0", "10.4.1")["help_url"]
    current = set(rgaa._titles()["RGAA_4_1_2"])
    for test in rgaa._titles()["RGAA_4_0"]:
        url = rgaa.describe("RGAA_4_0", test)["help_url"]
        assert "notes-de-revision" in url or url.rpartition("#")[2] in current


def test_unknown_test_or_version_is_left_alone() -> None:
    assert rgaa.describe("RGAA_4_1_2", "99.1.1") == {}
    assert rgaa.describe("RGAA_9", "1.1.1") == {}


def test_wcag_criteria_come_from_the_rgaa() -> None:
    assert rgaa.describe("RGAA_4_1_2", "6.1.1")["wcag"] == ["1.1.1", "2.4.4", "2.5.3"]
    for version in ("RGAA_4_1_2", "RGAA_4_0"):
        assert all(rgaa.describe(version, t)["wcag"] for t in rgaa._titles()[version])
