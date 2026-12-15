"""CA LIC 9099-D "Section Cited" parsing. Cell text below is copied from real CDSS
transparency reports (event ids in each case name), trimmed to 240 chars.
Run: python scripts/test_ccld_section_cited.py   (no network, no DB)

The psycopg stub exists only while these tests load the scraper. It is removed
afterward, including sys.modules and a scraper module that bound the stub, so a
later test in the same pytest process still sees the real client.
"""
import html, inspect, io, os, re, subprocess, sys, tempfile, types, importlib.util
from contextlib import contextmanager, redirect_stdout
from datetime import date

try:
    import pytest
except ImportError:
    pytest = None

_here = os.path.dirname(os.path.abspath(__file__))
_MISSING = object()
_STUB_NAMES = ("psycopg", "psycopg.errors", "psycopg.types", "psycopg.types.json")
_PARSER_NAME = "ccld_section_cited_parser"
_SCRAPER_NAME = "scrapers.ccld_citations_ingest"
ca = None


def _install_psycopg_stub() -> None:
    for name in _STUB_NAMES:
        sys.modules[name] = types.ModuleType(name)
    psycopg = sys.modules["psycopg"]
    psycopg.Connection = object
    errors = sys.modules["psycopg.errors"]
    errors.UniqueViolation = type("UniqueViolation", (Exception,), {})
    psycopg.errors = errors
    types_mod = sys.modules["psycopg.types"]
    psycopg.types = types_mod
    json_mod = sys.modules["psycopg.types.json"]
    json_mod.Jsonb = dict
    types_mod.json = json_mod


def _snapshot_import_state() -> dict:
    keys = {name for name in sys.modules if name == "psycopg" or name.startswith("psycopg.")}
    keys.update(_STUB_NAMES)
    keys.update((_SCRAPER_NAME, _PARSER_NAME, "ccld_main"))
    return {key: sys.modules[key] if key in sys.modules else _MISSING for key in keys}


def _restore_import_state(saved: dict) -> None:
    """Put sys.modules back, then rebind a scraper that imported the stub."""
    for key in list(sys.modules):
        if key == "psycopg" or key.startswith("psycopg.") or key in (_PARSER_NAME, "ccld_main"):
            sys.modules.pop(key, None)
    for key, module in saved.items():
        if module is _MISSING:
            sys.modules.pop(key, None)
        else:
            sys.modules[key] = module
    scraper = sys.modules.get(_SCRAPER_NAME)
    if scraper is None:
        return
    bound = getattr(scraper, "psycopg", None)
    restored = sys.modules.get("psycopg")
    if bound is not None and restored is not None and bound is restored and hasattr(restored, "connect"):
        return
    if restored is not None and hasattr(restored, "connect"):
        importlib.reload(scraper)
        return
    for key in list(sys.modules):
        if key == "psycopg" or key.startswith("psycopg."):
            sys.modules.pop(key, None)
    try:
        importlib.import_module("psycopg")
    except ImportError:
        sys.modules.pop(_SCRAPER_NAME, None)
        return
    importlib.reload(scraper)


def _load_branch_parser():
    path = os.path.join(_here, "..", "scrapers", "ccld_citations_ingest.py")
    spec = importlib.util.spec_from_file_location(_PARSER_NAME, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[_PARSER_NAME] = module
    spec.loader.exec_module(module)
    return module


@contextmanager
def _parser_session():
    saved = _snapshot_import_state()
    try:
        _install_psycopg_stub()
        yield _load_branch_parser()
    finally:
        _restore_import_state(saved)


if pytest is not None:
    @pytest.fixture(scope="module", autouse=True)
    def _parser_without_leaking_psycopg():
        global ca
        with _parser_session() as module:
            ca = module
            yield

HEAD = ["Deficiency Type POC Due Date / Section Number", "DEFICIENCIES", "PLAN OF CORRECTIONS(POCs)"]

def table(blocks):
    cells = list(HEAD)
    for type_cell, reg, stmt in blocks:
        cells += [type_cell, "1 2 3 4 5 6 7", reg, "1 2 3 4 5 6 7", "POC text",
                  "", "8 9 10 11 12 13 14", stmt, "8 9 10 11 12 13 14", ""]
    return "<html><body><table><tr>" + "".join(
        "<td>%s</td>" % html.escape(c) for c in cells) + "</tr></table></body></html>"

def parsed(blocks):
    p = ca.parse_report(table(blocks), {"REPORTTYPE": "Complaint"}, "0", "")
    return [(d["section"], d["type"]) for d in p["deficiencies"] if not d.get("narrative_derived")]

CASES = {
    # event 59114f95402f795c88258d490002beb5
    'hsc_then_ccr': (
        [["Type A 10/30/2024 Section Cited HSC 1569.312(a)", "HSC 1569.312(a) Basic services requirements.  Basic services shall at a minimum include: (a) Care and supervision as defined in Section 1569.2.This requirement is not met as evidenced by:", "Based on interviews, the licensee did not comply with the section cited above. Facility staff failed to properly transfer R1 which caused R1 to sustain a skin tear on their left leg. This posed an immediate health and safety risk to residen"], ["Type A 10/30/2024 Section Cited CCR 87465(a)(4)", "CCR 87465(a)4  Incidental Medical and Dental Care (a) A plan for incidental medical and dental care shall be developed by each facility....(4) The licensee shall assist residents with self-administered medications as needed. This requiremen", "Based on record review and interviews, the licensee did not comply with the section cited above as medications are not being given to R1 and failed to provide R1’s CSDMR which posed an immediate health and safety concern to persons in care."]],
        [('1569.312(a)', 'Type A'), ('87465(a)(4)', 'Type A')],
    ),
    # event 25273139b591544d88258d46005e9dcd
    'request_denied_prefix': (
        [["Request Denied Type A 10/02/2023 Section Cited CCR 87465(a)(4)", "87465\tIncidental Medical and Dental Care (a)\tA plan for incidental medical and dental care shall be developed by each facility.  The plan shall encourage routine medical and dental care and provide for assistance in obtaining such care, by ", "Based on interviews conducted, the Licensee did not ensure that the medication Galantamine, for (R1), was administered as ordered on/around April 2023 and that no medication went missing, which posed an immediate health and safety risk to r"], ["Request Denied Type B 10/13/2023 Section Cited CCR 87468.1(a)(8)", "87468.1\tPersonal Rights of Residents in All Facilities\t(a)\tResidents in all residential care facilities for the elderly shall have all of the following personal rights: (8)\tTo have their representatives regularly informed by the licensee of", "Based on interviews conducted, the Licensee did not ensure that family members were notified that (R1) was sent to the hospital, and for what reasons, on 4/26/23, which posed a personal rights violation to residents in care."], ["Request Denied Type B 10/13/2023 Section Cited CCR 87303(a)", "87303\tMaintenance and Operation a)\tThe facility shall be clean, safe, sanitary and in good repair at all times.  Maintenance shall include provision of maintenance services and procedures for the safety and well-being of residents, employee", "Based on interviews conducted, the LIcensee did not ensure that all pull cord devices were in working order, including in (R1's) bathroom, from approximately Feb- May 2023, which posed a potential health and safety risk to residents in care"], ["Request Denied Type B 10/13/2023 Section Cited CCR 87307(a)(3)", "Reg 87307\tPersonal Accommodations and Services (a)\tLiving accommodations and grounds shall be related to the facility's function.  The facility shall be large enough to provide comfortable living accommodations and privacy for the residents", "Based on observation on 5/12/23 and 9/26/23, the Licensee did not ensure that there were paper towels or cloth towels available for use in (R1's) bathroom, which posed a potential heatlh and safety risk to residents in care."], ["Request Denied Type B 10/13/2023 Section Cited CCR 87211(a)(1)", "87211\tReporting Requirements (a)\tEach licensee shall furnish to the licensing agency such reports as the Department may require, including, but not limited to, the following: (1)\tA written report shall be submitted to the licensing agency a", "Based on interviews conducted, the LIcensee did not ensure that (R1's) family was provided with all LIC624's since moving to the community after they were requested."]],
        [('87465(a)(4)', 'Type A'), ('87468.1(a)(8)', 'Type B'), ('87303(a)', 'Type B'), ('87307(a)(3)', 'Type B'), ('87211(a)(1)', 'Type B')],
    ),
    # event a576e2fab84f036888258d4900643961
    'dismissed_is_skipped': (
        [["Request Denied Type B 11/08/2022 Section Cited CCR 87411(a)", "87411(a)  Facility personnel shall all times be ... competent to provide the services necessary to meet resident needs... This requirement is not met as evidenced by", "Based on observation, interviews and record review, the licensee did not ensure adequate personnel provided incontinent care overnight.  This poses a potential Health, Safety or Personal Rights risk to residents in care.."], ["Deficiency Dismissed Type B 11/08/2022 Section Cited CCR 87625(b)(3)", "87625(b)(3) ... the licensee shall be responsible for ... Ensuring that incontinent residents are kept clean and dry and ... the facility remains free of odors from incontinence. This requrement is not met as evidenced by", "Based on observation and interviews, the licensee did not ensure residents were kept clean and dry resulting in a strong urine odor."], ["Request Denied Type B 11/08/2022 Section Cited CCR 87303(a)", "87303(a) Maintenance Operation. The facility shall be clean, safe, sanitary and in good repair at all times. This requirement is not met as evidenced by", "Based on observation and interviews, the licensee has not conducted basic maintenance for the bathrooms and dining room walls."], ["Request Denied Type B 11/08/2022 Section Cited CCR 87625(b)(2)", "87625(b)(2) Ensuring that incontinent residents are checked during those periods of time when they are known to be incontinent, including during the night. This requirement is not met as evidenced by", "Based on observation and interviews, the licensee did not ensure overnight staff adequately checked and changed residents in care."]],
        [('87411(a)', 'Type B'), ('87303(a)', 'Type B'), ('87625(b)(2)', 'Type B')],
    ),
    # event 8a73a6a54a17f00888258e6b0000288d
    # An appealed citation is not final, so the block is skipped the same way a
    # dismissed block is. The Dec 2 backfill did not store these rows.
    'under_appeal_prefix': (
        [["Under Appeal Type A 04/28/2026 Section Cited CCR 87307(a)", "Living accommodations and grounds shall be related to the facility's function.  The facility shall be large enough to provide comfortable living accommodations and privacy for the residents, staff, and others who may reside in the facility.", "Based on observation and interviews conducted, Licensee failed to ensure there is no sleeping/ residing in garage by resident or staff. This poses an immediate health and safety risk to residents in care. *Resident refers to anyone residing"], ["Under Appeal Type A 04/28/2026 Section Cited CCR 87305(a)", "Prior to construction or alterations, all facilities shall obtain a building permit. This req is not met as evidenced by:", "Based on observation, Licensee failed to obtain a building permit for changes made to the garage floor plan which poses an immediate health and safety risk to residents in care."]],
        [],
    ),
    # An approved review may mean the citation was overturned, so it is not stored.
    'request_approved_prefix': (
        [["Request Approved Type A 03/01/2024 Section Cited CCR 87465(a)(1)", "87465 Incidental Medical and Dental Care.", "The licensee did not meet the requirement."]],
        [],
    ),
    # event 8730003092c559d688258d46005e9b65
    'ils_code_source': (
        [["Type B 05/08/2024 Section Cited ILS 1569.625", "(b)\t(1) The department shall adopt regulations to require staff members of residential care facilities for the elderly who assist residents with personal activities of daily living to receive appropriate training. This training shall consis", "Based on staff files that were reviewed and staff files that were not available, the Licensee did not ensure that all staff have completed the required initial/continuing training, which poses a potential health and safety risk to residents"], ["Type B 05/08/2024 Section Cited CCR 87412(d)", "87412\tPersonnel Records. (a)\tThe licensee shall ensure that personnel records are maintained on the licensee, administrator and each employee. This requirement is not met as evidenced by:", "Based on staff and administrator's statements, not all staff files were present and available for review and the (3) that were reviewed did not have all of the requirement documentation, which poses a potential health and safety risk to res"]],
        [('1569.625', 'Type B'), ('87412(d)', 'Type B')],
    ),
    # event 9e0a6426322da4dc88258d45007a83d4
    # No section number was printed. Do not store a null section; count the skip
    # so a backfill can hold the report.
    'type_without_date_or_section': (
        [["Type B HSC", "This LIC 809D report serves as an amendment to report created on 4/22/2022 . This report supersedes the LIC 809D report created on 4/22/2022. Complaint findings Unfouned, No deficiences cited.", ""]],
        [],
    ),
}

# Saved CDSS pages. Section, type, and severity are the brief. code_source and
# cdss_status are what the cell prefix actually says.
# (file, report type, [(section, type, severity, code_source, cdss_status), ...])
FIXTURES = [
    ("rep_216804066_inx3.html", "Complaint", [
        ("87468.1(a)(9)", "Type B", 2, "HSC", None),
    ]),
    ("e75ab694.html", "Complaint", [
        ("1569.312", "Type A", 3, "HSC", None),
        ("87303(a)", "Type B", 2, "CCR", None),
    ]),
    ("cd79f065.html", "Complaint", [
        ("1569.625(b)(2)", "Type B", 2, "HSC", None),
    ]),
    ("a602a037.html", "Other", [
        ("87468.1(a)(3)", "Type A", 3, "CCR", "request denied"),
    ]),
    ("36ad4fd5.html", "Complaint", [
        ("1569.652(c)", "Type B", 2, "HSC", None),
    ]),
    ("850d08ba.html", "Complaint", [
        ("87211(a)(1)(B)", "Type B", 2, "CCR", None),
        ("87211(a)(1)(A)", "Type B", 2, "CCR", "request denied"),
    ]),
    ("469a0a0e.html", "Complaint", []),
    ("646d88fe.html", "Complaint", []),
]
FIXTURE_DIR = os.path.join(_here, "fixtures", "ca_9099d")
SPLIT_MARKER = "This requirement is not met as evidenced by:"
MAIN_DEF_KEYS = (
    "type", "section", "regulatory_text", "deficiency_statement",
    "severity", "immediate_jeopardy", "class",
)


def formal(parsed_report):
    return [d for d in parsed_report["deficiencies"] if not d.get("narrative_derived")]


def severity_for(defn):
    """Type B is 2. Type A is 3, or 4 when the text says immediate jeopardy."""
    immediate = bool(
        ca.IMMEDIATE_JEOPARDY_RE.search(defn["regulatory_text"] or "")
        or ca.IMMEDIATE_JEOPARDY_RE.search(defn["deficiency_statement"] or "")
    )
    if defn["type"] == "Type B":
        return 2
    if defn["type"] == "Type A":
        return 4 if immediate else 3
    raise AssertionError(defn["type"])


def kept_cell_text(page_html):
    """Regulatory text and statement from each stored block, untruncated."""
    soup = ca.BeautifulSoup(page_html, "html.parser")
    rows = []
    for tbl in soup.find_all("table"):
        c = ca.cells(tbl)
        if not c or not re.match(r"^Deficiency Type\b", c[0], re.IGNORECASE):
            continue
        for i in range(ca.BLOCK_START, len(c)):
            m = ca.TYPE_SECTION_RE.match(c[i])
            if not m:
                continue
            status = (m.group(1) or "").lower() or None
            if status in ca.SKIPPED_CDSS_STATUS or not m.group(4):
                continue
            reg = ca.clean_cell(c[i + 2]) if i + 2 < len(c) else ""
            raw = ca.clean_cell(c[i + 7]) if i + 7 < len(c) else ""
            stmt = raw.split(SPLIT_MARKER, 1)[1].strip() if SPLIT_MARKER in raw else raw
            rows.append((reg, stmt))
    return rows


def load_main_parser():
    """origin/main's parse_report, without importing this branch's copy."""
    root = os.path.join(_here, "..")
    src = subprocess.check_output(
        ["git", "show", "origin/main:scrapers/ccld_citations_ingest.py"],
        cwd=root,
    )
    fd, path = tempfile.mkstemp(suffix=".py")
    try:
        os.write(fd, src)
        os.close(fd)
        spec = importlib.util.spec_from_file_location("ccld_main", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        os.unlink(path)


def test_all():
    for name, (blocks, want) in CASES.items():
        got = parsed(blocks)
        assert got == [tuple(w) for w in want], (name, got, want)


def test_statement_kept_whole():
    blocks, _ = CASES["hsc_then_ccr"]
    p = ca.parse_report(table(blocks), {"REPORTTYPE": "Complaint"}, "0", "")
    d = p["deficiencies"][0]
    assert d["regulatory_text"] == blocks[0][1] and d["deficiency_statement"] == blocks[0][2].split(
        "This requirement is not met as evidenced by:", 1)[-1].strip()
    # Type A stays at 3. The phrase here is "immediate health and safety risk",
    # which is outside the immediate-jeopardy wording (danger, jeopardy, threat, risk).
    assert d["severity"] == 3 and p["deficiencies"][1]["section"] == "87465(a)(4)"


def test_missing_section_is_counted_not_stored():
    """A block with no section number is held, not stored as section None."""
    blocks, want = CASES["type_without_date_or_section"]
    assert want == []
    p = ca.parse_report(table(blocks), {"REPORTTYPE": "Complaint"}, "0", "")
    assert formal(p) == []
    assert p["missing_section_count"] == 1
    assert all(d.get("section") for d in p["deficiencies"])


def test_under_appeal_is_skipped():
    """Under Appeal is not a final citation, and it is not a missing section."""
    blocks, want = CASES["under_appeal_prefix"]
    assert want == []
    p = ca.parse_report(table(blocks), {"REPORTTYPE": "Complaint"}, "0", "")
    assert formal(p) == []
    assert p["missing_section_count"] == 0


def test_appeal_decisions_are_kept():
    """Request Denied stays. Request Approved is logged, counted, and not stored."""
    denied = ca.parse_report(
        table(CASES["request_denied_prefix"][0]), {"REPORTTYPE": "Complaint"}, "0", "")
    assert {d["cdss_status"] for d in formal(denied)} == {"request denied"}
    blocks, want = CASES["request_approved_prefix"]
    assert want == []
    buf = io.StringIO()
    with redirect_stdout(buf):
        approved = ca.parse_report(
            table(blocks), {"REPORTTYPE": "Complaint"}, "0", "")
    assert formal(approved) == []
    assert approved["approved_skipped_count"] == 1
    assert buf.getvalue().strip() == "skipped Request Approved block: 87465(a)(1) Type A"


def test_severity_scale():
    def one(type_cell, stmt):
        p = ca.parse_report(
            table([[type_cell, "rule text", stmt]]), {"REPORTTYPE": "Other"}, "0", "")
        return formal(p)[0]

    type_b = one(
        "Type B 01/02/2024 Section Cited CCR 87303(a)",
        "This posed an immediate risk to residents.",
    )
    assert type_b["severity"] == 2 and type_b["immediate_jeopardy"] is True
    type_a = one(
        "Type A 01/02/2024 Section Cited CCR 87465(a)",
        "Staff failed to provide care.",
    )
    assert type_a["severity"] == 3 and type_a["immediate_jeopardy"] is False
    jeopardy = one(
        "Type A 01/02/2024 Section Cited HSC 1569.312",
        "This posed an immediate jeopardy to residents in care.",
    )
    assert jeopardy["severity"] == 4 and jeopardy["immediate_jeopardy"] is True
    assert severity_for(type_b) == 2
    assert severity_for(type_a) == 3
    assert severity_for(jeopardy) == 4


def test_long_cell_is_returned_whole():
    reg = "R" * 4500
    stmt = "S" * 9000
    p = ca.parse_report(
        table([["Type B 06/06/2024 Section Cited CCR 87211(a)", reg, stmt]]),
        {"REPORTTYPE": "Other"}, "0", "")
    d = formal(p)[0]
    assert d["regulatory_text"] == reg and d["deficiency_statement"] == stmt
    assert d["severity"] == 2


def test_insert_keeps_full_text_and_cited_date():
    src = inspect.getsource(ca.insert_deficiencies)
    assert "[:4000]" not in src and "[:8000]" not in src
    assert "# cited_date" in src
    inspection = inspect.getsource(ca.insert_inspection)
    # The cap text is built so this file does not contain the slice itself.
    cap = "[:" + "10000]"
    assert cap not in inspection and "[:" not in inspection.split("narrative")[1].split("raw_html_len")[0]
    narrative_clause = inspection.split('"narrative"', 1)[1].split('"raw_html_len"', 1)[0]
    assert "[:" not in narrative_clause


def test_insert_inspection_stores_whole_narrative():
    """raw_data.narrative is the parsed string, including past the old 10,000 cap."""

    class _Cur:
        def __init__(self):
            self.calls = []

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def execute(self, sql, params=None):
            self.calls.append((sql, params))

        def fetchone(self):
            return ("00000000-0000-4000-8000-0000000000aa",)

    class _Conn:
        def __init__(self):
            self.cur = _Cur()

        def cursor(self):
            return self.cur

    def stored(narrative: str) -> str:
        conn = _Conn()
        parsed = {
            "inspection_date": "2024-06-06",
            "inspection_type": "Other",
            "is_complaint": False,
            "complaint_id": None,
            "deficiencies": [],
            "source_url": "https://example.test/report",
            "outcome": "Substantiated",
            "outcomes_seen": [],
            "inspector_name": "Inspector",
            "narrative_text": narrative,
            "raw_html_len": len(narrative),
            "report_index_metadata": {"report_key": "a" * 32},
        }
        ca.insert_inspection(
            conn,
            "00000000-0000-4000-8000-0000000000bb",
            parsed,
            "00000000-0000-4000-8000-0000000000cc",
        )
        got = conn.cur.calls[0][1][-1]["narrative"]
        assert got == narrative
        assert got is narrative
        return got

    stored("N" * 10000)
    stored("N" * 10001)
    sentences = [
        f"Finding {i:04d}. The record was not kept current."
        for i in range(1, 1501)
    ]
    body = " ".join(sentences)
    long_narrative = body[-60000:] if len(body) > 60000 else body + ("x" * (60000 - len(body)))
    assert len(long_narrative) == 60000
    assert "Finding 1500." in long_narrative
    assert len(stored(long_narrative)) == 60000
    stored("")


def test_plain_ccr_matches_main():
    """A page main already parsed must come back with the same deficiency."""
    reg = "87468.1 Personal Rights of Residents in All Facilities."
    stmt = "Based on interviews, the licensee did not meet this requirement."
    page = table([["Type B 06/06/2024 Section Cited CCR 87468.1(a)(2)", reg, stmt]])
    meta = {"REPORTTYPE": "Complaint"}
    new = ca.parse_report(page, meta, "0", "")
    old = load_main_parser().parse_report(page, meta, "0", "")

    def comparable(parsed_report):
        body = {
            k: v for k, v in parsed_report.items()
            if k not in ("deficiencies", "missing_section_count", "approved_skipped_count")
        }
        body["deficiencies"] = [
            {k: d[k] for k in MAIN_DEF_KEYS} for d in parsed_report["deficiencies"]
        ]
        return body

    assert comparable(new) == comparable(old)
    d = formal(new)[0]
    assert d["section"] == "87468.1(a)(2)" and d["type"] == "Type B"
    assert d["severity"] == 2
    assert d["regulatory_text"] == reg and d["deficiency_statement"] == stmt
    assert d["code_source"] == "CCR" and d["cdss_status"] is None


def test_saved_pages():
    for name, report_type, want in FIXTURES:
        html = open(os.path.join(FIXTURE_DIR, name), encoding="utf-8").read()
        p = ca.parse_report(html, {"REPORTTYPE": report_type}, "0", "")
        defs = formal(p)
        got = [
            (d["section"], d["type"], d["severity"], d["code_source"], d["cdss_status"])
            for d in defs
        ]
        assert got == want, (name, got, want)
        assert p["missing_section_count"] == 0, name
        texts = kept_cell_text(html)
        assert len(texts) == len(defs), name
        for d, (reg, stmt) in zip(defs, texts):
            assert d["regulatory_text"] == reg, name
            assert d["deficiency_statement"] == stmt, name
            assert d["severity"] == severity_for(d), name
            assert d["regulatory_text"]
            assert d["deficiency_statement"]
        # Garden Creek's dismissed 87465(a)(2) block is printed and not stored.
        if name == "850d08ba.html":
            assert "87465(a)(2)" not in [d["section"] for d in defs]


# Glen Park at Valley Village, visit 2022-01-26. Older layout: one table per
# deficiency, with the review status in its own cell. The dismissed Type A is
# not stored. The four Request Denied citations are.
GLEN_PARK_EXPECTED = [
    ("87468(a)", "Type B"),
    ("87211(a)(2)", "Type B"),
    ("87355(e)(2)", "Type A"),
    ("87468.1(a)(11)", "Type B"),
]


def _findings_page(paragraphs, *, allegation=None, extra=""):
    """A complaint page shaped like the CDSS findings layout."""
    parts = ["<html><body>"]
    if allegation:
        parts.append("<b>ALLEGATION(S):</b><table><tr><td>1<br>2<br>3</td><td>")
        parts.append(html.escape(allegation))
        parts.append("</td></tr></table>")
    parts.append("<b>INVESTIGATION FINDINGS:</b><table>")
    for index, paragraph in enumerate(paragraphs):
        start = 1 + index * 13
        numbers = "<br>".join(str(n) for n in range(start, start + 13))
        parts.append("<tr><td>%s</td><td>%s</td></tr>" % (numbers, html.escape(paragraph)))
    parts.append(
        "<tr><td colspan='2'><table><tr>"
        "<td>Substantiated</td><td>Estimated Days of Completion:</td>"
        "</tr></table></td></tr></table>"
    )
    parts.append(extra)
    parts.append("</body></html>")
    return "".join(parts)


def _page_layouts(page_html):
    """Whether the page has a NARRATIVE table and an INVESTIGATION FINDINGS table."""
    soup = ca.BeautifulSoup(page_html, "html.parser")
    narrative = False
    findings = False
    for tbl in soup.find_all("table"):
        cells = ca.cells(tbl)
        if cells and cells[0] == "NARRATIVE":
            narrative = True
        if ca._FINDINGS_HEADING_RE.match(ca.text_before_table(tbl)):
            findings = True
    return narrative, findings


def _without_narrative(parsed_report):
    return {key: value for key, value in parsed_report.items() if key != "narrative_text"}


# Pavilion at El Dorado Hills, facility 095920187. Fetched 2026-12-15.
# The facility list still had these three reports at inx 11, 6, and 10.
PAVILION_META = {
    "rep_095920187_inx11.html": {
        "REPORTTYPE": "Complaint",
        "REPORTDATE": "08/25/2026",
        "CONTROLNUMBER": "59-AS-20260819115901",
        "FACILITYNUMBER": "095920187",
        "REPORTPAGE": (
            "http://www.fakeout.gov/WebReports/FASWebReportDisplay.nsf/0/"
            "6BA92779714256AC88258E950000193A?OpenDocument"
        ),
    },
    "rep_095920187_inx6.html": {
        "REPORTTYPE": "Complaint",
        "REPORTDATE": "09/10/2026",
        "CONTROLNUMBER": "59-AS-20260819115901",
        "FACILITYNUMBER": "095920187",
        "REPORTPAGE": (
            "http://www.fakeout.gov/WebReports/FASWebReportDisplay.nsf/0/"
            "A0BB0BC7EF0873A488258E79000017DE?OpenDocument"
        ),
    },
    "rep_095920187_inx10.html": {
        "REPORTTYPE": "Complaint",
        "REPORTDATE": "08/25/2026",
        "CONTROLNUMBER": "59-AS-20260818094110",
        "FACILITYNUMBER": "095920187",
        "REPORTPAGE": (
            "http://www.fakeout.gov/WebReports/FASWebReportDisplay.nsf/0/"
            "20FC709266F27BEB88258E9500001937?OpenDocument"
        ),
    },
}


def _pavilion(name):
    meta = PAVILION_META[name]
    inx = name.split("inx")[1].split(".")[0]
    source = (
        "https://www.ccld.dss.ca.gov/transparencyapi/api/FacilityReports"
        "?facNum=095920187&inx=%s" % inx
    )
    page = open(os.path.join(FIXTURE_DIR, name), encoding="utf-8").read()
    parsed = ca.parse_report(page, meta, "095920187", source)
    return page, parsed, source


def test_investigation_findings_pages():
    """Findings-only pages keep the paragraph and the same citations as before.

    Dismissed blocks are still skipped. Request Denied blocks are still stored.
    The section is the printed number, with no CCR prefix, and the visit date
    still comes from the header. The line-number margin is not part of the narrative.
    """
    page, dismissed, source = _pavilion("rep_095920187_inx11.html")
    narrative = dismissed["narrative_text"]
    assert len(narrative) == 972
    assert narrative.startswith("On August 25, 2026, Licensing Program Analyst")
    assert narrative.endswith("Appeal rights and report left with facility.")
    assert "1 2 3 4 5 6 7 8 9 10 11 12 13" not in narrative
    assert "Estimated Days of Completion" not in narrative
    assert "Staff did not ensure that resident did not have contact with harmful chemicals." not in narrative
    assert "87309(a)(1)" in page
    assert dismissed["deficiencies"] == []
    assert dismissed["inspection_date"] == date(2026, 8, 25)
    assert dismissed["complaint_id"] == "59-AS-20260819115901"
    assert dismissed["source_url"] == source
    assert dismissed["report_index_metadata"]["report_key"] == "6ba92779714256ac88258e950000193a"

    page, empty, source = _pavilion("rep_095920187_inx6.html")
    narrative = empty["narrative_text"]
    assert len(page) == 10999
    assert len(narrative) == 1071
    assert narrative.startswith("On 9/10/2026, Licensing Program Analysts")
    assert narrative.endswith("Report left with facility.")
    assert "1 2 3 4 5 6 7 8 9 10 11 12 13" not in narrative
    assert "Estimated Days of Completion" not in narrative
    assert "Staff did not prevent the spread of scabies." not in narrative
    assert empty["deficiencies"] == []
    assert empty["inspection_date"] == date(2026, 9, 10)
    assert empty["complaint_id"] == "59-AS-20260819115901"
    assert empty["source_url"] == source
    assert empty["report_index_metadata"]["report_key"] == "a0bb0bc7ef0873a488258e79000017de"

    _page, kept, source = _pavilion("rep_095920187_inx10.html")
    narrative = kept["narrative_text"]
    assert len(narrative) == 1133
    assert narrative.startswith("On August 25, 2026, Licensing Program Analyst")
    assert narrative.endswith("Appeal rights and report left with facility.")
    assert "1 2 3 4 5 6 7 8 9 10 11 12 13" not in narrative
    assert "Staff do not ensure residents' bedding is free from ants" not in narrative
    defs = formal(kept)
    assert [(d["section"], d["type"], d["cdss_status"]) for d in defs] == [
        ("87309(3)(c)", "Type A", "request denied"),
        ("87468.1(a)(2)", "Type A", "request denied"),
    ]
    for deficiency in defs:
        assert "cited_date" not in deficiency
        assert not deficiency["section"].startswith(("CCR", "HSC"))
        assert "POC due date" not in (deficiency["deficiency_statement"] or "")
        assert "08/26/2026" not in (deficiency["section"] or "")
    assert kept["inspection_date"] == date(2026, 8, 25)
    assert kept["complaint_id"] == "59-AS-20260818094110"
    assert kept["source_url"] == source
    assert kept["report_index_metadata"]["report_key"] == "20fc709266f27beb88258e9500001937"
    print(
        "pavilion narratives: inx11 0 -> %s, inx6 0 -> %s, inx10 0 -> %s"
        % (len(dismissed["narrative_text"]), len(empty["narrative_text"]), len(narrative))
    )


def test_findings_paragraphs_skip_line_numbers_and_banner():
    """Line numbers and the outcome banner are not findings, and nothing is cut off."""
    long_finding = (
        "On August 25, 2026, Licensing Program Analyst saw ants on the bedding. " * 400
    ).strip()
    assert len(long_finding) > 10000
    second = "Second finding about the brief."
    page = _findings_page(
        [long_finding, second],
        allegation="Staff did not keep chemicals locked.",
    )
    parsed = ca.parse_report(page, {"REPORTTYPE": "Complaint"}, "0", "https://example.test/r")
    assert parsed["narrative_text"] == long_finding + " " + second
    assert "chemicals locked" not in parsed["narrative_text"]
    assert "Estimated Days of Completion" not in parsed["narrative_text"]
    assert "1 2 3 4 5 6 7 8 9 10 11 12 13" not in parsed["narrative_text"]
    assert len(parsed["narrative_text"]) > 10000


def test_both_layouts_keep_the_narrative_text_once():
    """A NARRATIVE table stays the narrative, so findings text is not added again.

    Reports that print both already have a narrative. The findings heading is
    the opening of that same account. Adding it would change those saved
    reports, and it would repeat the opening where the NARRATIVE cell already
    contains it. The blank narratives were the pages with no NARRATIVE table.
    """
    main = load_main_parser()
    shared = "Alpha findings sentence about the same event."
    duplicated = _findings_page([shared], extra=(
        "<table><tr><td>NARRATIVE</td></tr>"
        "<tr><td>1<br>2<br>3</td><td>%s</td></tr></table>" % html.escape(shared)
    ))
    meta = {"REPORTTYPE": "Complaint"}
    new = ca.parse_report(duplicated, meta, "0", "")
    old = main.parse_report(duplicated, meta, "0", "")
    assert new == old
    assert new["narrative_text"].count(shared) == 1

    opening = "Opening only on the findings page."
    continuation = "Continuation on the narrative page."
    both = _findings_page([opening], extra=(
        "<table><tr><td>NARRATIVE</td></tr>"
        "<tr><td>1<br>2<br>3</td><td>%s</td></tr></table>" % html.escape(continuation)
    ))
    new = ca.parse_report(both, meta, "0", "")
    old = main.parse_report(both, meta, "0", "")
    assert new == old
    assert opening not in new["narrative_text"]
    assert continuation in new["narrative_text"]

    # A NARRATIVE table that contributes no prose still blocks the findings
    # block. Falling through would change a page main already parsed as blank.
    numbered = _findings_page(
        ["Opening paragraph that is real."],
        extra="<table><tr><td>NARRATIVE</td><td>42</td></tr></table>",
    )
    new = ca.parse_report(numbered, meta, "0", "")
    old = main.parse_report(numbered, meta, "0", "")
    assert new == old
    assert new["narrative_text"] == ""


# Saved pages that already use a NARRATIVE table. Two of them are named here
# so the regression is visible: Glen Park is NARRATIVE only, and the Trudez
# complaint prints both layouts.
NARRATIVE_REGRESSION = (
    "17614e77ac802a0088258d49000b026a.html",
    "36ad4fd5.html",
)


def test_saved_ccld_pages_match_main_unless_findings_only():
    """Every saved page with a NARRATIVE table matches origin/main exactly.

    Findings-only pages may gain a narrative. Complaint id, source URL, report
    key, dates, and deficiencies on those pages stay what main already returned.
    """
    main = load_main_parser()
    meta = {
        "REPORTTYPE": "Complaint",
        "REPORTDATE": "06/06/2024",
        "CONTROLNUMBER": "59-AS-20240606000000",
        "FACILITYNUMBER": "095920187",
        "REPORTPAGE": (
            "http://www.fakeout.gov/WebReports/FASWebReportDisplay.nsf/0/"
            "0123456789ABCDEF0123456789ABCDEF?OpenDocument"
        ),
    }
    source = (
        "https://www.ccld.dss.ca.gov/transparencyapi/api/FacilityReports"
        "?facNum=095920187&inx=3"
    )
    unchanged = []
    findings_only = []
    for name in sorted(os.listdir(FIXTURE_DIR)):
        if not name.endswith(".html") or name.startswith("._"):
            continue
        page = open(os.path.join(FIXTURE_DIR, name), encoding="utf-8").read()
        new = ca.parse_report(page, meta, "095920187", source)
        old = main.parse_report(page, meta, "095920187", source)
        has_narrative, has_findings = _page_layouts(page)
        if has_narrative or not has_findings:
            assert new == old, name
            unchanged.append(name)
            continue
        assert _without_narrative(new) == _without_narrative(old), name
        assert old["narrative_text"] == "", name
        assert len(new["narrative_text"]) > 0, name
        assert new["complaint_id"] == old["complaint_id"] == meta["CONTROLNUMBER"]
        assert new["source_url"] == old["source_url"] == source
        assert new["inspection_date"] == old["inspection_date"]
        assert new["report_index_metadata"] == old["report_index_metadata"]
        assert new["deficiencies"] == old["deficiencies"]
        findings_only.append(name)
    for name in NARRATIVE_REGRESSION:
        assert name in unchanged, name
    assert len(unchanged) >= len(NARRATIVE_REGRESSION)
    assert {
        "rep_095920187_inx11.html",
        "rep_095920187_inx6.html",
        "rep_095920187_inx10.html",
    } == set(findings_only)
    print("narrative fixtures unchanged: %s" % len(unchanged))
    print("findings-only fixtures: %s %s" % (len(findings_only), ", ".join(findings_only)))


def test_legacy_dismissed_block_is_skipped():
    html = open(
        os.path.join(FIXTURE_DIR, "17614e77ac802a0088258d49000b026a.html"),
        encoding="utf-8",
    ).read()
    p = ca.parse_report(html, {"REPORTTYPE": "Inspection"}, "0", "")
    got = [(d["section"], d["type"]) for d in formal(p)]
    assert got == GLEN_PARK_EXPECTED, got
    assert "87303(e)(2)" not in [d["section"] for d in formal(p)]
    assert p["approved_skipped_count"] == 0


if __name__ == "__main__":
    with _parser_session() as module:
        ca = module
        test_all()
        test_statement_kept_whole()
        test_missing_section_is_counted_not_stored()
        test_under_appeal_is_skipped()
        test_appeal_decisions_are_kept()
        test_severity_scale()
        test_long_cell_is_returned_whole()
        test_insert_keeps_full_text_and_cited_date()
        test_insert_inspection_stores_whole_narrative()
        test_plain_ccr_matches_main()
        test_saved_pages()
        test_legacy_dismissed_block_is_skipped()
        test_investigation_findings_pages()
        test_findings_paragraphs_skip_line_numbers_and_banner()
        test_both_layouts_keep_the_narrative_text_once()
        test_saved_ccld_pages_match_main_unless_findings_only()
    leftover = sys.modules.get("psycopg")
    assert leftover is None or hasattr(leftover, "connect")
    print("ok", len(CASES), "cases", len(FIXTURES), "fixtures")
