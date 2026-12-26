"""Official titles and links for RGAA tests, the French accessibility standard.

Titles come from rgaa_tests.json, copied from the RGAA publisher's own data files (sources
and license are at the top of that file). They are in French, the standard's only official
language. To support another RGAA version, add its titles to that file.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

SITE = "https://accessibilite.numerique.gouv.fr"
TESTS_URL = f"{SITE}/methode/criteres-et-tests/"

# The official site only shows the current version (4.1.2). RGAA 4.1 removed test 10.4.1 and
# renumbered the two after it, so these 4.0 numbers would open the wrong test there.
# https://accessibilite.numerique.gouv.fr/ressources/notes-de-revision-4-1/
MOVED_SINCE_4_0 = {
    "10.4.1": f"{SITE}/ressources/notes-de-revision-4-1/#critere-104",
    "10.4.2": f"{TESTS_URL}#10.4.1",
    "10.4.3": f"{TESTS_URL}#10.4.2",
}


@lru_cache(maxsize=1)
def _titles() -> dict[str, dict[str, str]]:
    path = Path(__file__).with_name("rgaa_tests.json")
    return json.loads(path.read_text(encoding="utf-8"))


def describe(referential: str, test: str) -> dict[str, str]:
    """Return the title and official link of a test such as 6.1.1, or {} if it is unknown."""
    title = _titles().get(referential, {}).get(test)
    if title is None:
        return {}
    url = f"{TESTS_URL}#{test}"
    if referential == "RGAA_4_0":
        url = MOVED_SINCE_4_0.get(test, url)
    return {"title": title, "help_url": url}
