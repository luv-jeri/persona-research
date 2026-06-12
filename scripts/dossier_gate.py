#!/usr/bin/env python3
"""dossier_gate.py — fail-closed validator for a persona-research dossier.

The skill produces two artifacts: a human-readable `research/ABOUT-ME.md` and the
machine-checkable `research/about-me.dossier.json` it is rendered from. This engine
gates the JSON. Prose hides unsourced claims; the JSON makes provenance enforceable.

What it refuses (fail-closed — anything missing, malformed, or unsourced is a FAIL):
  C1 structure   — subject, sources, sections, claims present with the right shapes
  C2 sources     — every source has id/type/ref, ids are unique, >=1 is type "resume"
                   (the canonical anchor; resume wins conflicts)
  C3 sections    — all six required sections present and each a non-empty list
  C4 provenance  — every claim / narrative / skill / personality / voice item and every
                   project cites >=1 source id that EXISTS in the registry; an item that
                   cites an unknown id is fabrication and is refused
  C5 quotes      — every quotable moment is confidence "verified" (a real source where
                   the subject said it) — you never invent a person's signature line
  C6 outcomes    — every project states a non-empty outcome (what shipped + what changed)
  C7 residue     — no fabrication / placeholder tokens (TODO, TKTK, LOREM, "as an ai",
                   "i guess", "[insert", "placeholder") anywhere in the text

Exit codes: 0 PASS, 1 FAIL, 2 load/usage error. Stdlib only.
`--selftest` builds a golden-good dossier, proves it PASSes, then mutates one rule at a
time and proves each mutation is REFUSED, then runs one invariant.
"""

import json
import os
import sys
import tempfile

REQUIRED_SECTIONS = ("career_narrative", "projects", "skills", "personality",
                     "voice", "quotable_moments")
# quotable_moments MAY be empty — never force a fabricated quote to fill it
# (IRON LAW 2); the other five dimensions must carry mined content.
NONEMPTY_SECTIONS = ("career_narrative", "projects", "skills", "personality",
                     "voice")
# sections whose items are plain sourced items {text, sources, confidence}
SOURCED_SECTIONS = ("career_narrative", "skills", "personality", "voice")
CONFIDENCE = ("verified", "reported", "inferred")
BANNED = ("todo", "tktk", "lorem", "[insert", "as an ai", "i guess",
          "placeholder", "xxx")


# ---------------------------------------------------------------- helpers

def fail_msgs():
    msgs = []
    return msgs, lambda m: msgs.append(m)


def load_json(path):
    if not os.path.isfile(path):
        return None, f"{path} does not exist"
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f), None
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        return None, f"{path} does not parse: {e}"


def _texts(obj):
    """Yield every string value reachable in the dossier (for the residue scan)."""
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _texts(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _texts(v)


def _check_sourced_item(item, where, registry, fail):
    """A {text, sources[], confidence} item with valid provenance."""
    if not isinstance(item, dict):
        fail(f"C4: {where} must be an object with text/sources/confidence")
        return
    if not str(item.get("text", "")).strip():
        fail(f"C4: {where} has empty 'text' — a claim with no content is not a claim")
    srcs = item.get("sources")
    if not isinstance(srcs, list) or not srcs:
        fail(f"C4: {where} has no 'sources' — every claim traces to a mined source "
             "(IRON LAW 1)")
    else:
        for sid in srcs:
            if sid not in registry:
                fail(f"C4: {where} cites source '{sid}' not in the registry — "
                     "fabrication (IRON LAW 1)")
    conf = item.get("confidence")
    if conf not in CONFIDENCE:
        fail(f"C4: {where} confidence '{conf}' not in {CONFIDENCE}")


# ---------------------------------------------------------------- checks

def check_structure(data, fail):
    if not str(data.get("subject", "")).strip():
        fail("C1: 'subject' missing or empty — whose dossier is this?")
    if not isinstance(data.get("sources"), list) or not data.get("sources"):
        fail("C1: 'sources' must be a non-empty list (the mined-source registry)")
    if not isinstance(data.get("sections"), dict):
        fail("C1: 'sections' must be an object")
    if not isinstance(data.get("claims"), list) or not data.get("claims"):
        fail("C1: 'claims' must be a non-empty list (the master claim ledger)")


def check_sources(data, fail):
    """C2: registry well-formed, ids unique, resume present. Returns the id set."""
    registry = set()
    has_resume = False
    for i, s in enumerate(data.get("sources", []) or []):
        if not isinstance(s, dict):
            fail(f"C2: sources[{i}] must be an object with id/type/ref")
            continue
        sid, stype, ref = s.get("id"), s.get("type"), s.get("ref")
        if not str(sid or "").strip() or not str(stype or "").strip() \
                or not str(ref or "").strip():
            fail(f"C2: sources[{i}] needs non-empty id, type, and ref")
            continue
        if sid in registry:
            fail(f"C2: duplicate source id '{sid}'")
        registry.add(sid)
        if stype == "resume":
            has_resume = True
    if data.get("sources") and not has_resume:
        fail("C2: no source of type 'resume' — the resume is the canonical anchor "
             "that wins conflicts (IRON LAW 3)")
    return registry


def check_sections(data, registry, fail):
    sections = data.get("sections")
    if not isinstance(sections, dict):
        return
    for key in REQUIRED_SECTIONS:
        if not isinstance(sections.get(key), list):
            fail(f"C3: section '{key}' missing or not a list — every dimension must be "
                 "present, even if quotable_moments is honestly empty (IRON LAW 3)")
    for key in NONEMPTY_SECTIONS:
        if not sections.get(key):
            fail(f"C3: section '{key}' is empty — mine this dimension, do not skip the "
                 "hard ones (IRON LAW 3)")
    for key in SOURCED_SECTIONS:
        for i, item in enumerate(sections.get(key, []) or []):
            _check_sourced_item(item, f"sections.{key}[{i}]", registry, fail)
    # projects: name + sourced OUTCOME (IRON LAW 4)
    for i, p in enumerate(sections.get("projects", []) or []):
        if not isinstance(p, dict):
            fail(f"C6: sections.projects[{i}] must be an object")
            continue
        if not str(p.get("name", "")).strip():
            fail(f"C6: sections.projects[{i}] has no 'name'")
        if not str(p.get("outcome", "")).strip():
            fail(f"C6: sections.projects[{i}] has no 'outcome' — state what shipped "
                 "and what changed, not just a description (IRON LAW 4)")
        srcs = p.get("sources")
        if not isinstance(srcs, list) or not srcs:
            fail(f"C6: sections.projects[{i}] has no 'sources' (IRON LAW 1)")
        else:
            for sid in srcs:
                if sid not in registry:
                    fail(f"C6: sections.projects[{i}] cites source '{sid}' not in the "
                         "registry — fabrication (IRON LAW 1)")
    # quotable_moments: must be verbatim-verified (IRON LAW 2)
    for i, q in enumerate(sections.get("quotable_moments", []) or []):
        if not isinstance(q, dict):
            fail(f"C5: sections.quotable_moments[{i}] must be an object")
            continue
        if not str(q.get("text", "")).strip():
            fail(f"C5: sections.quotable_moments[{i}] has empty 'text'")
        srcs = q.get("sources")
        if not isinstance(srcs, list) or not srcs:
            fail(f"C5: sections.quotable_moments[{i}] has no 'sources' — you never "
                 "attribute a line the subject did not say (IRON LAW 2)")
        else:
            for sid in srcs:
                if sid not in registry:
                    fail(f"C5: sections.quotable_moments[{i}] cites source '{sid}' not "
                         "in the registry — invented quote (IRON LAW 2)")
        if q.get("confidence") != "verified":
            fail(f"C5: sections.quotable_moments[{i}] confidence "
                 f"'{q.get('confidence')}' != 'verified' — a quote you cannot verify "
                 "verbatim is not quotable (IRON LAW 2)")


def check_claims(data, registry, fail):
    for i, c in enumerate(data.get("claims", []) or []):
        _check_sourced_item(c, f"claims[{i}]", registry, fail)


def check_residue(data, fail):
    for txt in _texts(data):
        low = txt.lower()
        for tok in BANNED:
            if tok in low:
                fail(f"C7: fabrication/placeholder token '{tok}' present — finish or "
                     f"cut it (IRON LAW 5): {txt[:60]!r}")
                return


# ---------------------------------------------------------------- gate

def run_gate(path):
    data, err = load_json(path)
    if err:
        print(f"LOAD ERROR: {err}")
        return 2
    msgs, fail = fail_msgs()
    check_structure(data, fail)
    registry = check_sources(data, fail)
    check_sections(data, registry, fail)
    check_claims(data, registry, fail)
    check_residue(data, fail)
    if msgs:
        for m in msgs:
            print(f"FAIL {m}")
        print(f"DOSSIER GATE: FAIL ({len(msgs)} problems)")
        return 1
    print("DOSSIER GATE: PASS")
    return 0


# ---------------------------------------------------------------- selftest

GOOD = {
    "subject": "Example Person",
    "sources": [
        {"id": "resume", "type": "resume",
         "ref": "resume.pdf via markitdown, read 2026-06-12"},
        {"id": "hist", "type": "session-history",
         "ref": "claude-history-ingest export 2026-06-12"},
    ],
    "sections": {
        "career_narrative": [
            {"text": "Senior frontend engineer, seven years shipping SaaS.",
             "sources": ["resume"], "confidence": "verified"}
        ],
        "projects": [
            {"name": "Badge Builder", "outcome": "Shipped a Canva-style badge "
             "editor adopted across the education product.", "sources": ["resume"]}
        ],
        "skills": [
            {"text": "React, TypeScript, micro-frontends",
             "sources": ["resume"], "confidence": "verified"}
        ],
        "personality": [
            {"text": "Advocates AI-assisted development on the team.",
             "sources": ["hist"], "confidence": "reported"}
        ],
        "voice": [
            {"text": "Direct, specific, prefers concrete numbers over adjectives.",
             "sources": ["hist"], "confidence": "inferred"}
        ],
        "quotable_moments": [
            {"text": "We shipped the editor in a week and never looked back.",
             "sources": ["hist"], "confidence": "verified"}
        ],
    },
    "claims": [
        {"text": "Works at HighLevel as an SDE III.",
         "sources": ["resume"], "confidence": "verified"}
    ],
}


def selftest():
    bad_cases = {
        "missing-subject": lambda d: d.pop("subject"),
        "empty-sources": lambda d: d.update(sources=[]),
        "no-resume-source": lambda d: d["sources"][0].update(type="blog"),
        "claim-unknown-source":
            lambda d: d["claims"][0].update(sources=["ghost"]),
        "claim-bad-confidence":
            lambda d: d["claims"][0].update(confidence="totally-sure"),
        "section-missing": lambda d: d["sections"].pop("voice"),
        "quotes-key-removed": lambda d: d["sections"].pop("quotable_moments"),
        "project-no-outcome":
            lambda d: d["sections"]["projects"][0].update(outcome=""),
        "project-unknown-source":
            lambda d: d["sections"]["projects"][0].update(sources=["ghost"]),
        "quote-inferred":
            lambda d: d["sections"]["quotable_moments"][0].update(
                confidence="inferred"),
        "quote-unsourced":
            lambda d: d["sections"]["quotable_moments"][0].update(sources=[]),
        "residue-token":
            lambda d: d["claims"][0].update(text="TODO write the real claim"),
    }

    failures = []
    with tempfile.TemporaryDirectory() as root:
        good_path = os.path.join(root, "good.json")
        with open(good_path, "w", encoding="utf-8") as f:
            json.dump(GOOD, f)
        if run_gate(good_path) != 0:
            failures.append("golden-good dossier did not PASS")

        for case, mutate in bad_cases.items():
            data = json.loads(json.dumps(GOOD))
            mutate(data)
            bad_path = os.path.join(root, f"bad-{case}.json")
            with open(bad_path, "w", encoding="utf-8") as f:
                json.dump(data, f)
            if run_gate(bad_path) != 1:
                failures.append(f"bad case '{case}' was not refused")

        # invariant: gutting the claim ledger flips PASS -> FAIL
        data = json.loads(json.dumps(GOOD))
        data["claims"] = []
        inv_path = os.path.join(root, "invariant.json")
        with open(inv_path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        if run_gate(inv_path) != 1:
            failures.append("invariant: emptying claims did not flip to FAIL")

    print()
    if failures:
        for f in failures:
            print(f"SELFTEST FAILURE: {f}")
        print(f"SELFTEST RESULT: FAIL ({len(failures)} problems)")
        return 1
    print(f"SELFTEST RESULT: PASS (1 good, {len(bad_cases)} bad, 1 invariant)")
    return 0


def main():
    args = sys.argv[1:]
    if "--selftest" in args:
        return selftest()
    if len(args) != 1:
        print(__doc__)
        return 2
    return run_gate(args[0])


if __name__ == "__main__":
    sys.exit(main())
