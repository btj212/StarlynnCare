"""The free Census batch: a wrong position puts a home in the wrong city, so a
tie, a miss or a match in another state is left without one.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scrapers"))

from new_state_geocode import batch_file, read_matches  # noqa: E402

REPLY = '''"a","1 Main St, Town, VA, 22801","Match","Exact","1 MAIN ST, TOWN, VA, 22801","-78.869123456,38.449123456","1","L"
"b","2 Main St, Town, VA, 22801","No_Match"
"c","3 Main St, Town, VA, 22801","Tie"
"d","4 Main St, Town, VA, 22801","Match","Non_Exact","4 MAIN ST, TOWN, WV, 25401","-77.9,39.4","2","R"
'''


def test_only_a_match_in_the_state_is_kept():
    assert read_matches(REPLY, "VA") == {"a": (38.449123, -78.869123)}


def test_the_file_has_five_columns_and_keeps_commas_in_the_street():
    body = batch_file([("a", "1 Main St,\n Unit 2", "Town", None)], "VA")
    assert body == 'a,"1 Main St, Unit 2",Town,VA,\r\n'
