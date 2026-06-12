---
name: persona-research
description: Use when building a personal-brand dossier about a real person before that person's portfolio, resume site, bio, or about-page copy is written — triggers include "gather info about me", "build the about-me dossier", "do persona research", "write me up for the site", or a portfolio project whose copy and design phases have no sourced ABOUT-ME yet. Produces research/ABOUT-ME.md plus a provenance-checked research/about-me.dossier.json that a fail-closed gate verifies. Do not use for fictional characters, company or product brand-voice guides, or generic marketing copy with no real subject to mine.
---

# persona-research

## Overview

persona-research builds a complete, *sourced* dossier on a real person — career narrative,
projects with outcomes, skills, personality, voice, and quotable moments — by mining their
actual record (resume via markitdown, Claude session history, an old codebase, mempalace)
rather than improvising from memory. It produces two artifacts: a human-readable
`research/ABOUT-ME.md` and the machine-checkable `research/about-me.dossier.json` it is
rendered from, gated by `scripts/dossier_gate.py`. The JSON carries per-claim provenance so
fabrication is mechanically refusable instead of merely discouraged.

The documented baseline failure this skill exists to prevent: an unaided agent asked to
write an about-me dossier announced "the file is ready to hand to your copywriter and
designer as-is" while the target directory was **empty** (it never wrote the file), and its
in-message draft fabricated metrics ("20+ frontend teams", "millions of data points
streaming", "scaled to 10x users") and invented an entire signature-quotes section ("I build
the engines others build with") attributed to a subject who never said those words — with
zero provenance distinguishing mined fact from invention.

## When to use

```dot
digraph when {
  entry [shape=doublecircle label="Start"];
  q1 [shape=diamond label="Goal = a dossier about a\nREAL person, to feed copy/\ndesign for their site?"];
  q2 [shape=diamond label="Real sources exist to mine\n(resume, history, old site,\nmemory)?"];
  use [shape=box label="Use persona-research"];
  no [shape=box label="Not this skill\n(fiction / brand voice /\ngeneric copy)"];
  exit [shape=doublecircle label="Proceed"];
  entry -> q1;
  q1 -> q2 [label="yes"];
  q1 -> no [label="no"];
  q2 -> use [label="yes"];
  q2 -> no [label="no, nothing to mine"];
  use -> exit;
}
```

## IRON LAWS

```
1. NO CLAIM WITHOUT A SOURCE — every fact in the dossier names a real mined source recorded
in the registry; an item citing no source, or a source not in the registry, is fabrication
and dossier_gate.py refuses it. A portfolio about a real person that invents details is a
credibility failure that sinks an award submission and embarrasses the subject.

2. NEVER PUT WORDS IN THE SUBJECT'S MOUTH — every quotable line is marked confidence
"verified" and cites a source where the subject actually said or wrote it; the skill never
invents a quote and attributes it to the person. The baseline fabricated a whole
signature-lines section, the fastest way to make a real human read as fake.

3. MINE EVERY DIMENSION; THE RESUME WINS — read the actual sources before composing and fill
all six dimensions; carry at least one resume-typed source and let the resume win when
sources conflict. Skipping the hard dimensions (voice, personality, quotable moments) or
drifting from the canonical record is how dossiers turn generic and wrong.

4. EVERY PROJECT CARRIES A SOURCED OUTCOME — each project states what shipped and what
changed, with provenance, never a bare description and never an invented metric. "Worked on
X" is filler; "shipped X, which did Y" is what juries and hiring managers credit, and
unsourced numbers were the baseline's worst lie.

5. THE GATE IS THE BUILD — the dossier is not done until dossier_gate.py PASSes on the JSON
and ABOUT-ME.md is rendered from that gated data; never claim a deliverable that is not
written to disk and gated. The baseline announced the file was "ready" while the directory
sat empty.
```

Violating the letter of these laws is violating the spirit. "The resume obviously implies
this metric, so I can state it unsourced" is a violation.

## The loop

```dot
digraph loop {
  s0 [shape=doublecircle label="Intake"];
  s1 [shape=box label="1 Build source registry\n(mine resume/history/code/memory)"];
  s2 [shape=box label="2 Extract claims with\nprovenance per dimension"];
  s3 [shape=box label="3 Write about-me.dossier.json"];
  s4 [shape=diamond label="dossier_gate.py PASS?"];
  s5 [shape=box label="4 Render ABOUT-ME.md\nfrom gated JSON"];
  s6 [shape=doublecircle label="Handoff to copy/design"];
  s0 -> s1 -> s2 -> s3 -> s4;
  s4 -> s2 [label="fix unsourced/\nincomplete, re-run"];
  s4 -> s5 [label="yes"];
  s5 -> s6;
}
```

## Mandatory checklist

Announce: **"Using persona-research to build the dossier for [subject]."** Create a TodoWrite
item for EACH stage and complete them in order. Do not advance until the current stage is
done.

```
0. Intake — name the subject and list the real sources available to mine (resume path,
   session-history access, old codebase path, mempalace). If no real source exists, STOP —
   this is the wrong skill.

1. Source registry — actually read each source (resume via markitdown; history via
   claude-history-ingest / wiki-agent; old codebase via grep/read; mempalace via search).
   Record each as {id, type, ref} in the dossier's sources[]. At least one type "resume".

2. Claim extraction — for each of the six dimensions (career_narrative, projects, skills,
   personality, voice, quotable_moments) extract items, each citing >=1 source id and a
   confidence (verified | reported | inferred). Quotes must be verbatim and "verified".
   Build the master claims[] ledger the same way.

3. Write JSON — write research/about-me.dossier.json with subject, sources, sections, claims.

4. Gate — run `python3 scripts/dossier_gate.py research/about-me.dossier.json`. Paste the
   literal result. Fix every FAIL (unsourced claim, missing dimension, invented quote,
   outcome-less project) and re-run until DOSSIER GATE: PASS.

5. Render + handoff — render research/ABOUT-ME.md from the gated JSON in full natural prose
   (claims become readable narrative; provenance is retained in the JSON). State what the
   copywriter and designer get and which claims are "inferred" so they handle them with care.
```

## Quick reference

| Check | Rule |
|---|---|
| C1 structure | subject, sources, sections, claims present with the right shapes |
| C2 sources | each source has id/type/ref, ids unique, >=1 type "resume" (IRON LAW 3) |
| C3 sections | all six required sections present, each a non-empty list (IRON LAW 3) |
| C4 provenance | every claim/narrative/skill/personality/voice item cites a registered source (IRON LAW 1) |
| C5 quotes | every quotable moment is "verified" and sourced (IRON LAW 2) |
| C6 outcomes | every project states a non-empty, sourced outcome (IRON LAW 4) |
| C7 residue | no fabrication/placeholder tokens anywhere (IRON LAW 5) |

`python3 scripts/dossier_gate.py research/about-me.dossier.json` — exit 0 PASS, 1 FAIL, 2 load
error. `--selftest` proves the engine refuses duds.

## Common rationalizations — STOP

| Excuse | Reality |
|---|---|
| "The resume implies it, I can state the number unsourced." | If no source says it, it is invented. Cite a source or cut it (IRON LAW 1). |
| "These signature lines really sound like them." | A quote the subject never said is a lie with their name on it. Verbatim + verified only (IRON LAW 2). |
| "I know enough about this person to write it from memory." | The baseline wrote from memory and fabricated metrics and quotes. Mine the real sources first (IRON LAW 3). |
| "Listing the project is enough; the impact is obvious." | "Worked on X" is filler and obvious impact is unsourced impact. State a sourced outcome (IRON LAW 4). |
| "The prose is great, I'll skip the JSON and the gate." | Prose hides unsourced claims. Not done until dossier_gate.py PASSes (IRON LAW 5). |
| "I described the file; close enough to writing it." | The baseline said "ready" over an empty directory. Write it to disk and gate it (IRON LAW 5). |

## Red flags — you are rationalizing, start over

- You are drafting ABOUT-ME.md prose and no about-me.dossier.json exists yet -> stage 3.
- A claim, project, or quote has no source id, or cites an id not in sources[] -> stage 2.
- A quotable moment is confidence "inferred" or "reported" instead of "verified" -> stage 2.
- A dimension (voice, personality, quotable_moments) is empty because it was "hard" -> stage 1.
- You are about to report the dossier "done" without a pasted DOSSIER GATE: PASS line -> stage 4.

## Reference files

- `scripts/dossier_gate.py` — the fail-closed dossier engine (`--selftest` included).
- `evals/evals.json` — RED-GREEN behavioral evals (the baseline fabrications this skill refuses).
