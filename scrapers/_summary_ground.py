"""Ground a finding description in that deficiency's own evidence, and the v6 checks that still apply.

The model writes one description per deficiency. A content word has to appear in that
finding's evidence (stem or a documented synonym), not merely somewhere else in the report.
Rule text before "not met as evidenced by" is the statute, not the finding.

Fallback when a span has no "not met as evidenced by" marker: drop sentences that read as
the rule (must/shall, Subd., OAR, section sign, Title 22). If that leaves nothing, the
whole span is the evidence and the reason says so.

Synonyms (description word -> a form that may appear in the span):
  became/turned, timeframe/time frame. "direct-care" matches "direct" and "care".
  A possessive ("employee's") matches the same noun. "staff member" adds no fact
  beyond "staff". "specified timeframe" matches "required time frame".
  determined/determination/determine are one lemma. review/reviewed/reviewing are one lemma.
  seeing/saw/seen are one lemma. throughout matches "all over". near matches "along".
  present matches "observed". A short plural ("beds") matches the singular.
  Number words match the same digit in the span (one = 1, eighteen = 18).
  "one hundred twenty" is 120, including next to F. "employee's" and "employees"
  match "employee". "o'clock" is a time word. "First Aid" is not a person's name.

A Title-Case pair is a person name only when neither word is a documented medical,
program, or regulatory term: Cardio Pulmonary, Cardiopulmonary Resuscitation,
Adult Protective, Long Term, Residential Care, Assisted Living, Elderly California.

Actors that must not be swapped: licensee, facility, staff, administrator, LLA /
licensing authority, Department, surveyor.
"""

from __future__ import annotations

import re
from datetime import date

# qa_gate.py check sites (59). status is ported, covered, or dropped.
# Dropped rows are only the old whole-summary length and sentence-count rules.
V6_CHECK_SITES: tuple[tuple[int, str, str], ...] = (
    (140, "ported", "header_date_allowed"),
    (141, "ported", "header_date_allowed"),
    (143, "ported", "header_date_allowed"),
    (152, "ported", "survey_date_as_written"),
    (154, "ported", "visit_type_as_written"),
    (155, "ported", "check_families"),
    (156, "ported", "check_assault"),
    (159, "ported", "latest_assessed_penalty"),
    (164, "ported", "latest_assessed_penalty"),
    (169, "ported", "check_one_to_one"),
    (172, "ported", "check_pronoun"),
    (175, "ported", "check_actor"),
    (181, "ported", "check_cause_of_death"),
    (184, "ported", "check_actor"),
    (189, "ported", "check_cause_of_death"),
    (193, "ported", "check_care_words"),
    (199, "covered", "description_problems digit/$ plus header penalty"),
    (208, "ported", "check_number_words"),
    (211, "ported", "check_type_class"),
    (213, "ported", "check_immediate_jeopardy"),
    (215, "ported", "check_corrected"),
    (223, "covered", "reject_false_clean_visit and _CLEAN"),
    (227, "ported", "check_outcome"),
    (228, "ported", "check_outcome"),
    (229, "ported", "check_outcome"),
    (234, "ported", "check_plural"),
    (236, "ported", "check_plural"),
    (239, "ported", "check_plural"),
    (245, "ported", "check_actor"),
    (250, "ported", "check_arrival"),
    (254, "ported", "check_number_words"),
    (256, "ported", "check_corrected"),
    (260, "ported", "untraced_words"),
    (262, "ported", "check_compliance"),
    (266, "covered", "_IDENT"),
    (276, "ported", "check_person_name"),
    (281, "ported", "check_person_name"),
    (286, "ported", "check_no_further"),
    (291, "ported", "untraced_words"),
    (297, "ported", "check_arrival"),
    (301, "ported", "check_plural_agents"),
    (303, "ported", "check_the_state"),
    (308, "ported", "check_number_words"),
    (309, "dropped", "whole-summary sentence cap; one description per finding instead"),
    (314, "dropped", "750-character cap; per-description end punctuation instead"),
    (315, "dropped", "250-character floor; per-description end punctuation instead"),
    (316, "dropped", "under-300 flag; per-description end punctuation instead"),
    (317, "dropped", "2-3 sentence rule; one description per finding instead"),
    (318, "ported", "check_markdown"),
    (320, "covered", "_EVAL"),
    (321, "covered", "_REPORT_SAYS"),
    (324, "covered", "_BANNED"),
    (325, "covered", "_stored_summary Title 22/CDSS"),
    (332, "ported", "check_inspector_name"),
    (333, "covered", "_complete_summary refusal"),
    (336, "ported", "untraced_words"),
    (345, "ported", "check_attributed_count"),
    (350, "ported", "check_deadline"),
    (355, "ported", "check_outcome"),
)

_STOP = set("""
a an the of to and or in on for with by at from as is are was were be been being
this that these those it its their his her they them he she we you your
not no nor but if then than so do did does done have has had
out up into over under about after before between during
its also only per via evidenced oclock
""".split())

_NUM = {
    "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6",
    "seven": "7", "eight": "8", "nine": "9", "ten": "10", "eleven": "11",
    "twelve": "12", "thirteen": "13", "fourteen": "14", "fifteen": "15",
    "sixteen": "16", "seventeen": "17", "eighteen": "18", "nineteen": "19",
    "twenty": "20", "thirty": "30", "forty": "40", "fifty": "50",
    "sixty": "60", "seventy": "70", "eighty": "80", "ninety": "90",
    "twice": "2",
}
_TENS = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
_UNIT_WORDS = frozenset({"degree", "degrees", "fahrenheit"})
_COUNT_WORDS = frozenset(_NUM) | {"all", "every", "none", "twice"}
_SYNONYM = {
    "became": "turned",
    "turned": "became",
    "timeframe": "time frame",
    "throughout": "all over",
    "near": "along",
    "present": "observed",
}
_IRREG = {"found": "find", "failed": "fail", "left": "leave", "kept": "keep", "met": "meet"}
_LEMMA = {
    "determine": "determine",
    "determined": "determine",
    "determining": "determine",
    "determination": "determine",
    "review": "review",
    "reviewed": "review",
    "reviewing": "review",
    "see": "see",
    "saw": "see",
    "seen": "see",
    "seeing": "see",
}
_EVIDENCE = re.compile(
    r"this (?:mn |minnesota |licensure )?requirement is not met as evidenced by:?|"
    r"this rule is not met as evidenced by:?",
    re.I,
)
_RULE_SENT = re.compile(
    r"\b(must|shall)\b|\bSubd\.|\bOAR\b|§|\bTitle 22\b|The facility must|The licensee must",
    re.I,
)
_PARTIAL = re.compile(
    r"\b(one|two|three|four|five|six|seven|eight|nine|ten|\d+)\s+(?:out\s+of|of)\s+"
    r"(one|two|three|four|five|six|seven|eight|nine|ten|\d+)\b",
    re.I,
)
_GENERIC = frozenset(
    """staff file files proof contain contained required have has had did not do the a of in
    failed fail licensee facility ensure ensured based observation interview record review
    practice resulted violation level scope issued isolated""".split()
)
_ACTORS = (
    ("licensee", ("licensee",)),
    ("facility", ("facility", "home")),
    ("staff", ("staff", "caregiver", "employee", "ulp")),
    ("administrator", ("administrator",)),
    ("lla", ("lla", "licensing authority")),
    ("department", ("department", "mdh")),
    ("surveyor", ("surveyor", "lpa", "licensor", "analyst")),
)


def v6_site_counts() -> dict[str, int]:
    counts = {"ported": 0, "covered": 0, "dropped": 0}
    for _line, status, _name in V6_CHECK_SITES:
        counts[status] += 1
    return counts


def stem(word: str) -> str:
    """"employee's", "employees", and "employee" share one stem.

    The possessive is stripped first. A plural that is just a final "s"
    (employees) is not an "es" plural (boxes).
    """
    w = word.lower()
    if w.endswith("'s"):
        w = w[:-2]
    elif w.endswith("'"):
        w = w[:-1]
    else:
        w = w.replace("'", "")
    if w in _LEMMA:
        return _LEMMA[w]
    if w in _IRREG:
        return _IRREG[w]
    # "employees" is employee + s. "boxes" is still an "es" plural.
    if w.endswith("ees") and len(w) >= 6:
        return w[:-1]
    for suf in ("ly", "ing", "ed", "es", "s"):
        if suf == "s" and w.endswith("ss"):
            continue
        if len(w) >= len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text or "")


def evidence_text(span: str) -> tuple[str, str]:
    """Return (evidence, how). Statute text before the evidence marker is dropped."""
    span = span or ""
    match = _EVIDENCE.search(span)
    if match:
        return span[match.end():], "after the not-met marker"
    kept = []
    for sentence in re.split(r"(?<=[.;])\s+", span):
        if sentence and not _RULE_SENT.search(sentence):
            kept.append(sentence)
    if kept and len(" ".join(kept)) < len(span):
        return " ".join(kept), "rule sentences removed; no not-met marker"
    return span, "whole span; no statute boundary"


def tag_span(narrative: str, tag: str, tags: list[str] | None = None) -> str | None:
    """Text from this tag to the next tag. Spaces and leading zeros still count.

    "Refer to: C 513" sits at the end of the finding, so that finding's lead-in
    is part of the span.
    """
    from _extractive_merge import tag_key, tag_pattern

    if not tag or not narrative:
        return None
    pat = tag_pattern(tag)
    if not pat:
        return None
    match = re.search(pat, narrative, re.I)
    if not match:
        return None
    wanted = tag_key(tag)
    end = len(narrative)
    for other in tags or []:
        if not other or tag_key(other) == wanted:
            continue
        opat = tag_pattern(other)
        if not opat:
            continue
        nxt = re.search(opat, narrative[match.end():], re.I)
        if nxt:
            end = min(end, match.end() + nxt.start())
    start = match.start()
    before = narrative[:start]
    if re.search(r"refer to:\s*$", before[-40:], re.I):
        lead = re.search(r"Based on [\s\S]{0,1500}$", before)
        if lead:
            start = lead.start()
    return narrative[start:end]


def _tokens(text: str) -> list[str]:
    return re.findall(r"[A-Za-z][A-Za-z'-]*", text or "")


def _span_index(span: str) -> tuple[set[str], str]:
    flat = re.sub(r"[^A-Za-z0-9\s]", " ", span or "").lower()
    flat = re.sub(r"\s+", " ", flat)
    stems: set[str] = set()
    for word in flat.split():
        if not word:
            continue
        stems.add(stem(word))
        # "LGBTQIA2S+" is one token in the span and two letter-runs in the description.
        for part in re.findall(r"[a-z]{3,}", word):
            stems.add(stem(part))
    for word, alt in _SYNONYM.items():
        if alt.replace(" ", "") in flat.replace(" ", "") or word in flat:
            stems.add(stem(word))
            stems.add(stem(alt.split()[-1]))
    return stems, flat.replace(" ", "")


def _token_value(word: str) -> int | None:
    """A spelled number, including a hyphenated tens-ones pair. Not 'hundred' alone."""
    w = word.lower().replace("'", "")
    if w == "twice":
        return None
    if w in _TENS:
        return _TENS[w]
    if w in _NUM and str(_NUM[w]).isdigit():
        return int(_NUM[w])
    if "-" in w:
        left, right = w.split("-", 1)
        if left in _TENS and right in _NUM and str(_NUM[right]).isdigit() and int(_NUM[right]) < 10:
            return _TENS[left] + int(_NUM[right])
    return None


def spelled_number_phrases(text: str) -> list[dict]:
    """'one hundred twenty degrees' is 120, not the words one and twenty.

    'one forty-four' is 1 and 44. It is not 144: that would need 'hundred'.
    'two thousand sixteen' is 2016, the same way.
    """
    tokens = list(re.finditer(r"[A-Za-z][A-Za-z'-]*", text or ""))
    phrases: list[dict] = []
    i = 0
    while i < len(tokens):
        if _token_value(tokens[i].group(0)) is None:
            i += 1
            continue
        current = 0
        total = 0
        words: list[str] = []
        j = i
        while j < len(tokens):
            raw = tokens[j].group(0)
            low = raw.lower().replace("'", "")
            if low == "hundred":
                current = (current or 1) * 100
                words.append(raw)
                j += 1
                continue
            if low == "thousand":
                total += (current or 1) * 1000
                current = 0
                words.append(raw)
                j += 1
                continue
            value = _token_value(raw)
            if value is None:
                break
            if current >= 100 and value < 100:
                current += value
                words.append(raw)
                j += 1
                continue
            if current == 0:
                current = value
                words.append(raw)
                j += 1
                nxt = tokens[j].group(0).lower().replace("'", "") if j < len(tokens) else ""
                if nxt in {"hundred", "thousand"}:
                    continue
                break
            break
        if not words:
            i += 1
            continue
        current += total
        units: list[str] = []
        k = j
        while k < len(tokens) and tokens[k].group(0).lower().replace("'", "") in _UNIT_WORDS:
            units.append(tokens[k].group(0))
            k += 1
        phrases.append({
            "value": current,
            "words": [word.lower().replace("'", "") for word in words],
            "units": [unit.lower().replace("'", "") for unit in units],
            "text": " ".join(words),
        })
        i = k if units else j
    return phrases


def _value_in_text(value: int, evidence: str) -> bool:
    return re.search(rf"(?<!\d){value}(?!\d)", evidence or "") is not None


def _temperature_in_text(value: int, evidence: str) -> bool:
    if re.search(rf"(?<!\d){value}\s*°?\s*F\b", evidence or "", re.I):
        return True
    if _value_in_text(value, evidence) and re.search(r"\bdegrees?\b|\bfahrenheit\b", evidence or "", re.I):
        return True
    return False


def _phrase_matched(phrase: dict, evidence: str) -> bool:
    if re.search(rf"\b{re.escape(phrase['text'])}\b", evidence or "", re.I):
        return True
    if not _value_in_text(phrase["value"], evidence):
        return False
    if phrase["units"] and not _temperature_in_text(phrase["value"], evidence):
        # The number is in the span. The unit word is a separate tracing question.
        return True
    return True


def untraced_words(description: str, evidence: str) -> list[str]:
    """Content words in the description that are not in this evidence."""
    stems, joined = _span_index(evidence)
    missing = []
    traced: set[str] = set()
    for phrase in spelled_number_phrases(description):
        if not _phrase_matched(phrase, evidence):
            continue
        traced.update(phrase["words"])
        if not phrase["units"] or _temperature_in_text(phrase["value"], evidence):
            traced.update(phrase["units"])
    for raw in _tokens(description):
        word = raw.lower().replace("'", "")
        if word in traced or word in _STOP or len(word) < 3:
            continue
        if word in _NUM and re.search(rf"\b{_NUM[word]}\b", evidence or ""):
            continue
        alt = _SYNONYM.get(word)
        if stem(word) in stems:
            continue
        parts = [part for part in word.split("-") if part]
        if len(parts) > 1 and all(stem(part) in stems for part in parts):
            continue
        if alt and (alt.replace(" ", "") in joined or stem(alt.split()[-1]) in stems):
            continue
        if word == "member" and "staff" in stems and re.search(r"\bstaff members?\b", description or "", re.I):
            continue
        if (
            word == "specified"
            and re.search(r"time ?frame", description or "", re.I)
            and re.search(r"required time ?frame", evidence or "", re.I)
        ):
            continue
        if word not in missing:
            missing.append(word)
    return missing


def _same_scope(description: str, quant: str) -> bool:
    """True when the description repeats this partial count (words or digits)."""
    parts = _PARTIAL.search(quant)
    if not parts:
        return False
    left, right = parts.group(1).lower(), parts.group(2).lower()
    if re.search(re.escape(parts.group(0)), description, re.I):
        return True
    # "one" written where the span has "1", and the other number too.
    def forms(n: str) -> str:
        if n.isdigit():
            word = next((k for k, v in _NUM.items() if v == n), n)
            return rf"(?:{n}|{word})"
        digit = _NUM.get(n, n)
        return rf"(?:{n}|{digit})"
    return re.search(
        rf"\b{forms(left)}\s+(?:out\s+of|of)\s+{forms(right)}\b",
        description,
        re.I,
    ) is not None


def quantifier_problem(description: str, evidence: str) -> str | None:
    """A partial '1 of 6' cannot become an unscoped plural. all/none/every must be in the span."""
    low = (description or "").lower()
    ev = evidence or ""
    for word in ("all", "every", "none", "twice"):
        if re.search(rf"\b{word}\b", low) and not re.search(rf"\b{word}\b", ev, re.I):
            # "none of them" is fine when the span says "none of them".
            return f"quantifier '{word}' is not in this finding"
    for match in _PARTIAL.finditer(ev):
        left, right = match.group(1).lower(), match.group(2).lower()
        left_n = int(_NUM.get(left, left)) if (_NUM.get(left, left)).isdigit() else None
        right_n = int(_NUM.get(right, right)) if (_NUM.get(right, right)).isdigit() else None
        if left_n is not None and right_n is not None and left_n == right_n:
            continue  # six out of six is the whole set
        topic = ev[match.end(): match.end() + 90]
        nouns = [
            w.lower() for w in _tokens(topic)
            if w.lower() not in _GENERIC and w.lower() not in _STOP and len(w) >= 3
        ]
        if not nouns:
            continue
        # The counted group is the first noun ("residents", "proof"). A clause
        # quoted after "stating that" can mention that group without widening it.
        main = re.split(r"\bstating that\b", low, maxsplit=1)[0]
        if not re.search(rf"\b{re.escape(nouns[0])}\b", main):
            continue
        topic_words = set(nouns)
        desc_words = {w.lower() for w in _tokens(main)}
        if not topic_words & desc_words:
            continue
        if _same_scope(description, match.group(0)):
            continue
        # A singular "one file" restates a numerator of one.
        if left_n == 1 and re.search(r"\b(one|a single)\b", low):
            continue
        return f"quantifier scope '{match.group(0)}' is wider in the description"


def check_actor(description: str, evidence: str) -> str | None:
    """The named actor has to be the one in this finding. Licensee is not the licensing authority."""
    low = (description or "").lower()
    ev = (evidence or "").lower()
    for name, forms in _ACTORS:
        if not re.search(rf"\b{name}\b", low):
            continue
        if any(re.search(rf"\b{re.escape(form)}\b", ev) for form in forms):
            continue
        # Licensee in the description while the evidence only names LLA / the Department.
        if name == "licensee" and re.search(r"\blla\b|licensing authority", ev):
            return "actor is the licensee in the description and the licensing authority in the finding"
        if name == "lla" and re.search(r"\blicensee\b", ev) and not re.search(r"\blla\b", ev):
            return "actor is the licensing authority in the description and the licensee in the finding"
        return f"actor '{name}' is not in this finding"
    # "reviewed by the licensee" when the finding says "reviewed by LLA".
    if re.search(r"reviewed by the licensee", low) and re.search(r"reviewed by (the )?lla\b", ev):
        if not re.search(r"reviewed by the licensee", ev):
            return "actor is the licensee in the description and the licensing authority in the finding"
    return None


def check_deadline(description: str, evidence: str, inspection_date: str | None) -> str | None:
    """'failed to submit by the deadline' when the due date is still after the visit."""
    if not re.search(r"failed to submit|by the (specified )?deadline|above the regulatory limit|when questioned", description or "", re.I):
        return None
    if re.search(r"above the regulatory limit", description or "", re.I) and not re.search(
        r"regulatory limit|above the", evidence or "", re.I
    ):
        return "invented qualifier 'above the regulatory limit'"
    if re.search(r"when questioned", description or "", re.I) and not re.search(
        r"when questioned", evidence or "", re.I
    ):
        return "invented qualifier 'when questioned'"
    if not re.search(r"failed to submit|by the (specified )?deadline", description or "", re.I):
        return None
    if re.search(r"failed to submit", evidence or "", re.I):
        return None
    visit = _parse_iso(inspection_date)
    dues = _dates_in(evidence or "")
    if visit and any(due > visit for due in dues):
        return "failed to submit, but the due date in the finding is after the visit"
    if not re.search(r"failed to submit|deadline", evidence or "", re.I):
        return "failed to submit is not in this finding"
    return None


def check_number_words(description: str, evidence: str) -> str | None:
    """A spelled number holds only when that number is not in the span.

    'one hundred twenty' is one number, 120. Its pieces are not checked again
    as 'one' and 'twenty'. A number that is not in the span still holds.
    """
    ev = evidence or ""
    consumed: set[str] = set()
    for phrase in spelled_number_phrases(description):
        if not _phrase_matched(phrase, ev):
            return f"count word '{phrase['text']}' is not in this finding"
        consumed.update(phrase["words"])
    for word in _tokens(description):
        low = word.lower()
        if low in consumed or low not in _COUNT_WORDS:
            continue
        if re.search(rf"\b{low}\b", ev, re.I):
            continue
        digit = _NUM.get(low)
        if digit and re.search(rf"\b{digit}\b", ev):
            continue
        return f"count word '{low}' is not in this finding"
    return None


def check_families(description: str, source: str) -> str | None:
    if re.search(r"\bfamil", description or "", re.I) and not re.search(r"\bfamil", source or "", re.I):
        return "families is not in the source"
    return None


def check_assault(description: str, source: str) -> str | None:
    if re.search(r"\b(attempted|alleged) (sexual )?assault", description or "", re.I) and not re.search(
        r"attempted (sexual )?assault", source or "", re.I
    ):
        return "attempted assault is not in the source"
    return None


def check_one_to_one(description: str, evidence: str) -> str | None:
    if not re.search(r"one-to-one|one to one|one-on-one", description or "", re.I):
        return None
    if re.search(r"1:1|one-to-one", evidence or "", re.I) and re.search(r"smok", evidence or "", re.I):
        if not re.search(r"smok", description or "", re.I):
            return "one-to-one supervision in the finding is only while smoking"
    return None


def check_pronoun(description: str, source: str) -> str | None:
    if re.search(r"\b(he|she|his|him|her|hers)\b", description or "", re.I) and not re.search(
        r"\b(he|she|his|him|her|hers)\b", source or "", re.I
    ):
        return "gendered pronoun is not in the source"
    return None


def check_cause_of_death(description: str, evidence: str) -> str | None:
    said = re.search(r"cause of death[^.]{0,160}", evidence or "", re.I)
    claim = re.search(r"\b(died|passed away|cause of death)\b[^.]{0,80}", description or "", re.I)
    if not claim or not said:
        return None
    for word in _tokens(claim.group(0)):
        if word.lower() in _STOP or len(word) < 4:
            continue
        if word.lower() not in said.group(0).lower():
            return f"cause of death term '{word}' is not in the finding"
    return None


def check_care_words(description: str, source: str, inspection_type: str | None) -> str | None:
    for phrase in ("dementia care", "memory care", "routine"):
        if re.search(rf"\b{phrase}\b", description or "", re.I) and phrase not in (source or "").lower():
            if phrase == "routine" and (inspection_type or "") == "routine":
                continue
            return f"'{phrase}' is not in the source"
    return None


def check_type_class(description: str, defs: list[dict] | None) -> str | None:
    if not defs:
        return None
    classes = {(d.get("class") or "").lower() for d in defs}
    for match in re.finditer(r"\btype ([ab])\b", description or "", re.I):
        if f"type {match.group(1).lower()}" not in classes:
            return f"Type {match.group(1).upper()} is not in the deficiency rows"
    return None


def check_immediate_jeopardy(description: str, source: str, defs: list[dict] | None) -> str | None:
    if not re.search(r"immediate jeopardy", description or "", re.I):
        return None
    if re.search(r"immediate jeopardy", source or "", re.I):
        return None
    if defs and any(d.get("ij") for d in defs):
        return None
    return "immediate jeopardy is not in the source"


def check_corrected(description: str, source: str) -> str | None:
    if re.search(r"\ball\b[^.]{0,40}\bcorrected\b", description or "", re.I) and not re.search(
        r"\ball\b[^.]{0,40}\bcorrected\b", source or "", re.I
    ):
        return "all corrected is not in the source"
    if re.search(r"\b(was|were|has been|have been) corrected\b", description or "", re.I) and not re.search(
        r"correct", source or "", re.I
    ):
        return "corrected is not in the source"
    return None


def check_outcome(description: str, header: str, outcome: str | None, source: str) -> str | None:
    """Complaint outcome words have to match the row, and only if the source says them."""
    text = f"{header} {description}".lower()
    oc = (outcome or "").lower()
    src = (source or "").lower()
    if oc == "substantiated" and re.search(r"\b(unsubstantiated|not substantiated)\b", text) and "unsubstantiated" not in src:
        return "summary says unsubstantiated but the outcome is substantiated"
    if oc == "unsubstantiated" and re.search(r"(?<!un)substantiated", text) and "not substantiated" not in text:
        return "summary says substantiated but the outcome is unsubstantiated"
    if oc == "unsubstantiated" and re.search(r"\bcited\b", text):
        return "cited on an unsubstantiated complaint"
    return None


def check_plural(description: str, evidence: str) -> str | None:
    if re.search(r"\b(one|a single)\s+\w+s\b", description or "", re.I):
        # "one staff" is fine; "one files" is not.
        if re.search(r"\b(one|a single)\s+[a-z]+s\b", description or "", re.I) and re.search(
            r"\b(one|a single)\s+(files|records|residents|citations)\b", description or "", re.I
        ):
            return "singular count with a plural noun"
    return None


def check_compliance(description: str, source: str) -> str | None:
    if re.search(r"not in substantial compliance", description or "", re.I) and not re.search(
        r"not in substantial compliance", source or "", re.I
    ):
        return "not in substantial compliance is not in the source"
    return None


def check_markdown(description: str) -> str | None:
    if re.search(r"(?m)^\s*(#|[-*•]\s)", description or ""):
        return "markdown in the description"
    return None


_NOT_A_NAME = frozenset(
    "operator licensee director administrator surveyor department resident staff caregiver "
    "licensor analyst facility january february march april may june july august september "
    "october november december recordkeeping emergency certification plan the rule".split()
)
# Both words must be on this list. A real first-and-last name is not.
_NAME_OK = frozenset(
    "cardio pulmonary cardiopulmonary resuscitation adult protective long term "
    "residential care elderly california assisted living first aid".split()
)


def check_person_name(description: str, source: str, facility: str | None) -> str | None:
    """Two consecutive capitalized words that are not a role, a term, or the facility name."""
    fac = set(re.findall(r"[a-z']+", (facility or "").lower()))
    scanned = _OFFICIAL_NAME.sub(" ", description or "")
    for sentence in _split_sentences(scanned) or [scanned]:
        sentence = sentence.strip()
        for match in re.finditer(r"\b([A-Z][a-z]{2,})\s+([A-Z][a-z]{2,})\b", sentence):
            if _allowed_name_pair(sentence, match):
                continue
            first, second = match.group(1), match.group(2)
            if first.lower() in _NOT_A_NAME or second.lower() in _NOT_A_NAME:
                continue
            if first.lower() in _NAME_OK and second.lower() in _NAME_OK:
                continue
            if first.lower() in fac or second.lower() in fac:
                continue
            # The report's own words, in either case. "Residency Agreement" is a
            # document. An inspector's name is still caught by check_inspector_name.
            if re.search(rf"\b{first.lower()}\b", source or "", re.I) or re.search(
                rf"\b{second.lower()}\b", source or "", re.I
            ):
                continue
            return f"possible person name '{first} {second}'"
    return None


def check_inspector_name(description: str, source: str, facility: str | None) -> str | None:
    fac = (facility or "").lower()
    for match in re.finditer(
        r"(?:Licensing Program Analyst \(LPA\)|LPA|Evaluator|Investigator|Surveyor)\s+([A-Z][a-z]+)",
        source or "",
    ):
        name = match.group(1)
        if len(name) > 3 and re.search(rf"\b{name}\b", description or "") and name.lower() not in fac:
            return f"inspector name '{name}'"
    return None


def check_no_further(description: str, source: str) -> str | None:
    if re.search(r"no further (?:action|actions|enforcement)", description or "", re.I) and not re.search(
        r"no further (?:action|actions|enforcement)", source or "", re.I
    ):
        return "no further action is not in the source"
    return None


def check_plural_agents(description: str, source: str) -> str | None:
    for plural, single in (("inspectors", "inspector"), ("surveyors", "surveyor"), ("analysts", "analyst")):
        if re.search(rf"\b{plural}\b", description or "", re.I) and not re.search(rf"\b{plural}\b", source or "", re.I):
            return f"'{plural}' is not in the source; the report uses one {single}"
    return None


def check_the_state(description: str, source: str) -> str | None:
    if re.search(r"\bthe state\b", description or "", re.I) and not re.search(r"\bthe state\b", source or "", re.I):
        if re.search(r"\bthe department\b", source or "", re.I):
            return "the state is not the Department's wording"
    return None


def check_arrival(description: str, evidence: str) -> str | None:
    match = re.search(r"\b(on|upon) (arrival|admission)\b", description or "", re.I)
    if not match:
        return None
    if not re.search(r"\b(on|upon) (arrival|admission)\b", evidence or "", re.I):
        return "arrival wording is not in this finding"
    return None


def check_attributed_count(description: str, evidence: str) -> str | None:
    """A count that the finding gives only inside someone's statement must stay attributed."""
    if re.search(r"\b(said|stated|told|reported)\b", description or "", re.I):
        return None
    for sent in re.split(r"(?<=[.;])\s+", evidence or ""):
        if not re.search(r"\b(said|stated|told|reported)\b", sent, re.I):
            continue
        for word in _COUNT_WORDS:
            if re.search(rf"\b{word}\b", sent, re.I) and re.search(rf"\b{word}\b", description or "", re.I):
                if not re.search(rf"\b{word}\b", evidence or "", re.I) or re.search(
                    rf"\b{word}\b", sent, re.I
                ):
                    # Only flag when the word does not also appear outside statements.
                    outside = evidence or ""
                    for spoken in re.findall(r"[^.]*\b(said|stated|told|reported)\b[^.]*\.", evidence or "", re.I):
                        outside = outside.replace(spoken, " ")
                    if not re.search(rf"\b{word}\b", outside, re.I):
                        return f"count word '{word}' is only in someone's statement"
    return None


def end_punctuation_problem(description: str) -> str | None:
    """Each description ends with a stop, so the next finding cannot run on from it."""
    text = (description or "").strip()
    if not text.endswith((".", "!", "?")):
        return "description does not end with punctuation and would run into the next finding"
    return None


def _parse_iso(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _dates_in(text: str) -> list[date]:
    found = []
    for match in re.finditer(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b", text or ""):
        month, day, year = int(match.group(1)), int(match.group(2)), int(match.group(3))
        if year < 100:
            year += 2000
        try:
            found.append(date(year, month, day))
        except ValueError:
            continue
    return found


def header_date_allowed(written: str | None, inspection_date: str | None) -> bool:
    """A header date must be the inspection row's date. A different report date is omitted.

    A copied range is kept when the row's date is one of the dates in that range.
    """
    if not written or not inspection_date:
        return True
    row = _parse_iso(inspection_date)
    if row is None:
        return True
    months = {
        "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
        "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
    }
    stated: list[date] = []
    for match in re.finditer(
        r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s+(\d{4})",
        written,
    ):
        try:
            stated.append(date(int(match.group(3)), months[match.group(1).lower()], int(match.group(2))))
        except ValueError:
            return False
    if not stated:
        return True
    return row in stated


def mn_evidence(source: str, tag: str | None) -> str | None:
    """The MN parser's finding narrative: text after 'not met as evidenced by', statute excluded."""
    from _extractive_merge import tag_key
    import mn_defs

    code = tag_key(tag)
    if not code or not re.fullmatch(r"\d{3,5}", code):
        return None
    for rec in mn_defs.parse(source or ""):
        if tag_key(rec.get("code")) == code and rec.get("inspector_narrative"):
            return rec["inspector_narrative"]
    return None


def deficiency_rows(defs: list[dict] | None) -> tuple[list[dict], list[dict]]:
    """Deficiency rows, including a row whose code is blank. MN-SUBST is separate."""
    rows: list[dict] = []
    subst: list[dict] = []
    for item in defs or []:
        code = item.get("code")
        text = "" if code is None else str(code).strip()
        compact = re.sub(r"[\s\-]", "", text).upper()
        if compact in {"MNSUBST", "MNSUBSTANT"}:
            subst.append(item)
            continue
        rows.append(item)
    return rows, subst


def split_substantiation(defs: list[dict] | None) -> tuple[list[str], list[dict]]:
    """MN-SUBST rows are not deficiency tags. They are returned separately."""
    tags: list[str] = []
    subst: list[dict] = []
    for item in defs or []:
        code = str(item.get("code") or "").strip()
        if not code or code.lower() == "none":
            continue
        if code.upper().replace(" ", "") in {"MN-SUBST", "MNSUBST"}:
            subst.append(item)
            continue
        tags.append(code)
    return tags, subst


def _content_grams(text: str, size: int) -> set[tuple[str, ...]]:
    words = [word.lower() for word in re.findall(r"[A-Za-z][A-Za-z'-]*", text or "")]
    return {tuple(words[i:i + size]) for i in range(max(0, len(words) - size + 1))}


_RULE_DUTY = re.compile(r"\b(must|shall)\b|\bSubd\.|§|\bThe licensee of\b", re.I)
_OBSERVED = re.compile(
    r"\b(failed to|was observed|were observed|were found|was found|measured|"
    r"it was determined|citation is|cited for)\b",
    re.I,
)


def _duty_sentence(sentence: str) -> bool:
    """A statute or rule duty, not a finding that happens to name Title 22."""
    if not sentence or not _RULE_DUTY.search(sentence):
        return False
    if _OBSERVED.search(sentence) or _label_discard(sentence):
        return False
    return True


def rule_as_finding(description: str, evidence: str, source: str) -> str | None:
    """Rule or statute text presented as something the visit observed.

    A near-copy of a contract or agreement clause the span attributes is that
    clause, not the regulation. It is not this hold.

    A 5-word run that is in a must/shall duty and not in the observation is the
    rule, not the finding. A finding that quotes Title 22 is not that duty.
    The reason names a word from that run so a statute leak such as
    'ombudsman' is visible.
    """
    def _split(text: str) -> list[str]:
        return [sentence for sentence in re.split(r"(?<=[.;])\s+", text or "") if sentence.strip()]

    described = [sentence for sentence in _split(description) if sentence.strip()]
    if described and all(_quoted_contract(sentence, evidence) for sentence in described):
        return None
    # The facility's fire or evacuation plan "lacked" something is what was
    # observed. The rule's own "must" wording, without that observation, still holds.
    if described and all(_fire_plan_lacked(sentence) for sentence in described):
        return None
    observation = " ".join(sentence for sentence in _split(evidence) if not _duty_sentence(sentence))
    rule_bits: list[str] = []
    for blob in (evidence or "", source or ""):
        for sentence in _split(blob):
            if _duty_sentence(sentence):
                rule_bits.append(sentence)
    rule_text = " ".join(rule_bits)
    duty_four = _content_grams(rule_text, 4)
    observed = _content_grams(observation, 4) - duty_four
    # A separate sentence that states what was observed is the finding. Quoting
    # the rule in front of that sentence is not a hold. One sentence that uses
    # the rule's subject ("the licensee of a memory care community") in place of
    # the observation is a hold, even if it also borrows a few finding words.
    for sentence in _split(description):
        grams = _content_grams(sentence, 4)
        if (grams & observed) and not (grams & duty_four):
            return None
    overlap = _content_grams(description, 5) & _content_grams(" ".join(rule_bits), 5)
    overlap -= _content_grams(observation, 5)
    if len(overlap) < 2:
        return None
    named: list[str] = []
    for gram in sorted(overlap):
        for word in gram:
            if word in _STOP or len(word) < 5 or word in named:
                continue
            named.append(word)
    if named:
        return "rule text presented as a finding: " + ", ".join(named)
    return "rule text presented as a finding"


_FINDING_ACT = re.compile(
    r"\b(failed to|did not|was observed|were observed|staff stated|record review|"
    r"based on observation|based on interview|it was determined|were found|was found)\b",
    re.I,
)
_RULE_OPEN = re.compile(r"^(?:section\s+\d{4,}\b|\([A-Za-z0-9]{1,3}\))", re.I)
_MODAL_RULE = re.compile(
    r"\b(?:shall|must|have the right|is required to|may not)\b",
    re.I,
)
_REG_SUBJECT = re.compile(r"\b(?:87202|87203|87303|87411)\b|\bOAR\s*411-", re.I)
_STATUTE_MARK = re.compile(
    r"^(?:section\s+\d{4,}\b|\([A-Za-z0-9]{1,3}\))|"
    r"\b(?:87202|87203|87303|87411)\b|\bOAR\s*411-|"
    r"\bmay not\b|\bhave the right\b",
    re.I,
)
_TAG_DUMP = re.compile(r"Severity Level|Scope:|Visits:", re.I)
_TAG_CODE = re.compile(r"\b[A-Z]{1,3}\d{4}\b")
_OR_TAG = re.compile(r"(?<![A-Za-z0-9])([A-Z]\d{4})(?!\d)")


def is_regulation_text(text: str) -> bool:
    """A finding that is the rule, not what the visit observed.

    A subsection marker, a Section number, a duty (shall, must, may not, have
    the right, is required to), or a regulation number used as the subject. A
    sentence that says what happened (failed to, did not, was observed, staff
    stated, record review) is the finding.
    """
    cleaned = re.sub(r"\s+", " ", text or "").strip()
    if not cleaned:
        return False
    sentences = [part.strip() for part in re.split(r"(?<=[.;])\s+", cleaned) if part.strip()]
    if not sentences:
        return False
    if any(_FINDING_ACT.search(sentence) for sentence in sentences):
        return False
    rule_sentences = 0
    other = 0
    for sentence in sentences:
        if (
            _RULE_OPEN.match(sentence)
            or _MODAL_RULE.search(sentence)
            or _REG_SUBJECT.search(sentence)
        ):
            rule_sentences += 1
        else:
            other += 1
    # A quote of the rule followed by the observation is not "mainly" the rule.
    return rule_sentences > other


def _word_tokens(text: str) -> list[str]:
    flat = (text or "").replace("\u2019", "'").replace("\u2018", "'")
    return re.findall(r"[a-z0-9']+", re.sub(r"\s+", " ", flat).lower())


def near_copy(sentence: str, evidence: str) -> bool:
    """True when the sentence is a near-verbatim copy of one sentence in the span.

    Tokens are compared in order against a single sentence. At least 80 percent
    of the sentence's tokens have to occur, in that order, in that one sentence.
    """
    wanted = _word_tokens(re.sub(r"[.!?]+$", "", sentence or ""))
    if not wanted:
        return False
    if " ".join(wanted) in " ".join(_word_tokens(evidence)):
        return True

    def _covered(span_tokens: list[str]) -> float:
        cursor = 0
        got = 0
        for token in wanted:
            while cursor < len(span_tokens) and span_tokens[cursor] != token:
                cursor += 1
            if cursor < len(span_tokens):
                got += 1
                cursor += 1
        return got / len(wanted)

    for part in re.split(r"(?<=[.!?])\s+", evidence or ""):
        if _covered(_word_tokens(part)) >= 0.8:
            return True
    return False


def regulation_as_finding(
    description: str,
    state_code: str,
    evidence: str = "",
) -> str | None:
    """Rule text presented as the finding, in every state.

    A statute marker still holds when the sentence is copied from the report.
    A duty sentence that is a near copy of the finding itself is the inspector's
    wording, so it is kept.
    """
    del state_code  # the check is the same in every state
    if not is_regulation_text(description):
        return None
    if _STATUTE_MARK.search(description or ""):
        return "rule text presented as a finding"
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", description or "") if part.strip()]
    if evidence and sentences and all(
        not _MODAL_RULE.search(sentence) or near_copy(sentence, evidence)
        for sentence in sentences
    ):
        return None
    return "rule text presented as a finding"


def tag_dump_problem(text: str) -> str | None:
    """A severity block, a bare tag list, or a line that is mostly codes."""
    raw = text or ""
    if _TAG_DUMP.search(raw):
        return "tag or metadata dump"
    tags = _TAG_CODE.findall(raw)
    prose = [
        word for word in re.findall(r"\b[A-Za-z]{4,}\b", raw)
        if not _TAG_CODE.fullmatch(word)
    ]
    if tags and len(prose) < 3 and (len(tags) >= 2 or not prose):
        return "tag or metadata dump"
    tokens = re.findall(r"\S+", raw)
    if not tokens:
        return None
    non_prose = 0
    for token in tokens:
        if re.search(r"\d", token) or re.fullmatch(r"[^A-Za-z0-9]+", token):
            non_prose += 1
    if non_prose / len(tokens) > 0.4:
        return "tag or metadata dump"
    return None


def or_placeholder_tag(tag: str) -> bool:
    """An Oregon tag that is not a finding: a 0000 comment or a 9999 state-rule header."""
    return re.fullmatch(r"[A-Z](?:0000|9999)", (tag or "").strip()) is not None


def _or_tags(source: str) -> list[str]:
    seen: list[str] = []
    for match in _OR_TAG.finditer(source or ""):
        tag = match.group(1)
        if tag not in seen:
            seen.append(tag)
    return seen


def or_real_tags(source: str) -> list[str]:
    """Oregon finding tags printed in the report, in order. Headers are left out."""
    return [tag for tag in _or_tags(source) if not or_placeholder_tag(tag)]


def or_real_tag_count(source: str) -> int | None:
    """Oregon tags printed in the report, skipping placeholders and state-rule headers.

    C0000, F0000, M0000, and any other letter-plus-0000 tag is not a finding.
    M9999 and any other letter-plus-9999 tag is the state-rule header, not a finding.
    None means the report does not print that tag list, so there is nothing to
    compare with the database count. A report that prints only placeholders
    returns 0.
    """
    tags = _or_tags(source)
    if not tags:
        return None
    return sum(1 for tag in tags if not or_placeholder_tag(tag))


def or_state_rule_header_counted(source: str, deficiency_count: int) -> bool:
    """True when the stored count includes an [A-Z]9999 header as if it were a finding.

    The header is not rewritten to one fewer. The row is held so the count can
    be fixed in the data. A stored count that already excludes the header is
    not this case.
    """
    tags = _or_tags(source)
    headers = [tag for tag in tags if re.fullmatch(r"[A-Z]9999", tag)]
    if not headers:
        return False
    real = [tag for tag in tags if not or_placeholder_tag(tag)]
    try:
        stored = int(deficiency_count or 0)
    except (TypeError, ValueError):
        return False
    return stored == len(real) + len(headers)


def directive_problem(description: str, evidence: str) -> str | None:
    """A directive the finding does not contain, such as 'must correct'."""
    if re.search(r"\bmust correct\b", description or "", re.I) and not re.search(
        r"\bmust correct\b", evidence or "", re.I
    ):
        return "unsourced directive"
    return None


_PAGE_CHROME = (
    "minnesota department of health",
    "state correction orders",
    "state form",
    "printed:",
    "event id",
    "if continuation sheet",
)
_DESC_CHROME = (
    "no plan of correction (poc) required",
    "state form",
    "event id",
    "printed:",
    "continuation sheet",
    "state correction orders",
)
_NORMATIVE = re.compile(
    r"\bis required to\b|\bmust\b|\bshall\b|\bneeds to\b|\bshould\b|\bhas to ensure\b",
    re.I,
)
_NORM_WORDS = {"must", "shall", "should", "need", "needs", "required", "require"}
_POLICY_QUOTE = re.compile(
    r"\b(?:facility|licensee)(?:'s|’s)\s+policy\s+(?:indicated|stated|states|says|required|requires)\b",
    re.I,
)
_WITHDRAWN = re.compile(
    r"\bdeficiency removed\b|\bdeleted\b|\bwithdrawn\b|\brescinded\b|"
    r"\bno longer cited\b|\bstruck\b",
    re.I,
)
_ADVISORY_HEAD = re.compile(
    r"(?:^|\n|(?<=[.!?])\s+)"
    r"(?:technical assistance|\bTA\b|\bconsultation\b|\brecommendation\b|\badvisory\b|"
    r"(?<!initial )comments)\s*:",
    re.I,
)
_NEXT_FINDING = re.compile(
    r"\n\s*\d{3,5}\b|\bnot met as evidenced\b",
    re.I,
)
_INSTRUCTION = re.compile(
    r"\bmust be locked away\b|\bplease submit\b|\bensure that\b|\bplan of correction due\b",
    re.I,
)
_INSTRUCTION_SUBJECT = re.compile(
    r"\b(?:the|a|an|this|that|licensee|facility|staff|resident|surveyor|it|they)\b",
    re.I,
)
_FINITE = re.compile(r"\b(?:was|were|is|are|been|be|failed|did|had|has|have)\b", re.I)
_OUTCOME_WORDS = (
    "hospital",
    "discharged",
    "injury",
    "death",
    "abuse",
    "neglect",
    "mold",
    "fire",
    "fall",
)
_OUTCOME_PHRASES = ("over a year",)
# The outcome word is the name of a thing, not a claim that it happened.
_OUTCOME_COMPOUND = re.compile(
    r"\bfire\s+doors?\b"
    r"|\bfire\s+extinguishers?\b"
    r"|\bfire\s+safety\s+plan\b"
    r"|\bfall\s+prevention\b"
    r"|\bfall\s+below\b"
    r"|\bhospital\s+bed\s+rails?\b"
    r"|\bliability\s+for\s+damage\s+or\s+injury\b"
    r"|\bdischarged\s+resident(?:'s|’s)\s+record\b"
    r"|\bminnesota\s+adult\s+abuse\s+reporting\s+center\b"
    r"|\badult\s+abuse\s+reporting\s+center\b",
    re.I,
)
_LABEL_DISCARD = re.compile(
    r"\b(?:labeled|labelled|labels?|policy)\b[^.]{0,80}\bmust be discarded\b",
    re.I,
)
_FIRE_PLAN = re.compile(
    r"\b(?:fire(?:\s+safety)?(?:\s+and)?\s+)?evacuation\s+plan\b"
    r"|\bfire(?:\s+safety)?(?:\s+and\s+evacuation)?\s+plan\b",
    re.I,
)
# An agency, a drug, a product, a program, or a record title. Not a person.
# Longer phrases come first so "Uniform Disclosure Statement" is not left as
# "Statement" after the shorter phrase is removed.
_OFFICIAL_NAME = re.compile(
    r"\bCenters for Disease Control and Prevention\b"
    r"|\bMinnesota Adult Abuse Reporting Center\b"
    r"|\bAdult Abuse Reporting Center\b"
    r"|\bMinnesota Department of Health\b"
    r"|\bDepartment of Human Services\b"
    r"|\bOffice of Health Facility Complaints\b"
    r"|\bOmbudsman for Long-Term Care\b"
    r"|\bNational Healthcare Safety Network\b"
    r"|\bProviding Inclusive Care\b"
    r"|\bDirector of Record(?:\s+findings)?\b"
    r"|\bUniform Disclosure Statement\b"
    r"|\bUniform Disclosure\b"
    r"|\bPolyethylene Glycol\b"
    r"|\bBisacodyl Suppository\b"
    r"|\bRefresh Tears\b"
    r"|\bThick-It\b"
    r"|\bSystane\b"
    r"|\bTylenol\b"
    r"|\bMiralax\b"
    r"|\bSenokot\b"
    r"|\bColace\b"
    r"|\bEnsure\b"
    r"|\bBoost\b"
    r"|\bDepends\b"
    r"|\bAtivan\b"
    r"|\bSeroquel\b"
    r"|\bEliquis\b"
    r"|\bCDC\b",
    re.I,
)


def _label_discard(sentence: str) -> bool:
    """A date mark the facility printed, such as 'labeled must be discarded after 28 days'."""
    return _LABEL_DISCARD.search(sentence or "") is not None


def _fire_plan_lacked(sentence: str) -> bool:
    """The fire or evacuation plan was missing something. That is the observation."""
    text = sentence or ""
    return _FIRE_PLAN.search(text) is not None and re.search(r"\blacked\b", text, re.I) is not None


def _norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip().lower()


_POC_PHRASES = (
    "no plan of correction is required",
    "no plan of correction (poc) required",
)
_DANGLING_COLUMN = re.compile(r"reviewed\s*\(\s*r1\s*\)|\btag\.", re.I)
_DUTY_MODAL = re.compile(
    r"\b(?:must|shall)\b|\bshould(?:\s+have)?\b|"
    r"\b(?:is|are)\s+required\s+to\b|\bneeds?\s+to\b|\bhas\s+to\b",
    re.I,
)
_CONTRACT_ATTR = re.compile(
    r"\bthe\s+(?:contract|agreement)\s+"
    r"(?:stated|indicated|states|indicates|says|said)\b",
    re.I,
)
_POLICY_ATTR = re.compile(
    r"\b(?:facility|licensee)(?:'s|’s)\s+policy\s+(?:indicated|stated|states|says|required|requires)\b"
    r"|\baccording\s+to\s+(?:the\s+)?(?:(?:facility|licensee)(?:'s|’s)\s+)?policy\b",
    re.I,
)


def column_fragment(sentence: str) -> bool:
    """A sentence with a plan-of-correction line or a dangling column word woven in."""
    flat = _norm_ws(sentence)
    if not flat:
        return False
    if any(phrase in flat for phrase in _POC_PHRASES):
        return True
    if "plan of correction" in flat and re.search(r"\btag\b", flat):
        return True
    for match in _DANGLING_COLUMN.finditer(flat):
        if match.start() > 0:
            return True
    return False


def _contiguous_copy(sentence: str, evidence: str) -> bool:
    probe = re.sub(r"[.!?]+$", "", _norm_ws(sentence)).strip()
    return bool(probe) and probe in _norm_ws(evidence)


def fallback_problem(sentence: str, span: str) -> str | None:
    """A regulator sentence that is column bleed, or not copied from this finding.

    Page-chrome tokens count when they sit mid-sentence. A plan-of-correction
    line or a dangling column word holds the sentence even when it was copied.
    The sentence, aside from a period added at the end, has to be a contiguous
    run of the finding's span.
    """
    flat = _norm_ws(sentence)
    if not flat:
        return None
    if column_fragment(sentence):
        return "garbled column text"
    for token in _PAGE_CHROME:
        idx = flat.find(token)
        if idx > 0:
            return "garbled column text"
    probe = re.sub(r"[.!?]+$", "", flat).strip()
    if probe and probe not in _norm_ws(span):
        return "fallback is not in the finding"
    return None


_SUMMARY_BOILER = (
    (re.compile(r"this rule is not met as evidenced by", re.I), "not met as evidenced by"),
    (re.compile(r"is not met as evidenced by", re.I), "not met as evidenced by"),
    (re.compile(r"corrected\s+N/A", re.I), "corrected N/A"),
    (re.compile(r"plan of correction", re.I), "plan of correction"),
)
_RULE_NUMBER = re.compile(
    r"\b\d{2,4}[A-Z]?\.\d{2,4}\b|\b[A-Z]{1,4}\d{2,4}\.\d{2,4}\b",
    re.I,
)


def summary_boilerplate(text: str) -> str | None:
    """Form text that is not a finding, wherever it sits in the summary.

    'This Rule is not met as evidenced by', 'corrected N/A', a plan of
    correction line, and a sentence that is mostly rule numbers all hold.
    A Minnesota finding that says 'not met as evidenced by' without 'is'
    is the observation and is not this hold.
    """
    flat = text or ""
    for pattern, reason in _SUMMARY_BOILER:
        if pattern.search(flat):
            return reason
    # Decimals are not sentence ends. A short stretch with two rule numbers
    # and almost no words is a rule-number dump.
    for match in _RULE_NUMBER.finditer(flat):
        window = flat[match.start(): match.start() + 80]
        if len(_RULE_NUMBER.findall(window)) < 2:
            continue
        prose = re.findall(r"\b[A-Za-z]{4,}\b", window)
        if len(prose) < 4:
            return "rule-number dump"
    return None


def _bare_sentence(text: str) -> str:
    return re.sub(r"[.!?]+$", "", _norm_ws(text)).strip()


def _observed_clause(text: str) -> str:
    """The finding sentence after a tag and a not-met lead-in."""
    flat = _norm_ws(text)
    flat = re.sub(r"^[a-z]\d{3,5}\s+", "", flat)
    flat = re.sub(r"^\d{3,5}\s+", "", flat)
    flat = re.sub(
        r"^(?:this\s+(?:mn\s+|minnesota\s+|licensure\s+)?(?:rule|requirement)\s+)?"
        r"(?:is\s+)?not met as evidenced by:?\s*",
        "",
        flat,
        flags=re.I,
    )
    return re.sub(r"[.!?]+$", "", flat).strip()


def _real_copies(sentence: str, sources: list[str]) -> int:
    """How many times the source findings state this exact sentence."""
    wanted = _bare_sentence(sentence)
    if not wanted:
        return 0
    hits = 0
    for source in sources:
        parts = _split_sentences(source)
        if not parts:
            parts = [source]
        for part in parts:
            if wanted in {_bare_sentence(part), _observed_clause(part)}:
                hits += 1
    return hits


def repeated_boilerplate(text: str, sources: list[str], header: str | None = None) -> str | None:
    """The same boilerplate sentence twice in one summary.

    Over 80 percent token overlap is the same sentence. The exact finding
    text, including the same sentence under two different tags or repeated
    inside one long finding, is kept. A visit with more than 20 findings
    keeps a repeated observation the per-finding gate already accepted,
    unless that sentence is form boilerplate.
    """
    body = text or ""
    if header and body.startswith(header):
        body = body[len(header):].strip()
    sentences = [
        sentence for sentence in _split_sentences(body)
        if sentence
        and not sentence.lower().startswith("the report lists ")
        and not sentence.lower().startswith("the report describes this finding")
    ]
    if len(sentences) < 2:
        return None
    seen = [False] * len(sentences)
    for index, sentence in enumerate(sentences):
        if seen[index]:
            continue
        group = [sentence]
        seen[index] = True
        for other_index in range(index + 1, len(sentences)):
            if seen[other_index]:
                continue
            other = sentences[other_index]
            if near_copy(sentence, other) or near_copy(other, sentence):
                group.append(other)
                seen[other_index] = True
        if len(group) < 2:
            continue
        # Only form boilerplate. A repeated observation such as "The licensee
        # failed to." is still the finding, and the long-report tests store it.
        if not any(summary_boilerplate(part) for part in group):
            continue
        exact = all(_bare_sentence(group[0]) == _bare_sentence(other) for other in group[1:])
        if exact and _real_copies(group[0], sources) >= len(group):
            continue
        return "repeated boilerplate"
    return None


def _split_sentences(text: str) -> list[str]:
    """Split on sentence ends. The period in a.m. or p.m. is not one."""
    raw = text or ""
    protected = re.sub(
        r"\b([ap])\.m\.?",
        lambda match: match.group(0).replace(".", "\u0001"),
        raw,
        flags=re.I,
    )
    parts = [part.strip() for part in re.split(r"(?<=[.!?])\s+", protected) if part.strip()]
    return [part.replace("\u0001", ".") for part in parts]


def is_withdrawn_text(text: str) -> bool:
    """The report marks this deficiency removed, deleted, withdrawn, or struck."""
    return _WITHDRAWN.search(text or "") is not None


def text_around(narrative: str, span: str, pad: int = 320) -> str:
    """The finding span plus the text immediately beside it in the report."""
    source = narrative or ""
    needle = (span or "").strip()
    if not needle:
        return ""
    idx = source.find(needle)
    if idx < 0:
        return needle
    start = max(0, idx - pad)
    end = min(len(source), idx + len(needle) + pad)
    return source[start:end]


def _mainly_normative(sentence: str) -> bool:
    if not _NORMATIVE.search(sentence or ""):
        return False
    if _FINDING_ACT.search(sentence or ""):
        return False
    return True


def invented_requirement(description: str, evidence: str) -> str | None:
    """A requirement sentence the finding does not actually say.

    A sentence that is mainly 'must', 'shall', 'is required to', 'needs to',
    'should', or 'has to ensure' holds unless it is a near copy of one sentence
    in the span. A licensee's own policy, quoted as such and copied from the
    span, is kept. 'must correct' stays with directive_problem.
    """
    for sentence in _split_sentences(description):
        if not _mainly_normative(sentence):
            continue
        if _POLICY_QUOTE.search(sentence) and near_copy(sentence, evidence):
            continue
        if near_copy(sentence, evidence):
            continue
        return "invented requirement"
    return None


def chrome_problem(description: str) -> str | None:
    """Page chrome in a model sentence. The agency name may open a real sentence."""
    for sentence in _split_sentences(description):
        flat = _norm_ws(sentence)
        if not flat:
            continue
        if column_fragment(sentence):
            return "garbled column text"
        for token in _DESC_CHROME:
            if token in flat:
                return "garbled column text"
        idx = flat.find("minnesota department of health")
        if idx < 0:
            continue
        prefix = flat[:idx].strip()
        if prefix not in {"", "the"}:
            return "garbled column text"
    return None


def _advisory_ranges(text: str) -> list[tuple[int, int]]:
    starts = [match.start() for match in _ADVISORY_HEAD.finditer(text or "")]
    ranges: list[tuple[int, int]] = []
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(text)
        window = text[start:end]
        nxt = _NEXT_FINDING.search(window, 1)
        if nxt:
            end = start + nxt.start()
        ranges.append((start, end))
    return ranges


def _content_stems(text: str) -> list[str]:
    stems: list[str] = []
    for word in re.findall(r"[A-Za-z']+", text or ""):
        low = word.lower()
        if low in _STOP or low in _NORM_WORDS or len(low) < 4:
            continue
        stems.append(stem(low))
    return stems


def advisory_only_problem(description: str, evidence: str, source: str) -> str | None:
    """A description whose content words come only from an advice section.

    Technical Assistance, TA, Consultation, Recommendation, Advisory, and
    Comments are not findings. Words that also appear in the finding are kept.
    """
    blob = source or evidence or ""
    ranges = _advisory_ranges(blob)
    if not ranges:
        return None
    advisory = " ".join(blob[start:end] for start, end in ranges)
    cursor = 0
    kept: list[str] = []
    for start, end in ranges:
        kept.append(blob[cursor:start])
        cursor = end
    kept.append(blob[cursor:])
    finding = " ".join(kept)
    words = _content_stems(description)
    if not words:
        return None
    advice_stems = set(_content_stems(advisory))
    finding_stems = set(_content_stems(finding))
    if all(word in advice_stems for word in words) and not any(word in finding_stems for word in words):
        return "technical assistance described as a finding"
    return None


def _instruction_sentence(sentence: str) -> bool:
    if _FINDING_ACT.search(sentence or ""):
        return False
    if _INSTRUCTION.search(sentence or ""):
        return True
    stripped = (sentence or "").strip()
    if not stripped or _FINITE.search(stripped) or _INSTRUCTION_SUBJECT.search(stripped):
        return False
    if ":" in stripped or tag_dump_problem(stripped):
        return False
    # A short verb-first line ("Unlock medications.") is an order. A longer
    # sentence with no article is still an observation.
    words = re.findall(r"[A-Za-z']+", stripped)
    if len(words) > 5:
        return False
    return re.match(r"^(?:Please\s+)?[A-Za-z]{3,}\b", stripped) is not None


def instruction_problem(description: str) -> str | None:
    """An imperative or a directive to the licensee, not something the visit found."""
    sentences = _split_sentences(description)
    if not sentences:
        return None
    hits = sum(1 for sentence in sentences if _instruction_sentence(sentence))
    if hits and hits > len(sentences) - hits:
        return "inspector instruction"
    return None


def _quoted_contract(sentence: str, evidence: str) -> bool:
    """A near-copy of a contract or agreement clause the span attributes.

    The attribution is in that sentence or the sentence just before it:
    "the contract stated", "the agreement indicated", and the same verbs.
    At least 80 percent of the sentence's tokens have to match, in order.
    """
    parts = [part.strip() for part in re.split(r"(?<=[.!?])\s+", evidence or "") if part.strip()]
    if not parts and (evidence or "").strip():
        parts = [evidence.strip()]
    for index, part in enumerate(parts):
        if not near_copy(sentence, part):
            continue
        prior = parts[index - 1] if index else ""
        if _CONTRACT_ATTR.search(part) or _CONTRACT_ATTR.search(prior):
            return True
    return False


def duty_problem(description: str, evidence: str, state_code: str) -> str | None:
    """A requirement restated as the finding, in Oregon or Minnesota.

    must, shall, should, should have, is/are required to, needs to, and has to
    hold whatever the subject is, including a sentence that begins with "must".
    A sentence that attributes the duty to the facility's or licensee's own
    policy is kept. A near-copy of a contract or agreement clause the span
    quotes is kept. "The regulation requires" is not that attribution. A copy
    of the rule still holds.
    """
    if (state_code or "").upper() not in {"OR", "MN"}:
        return None
    for sentence in _split_sentences(description):
        if not _DUTY_MODAL.search(sentence):
            continue
        if _label_discard(sentence):
            continue
        if _POLICY_ATTR.search(sentence):
            continue
        if _quoted_contract(sentence, evidence):
            continue
        return "rule text presented as a finding"
    return None


def outcome_problem(description: str, evidence: str) -> str | None:
    """A severity or outcome word this finding's own span does not use.

    Only the evidence passed in counts. That is the finding's tag span. A word
    that appears in some other finding does not make this one true. A fixed
    compound such as "fire door" or "fall below" is not an outcome.
    """
    desc = _OUTCOME_COMPOUND.sub(" ", description or "")
    ev = evidence or ""
    for phrase in _OUTCOME_PHRASES:
        if re.search(re.escape(phrase), desc, re.I) and not re.search(re.escape(phrase), ev, re.I):
            return "unsupported outcome"
    for word in _OUTCOME_WORDS:
        if re.search(rf"\b{word}\b", desc, re.I) and not re.search(rf"\b{word}\b", ev, re.I):
            return "unsupported outcome"
    return None


_EMPTY_BOILER = (
    (re.compile(r"did not comply with the sections? cited above", re.I), "boilerplate sentence"),
    (re.compile(r"failed to meet this rule", re.I), "boilerplate sentence"),
    (re.compile(r"not met by evidence", re.I), "boilerplate sentence"),
    (re.compile(r"as evidenced by:\s*(?:[.!?]+)?\s*$", re.I), "boilerplate sentence"),
    (re.compile(
        r"\bbased on\b[^.]{0,80}\[\s*\(?\s*(?:observation|interview|record review)",
        re.I,
    ), "boilerplate sentence"),
    (re.compile(r"\[\s*\(?\s*observation\b", re.I), "boilerplate sentence"),
    (re.compile(r"\bthis report reflects the findings\b", re.I), "boilerplate sentence"),
    (re.compile(r"\bthe following deficiencies were found\b", re.I), "boilerplate sentence"),
    (re.compile(r"\blevel\s+(?:one|two|three|four|five|\d+)\b", re.I), "boilerplate sentence"),
    (re.compile(
        r"\b(?:severity|scope)\b[^.]{0,60}\b(?:widespread|isolated|pattern|level)\b",
        re.I,
    ), "boilerplate sentence"),
    (re.compile(r"\bthe licensee must submit\b", re.I), "boilerplate sentence"),
    (re.compile(r"\bplan of correction due\b", re.I), "boilerplate sentence"),
)
_DOUBLED_ROLE = re.compile(
    r"\b(a resident|a staff member)\b(?:\s*,\s*|\s+)\1\b",
    re.I,
)
# The same role twice, joined by a comma or by 'and', inside parentheses or not.
# 'a resident and a staff member' is two different roles and is not this.
_ROLE_LIST = re.compile(
    r"\b(a resident|a staff member|a client)\b"
    r"(?:\s*,\s*(?:and\s+)?|\s+and\s+)\1\b",
    re.I,
)
_BASED_ON_LEAD = re.compile(
    r"\bbased on\s+(?:\(\s*)?(?:observation|interview|record review)\b"
    r"(?:\s*,\s*(?:and\s+)?(?:observation|interview|record review)\b)*"
    r"(?:\s+and\s+(?:observation|interview|record review)\b)*",
    re.I,
)
_FINDING_FOLLOWS = re.compile(
    r"\b(?:failed to|did not|was not|were not|was observed|were observed|"
    r"did|was|were|staff|licensee|facility)\b",
    re.I,
)
_DANGLING_ROLE = re.compile(
    r"\b(?:resident|staff member|caregiver|staff)\s*,?\s+a\s+(?:resident|staff member)\b",
    re.I,
)
_BRACKET_ROLE = re.compile(r"\[(?:[A-Z]{2,4}|R\d+)\]")
# The word after the replacement. "was" and "is" are verbs, not the noun the
# code was written in front of. "reviewed" and "staff" do not end in s.
_ROLE_THEN_WORD = re.compile(
    r"\b(?:a resident|a staff member)\s+([A-Za-z]+)\b",
    re.I,
)
_FOLLOWING_NOT_NOUN = frozenset("was is has does this as his its".split())
_OF_NUMBER_ROLE = re.compile(
    r"\bof\s+(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+"
    r"a\s+(?:resident|staff member)\b",
    re.I,
)
_CORRECTED_STUB = re.compile(
    r"\bcorrected\s+(?:\d{1,2}/\d{1,2}/\d{2,4}|N/A)\)",
    re.I,
)
_REG_CITE = re.compile(
    r"\bOAR\s+411-\d|\b411-\d{3}-\d{4}|\b144G\.\d|\b4626\.\d",
    re.I,
)
_CAPS_HEADING = re.compile(r"\b[A-Z]{4,}(?:\s+[A-Z]{2,})+\b")
_PLACEHOLDER_SENTENCE = re.compile(
    r"\bno\s+(?:finding\s+)?description\s+provided\b"
    r"|\bnot\s+provided\s+in\s+(?:the\s+)?inspection\s+narrative\b"
    r"|\b(?:finding\s+)?description\s+(?:was\s+)?not\s+provided\b"
    r"|\bno\s+(?:inspection\s+)?narrative\s+(?:was\s+)?provided\b",
    re.I,
)
_PERSON_TITLE = re.compile(
    r"\b(?:LPA|LVN|RN|CNA|ULP|Administrator|Director|Nurse|Dr|Mr|Mrs|Ms)\.?\s+"
    r"([A-Z][a-z]{2,})\b"
)
_TWO_CAPS = re.compile(r"\b([A-Z][a-z]{2,})\s+([A-Z][a-z]{2,})\b")
# A pair that starts a sentence is still a name, unless the first word is one
# of these. A single capitalised word at the start is not a name by itself.
_SENTENCE_OPENER = frozenset(
    "the a an this that staff residents during on at in when based facility licensee".split()
)
# The pair is the drug. The word after it is the dose or the form.
# 'eye drops' is the form, so it is listed before the shorter 'drops'.
_DOSE_FORM = re.compile(
    r"\s+(?:mg|ml|tablet|suppository|capsule|solution|eye\s+drops|drops|"
    r"ointment|cream|spray|patch|inhaler|liquid|supplement)\b",
    re.I,
)
# '(ULP' in any form, and a doubled open parenthesis, are a broken code.
_OPEN_ULP = re.compile(r"\(ULP", re.I)
_DOUBLE_OPEN = re.compile(r"\(\(")
# 'residents a resident' and 'resident a resident', either order.
_RESIDENT_SWAP = re.compile(
    r"\b(?:residents?\s+a\s+residents?|a\s+residents?\s+residents?)\b",
    re.I,
)
# 'Rule 4659.' with nothing after the dot, or only a closing parenthesis.
_TRUNCATED_RULE = re.compile(r"\brule\s+\d+\.(?=\s*(?:\)|$))", re.I)
_ORG_WORDS = frozenset(
    "minnesota oregon california department health social services human licensing "
    "program analyst office ombudsman food code state administrative rules initial "
    "comments care long term survey inspection".split()
)
_VERB = re.compile(
    r"\b(?:is|are|was|were|be|been|being|has|have|had|do|does|did|done|"
    r"failed|fails|fail|observed|found|left|posted|locked|recorded|stated|"
    r"noted|kept|missing|shall|must|may|can|could|would|should|"
    r"need|needs|needed|reported|reviewed|provided|maintained|"
    r"completed|conducted|issued|assessed|submitted|corrected|met|"
    r"saw|said|told|made|took|came|went|got|gave)\b|"
    r"\b[a-z]{3,}(?:ed|ing)\b",
    re.I,
)


def _based_on_without_finding(text: str) -> bool:
    """A 'based on observation, interview and record review' lead-in with nothing after it."""
    match = _BASED_ON_LEAD.search(text or "")
    if not match:
        return False
    return _FINDING_FOLLOWS.search(text[match.end():]) is None


def empty_boilerplate(text: str) -> str | None:
    """A form sentence that says nothing about what the inspector observed.

    A severity banner the tag-dump check already owns is left to that hold.
    'not met as evidenced by' with the observation after it is not this.
    'This report reflects the findings' and 'The following deficiencies were
    found' are the report's own introduction. A based-on lead-in holds only
    when the same sentence does not go on to say what was observed.
    """
    flat = (text or "").strip()
    if not flat or tag_dump_problem(flat):
        return None
    for pattern, reason in _EMPTY_BOILER:
        if pattern.search(flat):
            return reason
    if _based_on_without_finding(flat):
        return "boilerplate sentence"
    return None


def _role_then_noun(text: str) -> bool:
    """'a resident residents', 'a resident reviewed', or 'a staff member records'."""
    for match in _ROLE_THEN_WORD.finditer(text or ""):
        word = match.group(1).lower()
        if word in {"reviewed", "staff"}:
            return True
        if word.endswith("s") and word not in _FOLLOWING_NOT_NOUN:
            return True
    return False


def garbled_replacement(text: str) -> str | None:
    """A staff or resident code was replaced into a phrase that no longer reads.

    'a resident, a resident', '(a resident, a resident and a resident)', and
    'two of three staff a staff member' are this. So is 'a resident' or
    'a staff member' written in front of the noun ('a resident residents',
    'a resident reviewed', 'of three a resident', 'of one a resident').
    A leftover [ULP], [RN], or [R1] is too, and so is '(ULP' in any form,
    '((' anywhere, and 'residents a resident' or 'resident a resident' in
    either order. 'for one of three residents reviewed' is the sentence with
    the code left out, and it is not this.
    """
    flat = text or ""
    if (
        _BRACKET_ROLE.search(flat)
        or _OPEN_ULP.search(flat)
        or _DOUBLE_OPEN.search(flat)
        or _RESIDENT_SWAP.search(flat)
        or _DOUBLED_ROLE.search(flat)
        or _ROLE_LIST.search(flat)
        or _DANGLING_ROLE.search(flat)
        or _OF_NUMBER_ROLE.search(flat)
        or _role_then_noun(flat)
    ):
        return "garbled replacement"
    return None


def dangling_connector(text: str) -> str | None:
    """A sentence that starts mid-thought.

    'or ', 'and ', and 'but ' at the start are the previous sentence's tail.
    So is a lowercase word followed by a capitalised word, as in
    'or It was noted'. 'or' in the middle of a sentence is not this.
    """
    raw = (text or "").strip()
    if not raw:
        return None
    for part in _split_sentences(raw):
        sentence = part.strip()
        if not sentence:
            continue
        if re.match(r"(?:or|and|but)\s+", sentence):
            return "dangling connector"
        if re.match(r"[a-z]+\s+[A-Z]", sentence):
            return "dangling connector"
    return None


def _unclosed_paren(text: str) -> bool:
    """A sentence whose '(' is never closed."""
    for sentence in _split_sentences(text) or [text]:
        if sentence.count("(") > sentence.count(")"):
            return True
    return False


def statute_fragment(text: str) -> str | None:
    """A column stub, a cut-off rule cite, or a regulation heading copied as the finding.

    'corrected 9/22/2026)' and 'corrected N/A)' are the stub. An unclosed
    parenthesis, or 'Rule 4659.' with nothing after the dot, is a cite that
    was cut off. A sentence that is a rule number (OAR 411-, 411-051-0130,
    144G., 4626.) plus an all-caps heading is the heading, not what the
    inspector observed.
    """
    flat = text or ""
    if _CORRECTED_STUB.search(flat) or _unclosed_paren(flat) or _TRUNCATED_RULE.search(flat):
        return "statute fragment"
    if _REG_CITE.search(flat) and _CAPS_HEADING.search(flat) and not _OBSERVED.search(flat):
        return "statute fragment"
    return None


def placeholder_sentence(text: str) -> str | None:
    """A template that says the finding text was never written.

    'No finding description provided', 'No description provided', and
    'not provided in inspection narrative' are this. A sentence that says
    care was not provided is the finding.
    """
    if _PLACEHOLDER_SENTENCE.search(text or ""):
        return "placeholder sentence"
    return None


# Round 5 named-person fixes (Reviewer ruling 2026-12-14).
# An exact allow-list of whole program, training and tool phrases (case-sensitive,
# the two words together). A pair that is not on this list is never skipped for
# "appearing twice": real names repeat on signature lines.
_PROGRAM_PAIRS = frozenset({
    ("Caregiver", "Preparatory"),
    ("Training", "Study"),
    ("Training", "Workbook"),
    ("Workbook", "Certificates"),
    ("Six", "Rights"),
    ("Safe", "Medication"),
    ("Based", "Staffing"),
    ("Exclusion", "Lists"),
    ("Providing", "Inclusive"),
    # Other pairs inside the same training and tool names ("Caregiver Preparatory Training
    # Study Guide", "Safe Medication Administration", "Acuity-Based Staffing Tool").
    ("Preparatory", "Training"),
    ("Study", "Guide"),
    ("Medication", "Administration"),
    ("Staffing", "Tool"),
    # Overlapping pairs inside program phrases seen in the batch-1 and pilot report text:
    # "Direct Care Staff Daily Reports", "Resident Orientation", "Adult Foster Home".
    ("Direct", "Care"),
    ("Care", "Staff"),
    ("Staff", "Daily"),
    ("Daily", "Reports"),
    ("Daily", "Report"),
    ("Resident", "Orientation"),
    ("Adult", "Foster"),
    ("Foster", "Home"),
})
# Drug words, case-sensitive. A pair with one of these words is a medication, not a person.
_DRUG_WORDS = frozenset("""
Levothyroxine Docusate Sodium Zinc Oxide Gummy Metformin Lisinopril Tylenol Ibuprofen
Acetaminophen Lorazepam Trazodone Morphine Insulin Aspirin Melatonin Gabapentin Sertraline
Quetiapine Risperidone Haloperidol Donepezil Memantine Furosemide Warfarin Eliquis Xarelto
Atorvastatin Simvastatin Amlodipine Metoprolol Omeprazole Pantoprazole Prednisone Albuterol
Tramadol Oxycodone Hydrocodone Clonazepam Alprazolam Zolpidem Mirtazapine Citalopram
Escitalopram Fluoxetine Buspirone Hydroxyzine Loratadine Cetirizine Senna Miralax Polyethylene
Glycol Tiotropium Bromide Inhaler Magnesium Calcium Potassium Chloride Vitamin Biotin Fiber Mylanta Maalox Tums
""".split())
# A role word after a title is a job title, not a surname: "Nurse Consultant", "RN Consultant".
_TITLE_ROLE_WORDS = frozenset(
    "Consultant Manager Supervisor Coordinator Aide Staff Provider Caregiver Surveyor".split()
)


class _Pair:
    """Overlapping capitalised word pair, shaped like the re.Match that _allowed_name_pair reads."""

    def __init__(self, m: "re.Match[str]") -> None:
        self._m = m

    def start(self) -> int:
        return self._m.start(1)

    def end(self) -> int:
        return self._m.end(2)

    def group(self, i: int) -> str:
        return self._m.group(i)


_CAP_PAIR_OVERLAP = re.compile(r"(?=\b([A-Z][a-z]{2,})\s+([A-Z][a-z]{2,})\b)")


def _all_name_pairs(sentence: str):
    """Every adjacent capitalised pair, overlapping: 'Staff Maria Lopez' gives (Staff, Maria) and (Maria, Lopez)."""
    for m in _CAP_PAIR_OVERLAP.finditer(sentence):
        yield _Pair(m)


def _allowed_name_pair(sentence: str, match: re.Match[str]) -> bool:
    """A capitalised pair that is a dose, or a sentence opener plus a word.

    A pair that starts the sentence still counts, unless its first word is a
    common opener. A single capitalised word at the start is not a pair, so it
    is not a name. The dose or form word has to follow the pair immediately.
    """
    if match.start() == 0 and match.group(1).lower() in _SENTENCE_OPENER:
        return True
    return _DOSE_FORM.match(sentence[match.end():]) is not None


def named_person(text: str, facility: str | None = None, *, names: bool = False) -> str | None:
    """A title plus a surname, or a first and last name, is not stored.

    The facility's own name is not a person. A drug, a product, a program, or
    an agency on the allowlist is not a person. First and last names are
    checked on a copied fallback and on the finished summary. The model gate
    already holds a name that is not in the report, and it still stores
    'Minnesota Food Code'.
    """
    text = _OFFICIAL_NAME.sub(" ", text or "")
    fac = set(re.findall(r"[a-z']+", (facility or "").lower()))

    def _skip(word: str) -> bool:
        low = word.lower()
        return low in fac or low in _NOT_A_NAME or low in _NAME_OK or low in _ORG_WORDS

    for match in _PERSON_TITLE.finditer(text):
        if _skip(match.group(1)) or match.group(1) in _TITLE_ROLE_WORDS:
            continue
        return "named person"
    if not names:
        return None
    for sentence in _split_sentences(text) or [text.strip()]:
        sentence = sentence.strip()
        for match in _all_name_pairs(sentence):
            if _allowed_name_pair(sentence, match):
                continue
            first, second = match.group(1), match.group(2)
            if (first, second) in _PROGRAM_PAIRS:
                continue
            if first in _DRUG_WORDS or second in _DRUG_WORDS:
                continue
            if second in _TITLE_ROLE_WORDS:
                continue
            if _skip(first) or _skip(second):
                continue
            return "named person"
    return None


def fragment_sentence(text: str) -> str | None:
    """A fallback scrap: under six words, no verb, or starting mid-sentence.

    A lowercase observation such as 'the licensee failed to post the hours.'
    is the finding and is kept. A sentence that starts with punctuation is not.
    """
    raw = (text or "").strip()
    if not raw:
        return None
    if raw[0] in ".,;:)]}>":
        return "fragment"
    words = re.findall(r"[A-Za-z']+", raw)
    verb = _VERB.search(raw) is not None
    if raw[0].islower() and len(words) >= 6 and verb:
        return None
    if len(words) < 6 or not verb:
        return "fragment"
    return None


def _ordered_coverage(wanted: list[str], other: list[str]) -> float:
    if not wanted:
        return 0.0
    cursor = 0
    got = 0
    for token in wanted:
        while cursor < len(other) and other[cursor] != token:
            cursor += 1
        if cursor < len(other):
            got += 1
            cursor += 1
    return got / len(wanted)


def token_overlap(left: str, right: str) -> float:
    """Share of tokens, in order, each sentence covers in the other.

    The lower of the two directions is the overlap, so a short sentence inside
    a long one is not a 90 percent match.
    """
    a = _word_tokens(re.sub(r"[.!?]+$", "", left or ""))
    b = _word_tokens(re.sub(r"[.!?]+$", "", right or ""))
    if not a or not b:
        return 0.0
    return min(_ordered_coverage(a, b), _ordered_coverage(b, a))


def _issued_count(header: str | None) -> int | None:
    match = re.search(r"\bissued\s+(\d+)\b", header or "", re.I)
    if not match:
        return None
    return int(match.group(1))


def repeated_sentences(
    text: str,
    sources: list[str],
    header: str | None = None,
) -> str | None:
    """Two sentences at 90 percent token overlap hold.

    The exact finding text under two different tags, or repeated inside one
    long finding, is kept. A capped report whose header still counts every
    finding may repeat the same accepted description; that is the long-report
    cap, not a second copy of one finding.
    """
    body = text or ""
    if header and body.startswith(header):
        body = body[len(header):].strip()
    sentences = [
        sentence for sentence in _split_sentences(body)
        if sentence
        and not sentence.lower().startswith("the report lists ")
        and not sentence.lower().startswith("the report describes this finding")
    ]
    if len(sentences) < 2:
        return None
    seen = [False] * len(sentences)
    issued = _issued_count(header)
    for index, sentence in enumerate(sentences):
        if seen[index]:
            continue
        group = [sentence]
        seen[index] = True
        for other_index in range(index + 1, len(sentences)):
            if seen[other_index]:
                continue
            if token_overlap(sentence, sentences[other_index]) >= 0.9:
                group.append(sentences[other_index])
                seen[other_index] = True
        if len(group) < 2:
            continue
        if any(empty_boilerplate(part) for part in group):
            return "repeated sentence"
        exact = all(_bare_sentence(group[0]) == _bare_sentence(other) for other in group[1:])
        if exact and _real_copies(group[0], sources) >= len(group):
            continue
        if issued is not None and issued > len(sentences):
            continue
        return "repeated sentence"
    return None


def output_problem(
    description: str,
    evidence: str,
    source: str,
    state_code: str,
) -> str | None:
    """A model sentence that must not be stored, even as a regulator fallback."""
    from _summary_assemble import identifier_problem

    return (
        chrome_problem(description)
        or identifier_problem(description)
        or empty_boilerplate(description)
        or garbled_replacement(description)
        or statute_fragment(description)
        or placeholder_sentence(description)
        or dangling_connector(description)
        or named_person(description)
        or advisory_only_problem(description, evidence, source)
        or instruction_problem(description)
        or invented_requirement(description, evidence)
        or regulation_as_finding(description, state_code, evidence)
        or duty_problem(description, evidence, state_code)
        or outcome_problem(description, evidence)
    )


def visit_type_conflict(
    header: str,
    *,
    is_complaint: bool,
    inspection_type: str | None,
) -> str | None:
    """The header visit phrase has to agree with the inspection row."""
    text = header or ""
    kind = (inspection_type or "").lower()
    agreed = re.search(r"re-?visit|follow-?\s?up|follow up", kind)
    if re.search(r"\bcomplaint investigation\b", text, re.I):
        if not is_complaint and "complaint" not in kind:
            return "visit type contradicts the record: complaint investigation"
    follow = re.search(r"\bfollow-?\s?up\s+(?:survey|visit)\b", text, re.I)
    if follow and not agreed:
        return f"visit type contradicts the record: {follow.group(0).lower()}"
    if re.search(r"\bre-?visit\b", text, re.I) and not agreed:
        return "visit type contradicts the record: revisit"
    return None


def _seriousness(row: dict) -> tuple[int, int, int, int]:
    blob = " ".join(
        str(row.get(key) or "") for key in ("class", "description", "inspector_narrative")
    )
    severity = 0
    match = re.search(r"Severity Level:\s*(\d+)", blob, re.I)
    if match:
        severity = int(match.group(1))
    scope = 0
    if re.search(r"\bwidespread\b", blob, re.I):
        scope = 3
    elif re.search(r"\bpattern\b", blob, re.I):
        scope = 2
    elif re.search(r"\bisolated\b", blob, re.I):
        scope = 1
    return (
        1 if row.get("ij") else 0,
        1 if re.search(r"\btype\s*a\b", blob, re.I) else 0,
        severity,
        scope,
    )


def rank_by_severity(texts: list[str], rows: list[dict] | None) -> list[str]:
    """Most serious first when severity or scope is known. Otherwise source order."""
    if not rows or len(rows) != len(texts):
        return texts
    keys = [_seriousness(row) for row in rows]
    if not any(any(part) for part in keys):
        return texts
    order = sorted(
        range(len(texts)),
        key=lambda index: (-keys[index][0], -keys[index][1], -keys[index][2], -keys[index][3], index),
    )
    return [texts[index] for index in order]


def is_factual_hold(problem: str) -> bool:
    """A wrong fact holds the row. Punctuation, markdown, and a novel word warn.

    A count, a date, a visit type, a penalty, rule text used as a finding, an
    invented fact or name, and banned wording stay holds. The message text is
    the classifier: untraced words and missing punctuation are the warnings.
    """
    text = (problem or "").lower()
    if text.startswith("untraced:"):
        return False
    if "punctuation" in text or text.startswith("markdown"):
        return False
    return True


def ground_problems(
    description: str,
    evidence: str,
    *,
    source: str,
    state_code: str,
    inspection_date: str | None = None,
    inspection_type: str | None = None,
    defs: list[dict] | None = None,
    outcome: str | None = None,
    facility: str | None = None,
    how: str = "",
) -> list[str]:
    """Hard failures for one description. The reason names the untraced words."""
    problems: list[str] = []
    punct = end_punctuation_problem(description)
    if punct:
        problems.append(punct)
    for fn in (
        lambda: quantifier_problem(description, evidence),
        lambda: check_actor(description, evidence),
        lambda: check_deadline(description, evidence, inspection_date),
        lambda: check_number_words(description, evidence),
        lambda: check_families(description, source),
        lambda: check_assault(description, source),
        lambda: check_one_to_one(description, evidence),
        lambda: check_pronoun(description, source),
        lambda: check_cause_of_death(description, evidence),
        lambda: check_care_words(description, source, inspection_type),
        lambda: check_type_class(description, defs),
        lambda: check_immediate_jeopardy(description, source, defs),
        lambda: check_corrected(description, source),
        lambda: check_plural(description, evidence),
        lambda: check_compliance(description, source),
        lambda: check_markdown(description),
        lambda: check_person_name(description, source, facility),
        lambda: check_inspector_name(description, source, facility),
        lambda: check_no_further(description, source),
        lambda: check_plural_agents(description, source),
        lambda: check_the_state(description, source),
        lambda: check_arrival(description, evidence),
        lambda: check_attributed_count(description, evidence),
        lambda: rule_as_finding(description, evidence, source),
        lambda: regulation_as_finding(description, state_code, evidence),
        lambda: tag_dump_problem(description),
        lambda: directive_problem(description, evidence),
        lambda: invented_requirement(description, evidence),
        lambda: duty_problem(description, evidence, state_code),
        lambda: chrome_problem(description),
        lambda: advisory_only_problem(description, evidence, source),
        lambda: instruction_problem(description),
        lambda: outcome_problem(description, evidence),
    ):
        hit = fn()
        if hit:
            problems.append(hit)
    missing = untraced_words(description, evidence)
    if missing:
        problems.append("untraced: " + ", ".join(missing) + (f" ({how})" if how else ""))
    return problems
