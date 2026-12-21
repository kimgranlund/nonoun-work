#!/usr/bin/env python3
"""guidelines-ledger — validate the brand-guidelines elicitation choice-ledger (well-formed by construction).

The `/brand-elicit` loop walks the six brand domains; for each it crosses two of the seven exploration
axes into a 2×2, the designer picks a quadrant (A/B/C/D) + comments, and the chosen "design move" is
appended to a **choice-ledger** — the cumulative state the assembler later compiles into corpus docs. This
gate keeps that ledger well-formed by construction (the score-record / assess-record discipline): a malformed
choice is rejected at write time, not discovered at assembly. It also computes coverage, **assembles** the
ledger into corpus docs, and **projects a brand-spec card** for the optional brand-decomposer grading seam.

The six domains + seven axes MIRROR `design-skills:brand-decomposer` (the `nonoun-skills` marketplace — a
parallel skill in a separate repo, NOT a dependency — brand-forge MAKES, brand-decomposer GRADES); they
are restated here as stable vocabulary, not imported. The
`card` projection targets brand-decomposer's documented `*.brand.json` shape so it can be GRADED there
(`brand-spec-check.py lint <card>`) when installed — best-effort to that shape, not a hard contract.

Usage:
  guidelines-ledger validate <ledger.json>                                       # exit 1 on any malformed entry
  guidelines-ledger coverage <ledger.json>                                       # per-domain progress, open decisions, deferrals, frontier
  guidelines-ledger coherence <ledger.json> [--domain <d>] [--strict]            # prior commitments + edges + contradictions
  guidelines-ledger assemble <ledger.json> --out <corpus> [--flat] [--apply]     # ledger → corpus docs (dry-run default)
  guidelines-ledger card <ledger.json> [--idea "..."] [-o <out.json>]            # project a brand-spec card (brand-decomposer seam)
  guidelines-ledger template | schema | selftest
Stdlib only; Python 3.8+.
"""
import json
import os
import re
import sys

DOMAINS = ("mark", "voice", "color", "type", "expression", "governance")
AXES = ("functional-expressive", "product-led-human-led", "quiet-loud", "literal-metaphorical",
        "restraint-loudness", "institutional-conversational", "systematic-organic")
QUADRANTS = ("A", "B", "C", "D")
# the brand-decomposer relationship vocabulary, for the optional coherence graph
RELATIONSHIPS = ("supports", "expresses", "constrains", "contradicts", "exemplifies", "prohibits",
                 "specializes", "inherits_from", "applies_to_surface", "derived_from")
MOVE_REQUIRED = ("move", "rationale", "expected_effect")
SEVERITIES = ("must", "should", "may")
# an entry's optional `proof`: the rendered artwork the designer chose (the-loop.md § Rendered comparison mode)
PROOF_FIELDS = {"id": "stable proof id, <entry id>-<quadrant>-v<revision>", "revision": "integer >= 1",
                "artifact": "path or link to the kept rendering", "text": "its readable text equivalent",
                "from": "earlier proof ids this one revises or blends (optional)"}
# domain → corpus layer the assembler writes it into (the design's domain↦layer map)
LAYER_OF = {"mark": "03-identity", "voice": "05-voice", "color": "04-expression",
            "type": "04-expression", "expression": "04-expression", "governance": "07-guidelines"}
# Each domain's capture spec: the sub-decisions a complete treatment resolves or explicitly defers
# (the drill-down map in skills/brand-guidelines/references/the-loop.md, which lists the same keys).
CAPTURE_SPEC = {
    "mark": ("construction", "lockups", "clear-space", "minimum-size", "color-versions", "misuse"),
    "voice": ("register", "vocabulary", "tone-by-context", "mechanics", "naming", "misuse"),
    "color": ("roles", "meaning", "ratios", "light-dark", "contrast-accessibility", "product-vs-marketing",
              "misuse"),
    "type": ("families", "hierarchy", "pairing", "product-ui", "accessibility", "misuse"),
    "expression": ("layout", "photography", "illustration", "iconography", "motion", "product-ui", "dataviz",
                   "social", "marketing", "packaging", "environmental", "co-branding"),
    "governance": ("ownership", "approval", "contribution", "versioning", "exceptions", "review-cadence"),
}
# A domain's progress, in order. An entry without `resolves` sets the direction only, so an older ledger
# (written before progress tracking) reports each domain with a live choice as `direction chosen`.
STATES = ("absent", "direction chosen", "in development", "specified", "verified")
DEFAULT_CORPUS = "brand-corpus"  # the catalog default corpus root (matches /brand-corpus-export, /brand-stack)
DEFAULT_LEDGER = os.path.join(DEFAULT_CORPUS, "00-sources", "guidelines-elicitation.json")


def _text(v):
    """True for a nonblank string: null, a boolean, a number or a container is never text."""
    return isinstance(v, str) and bool(v.strip())


def _proof_ok(e):
    """True when an entry has no proof, or a proof with its artifact and text equivalent."""
    pf = e.get("proof")
    return pf is None or (isinstance(pf, dict) and _text(pf.get("artifact")) and _text(pf.get("text")))


def _evidence_ok(ev):
    return (isinstance(ev, list) and bool(ev)
            and all(isinstance(x, dict) and _text(x.get("application")) and _text(x.get("link")) for x in ev))


def _validate_entry(e, i, ids):
    p = []

    def bad(msg):
        p.append(f"entries[{i}]: {msg}")

    if not isinstance(e, dict):
        return [f"entries[{i}]: not an object"]
    if not e.get("id"):
        bad("missing `id`")
    if e.get("domain") not in DOMAINS:
        bad(f"`domain` must be one of {DOMAINS}, got {e.get('domain')!r}")
    if not isinstance(e.get("round"), int) or e.get("round", 0) < 1:
        bad("`round` must be an integer ≥ 1")
    axes = e.get("axes")
    if not (isinstance(axes, list) and len(axes) == 2 and len(set(axes)) == 2 and all(a in AXES for a in axes)):
        bad(f"`axes` must be two distinct values from {AXES}, got {axes!r}")
    presented = e.get("presented", list(QUADRANTS))
    if not (isinstance(presented, list) and presented and all(q in QUADRANTS for q in presented)):
        bad(f"`presented` must be a non-empty subset of {QUADRANTS}, got {presented!r}")
        presented = list(QUADRANTS)
    if e.get("chosen") not in presented:
        bad(f"`chosen` ({e.get('chosen')!r}) must be one of the presented quadrants {presented}")
    move = e.get("move")
    if not isinstance(move, dict):
        bad("`move` (the chosen design-move) is required and must be an object")
    else:
        for k in MOVE_REQUIRED:
            if not _text(move.get(k)):
                bad(f"`move.{k}` is required and must be a nonblank string")
        conf = move.get("confidence")
        if conf is not None and not (isinstance(conf, (int, float)) and 0.0 <= conf <= 1.0):
            bad(f"`move.confidence` must be in [0,1], got {conf!r}")
        sev = move.get("severity")
        if sev is not None and sev not in SEVERITIES:
            bad(f"`move.severity` must be one of {SEVERITIES} if present, got {sev!r}")
        ev = move.get("exemplar_evidence", [])
        if ev and not (isinstance(ev, list) and all(isinstance(x, dict) and x.get("brand") for x in ev)):
            bad("`move.exemplar_evidence[]` entries each need at least a `brand`")
    contribs = e.get("contributors")
    if not (isinstance(contribs, list) and contribs):
        bad("`contributors` is required and non-empty (who shaped this choice)")
    else:
        for j, c in enumerate(contribs):
            if not (isinstance(c, dict) and c.get("who") and c.get("role") and c.get("date")):
                bad(f"contributors[{j}] needs `who`, `role`, `date`")
    res = e.get("resolves")
    spec = CAPTURE_SPEC.get(e.get("domain"), ())
    if res is not None and not (isinstance(res, list) and res and all(r in spec for r in res)):
        bad(f"`resolves` must be a non-empty list of {e.get('domain')!r} capture-spec decisions {spec}, got {res!r}")
    proof = e.get("proof")
    if proof is not None:
        if not isinstance(proof, dict):
            bad("`proof` must be an object {id, revision, artifact, text, from}")
        else:
            if not (isinstance(proof.get("id"), str) and proof["id"].strip()):
                bad("`proof.id` is required: the stable id of the rendered proof the designer chose")
            rv = proof.get("revision")
            if not (isinstance(rv, int) and not isinstance(rv, bool) and rv >= 1):
                bad(f"`proof.revision` must be an integer >= 1, got {rv!r}")
            for k in ("artifact", "text"):
                if not _text(proof.get(k)):
                    bad(f"`proof.{k}` must be a nonblank string (the kept rendering and its text equivalent)")
            frm = proof.get("from", [])
            if not (isinstance(frm, list) and all(isinstance(x, str) and x.strip() for x in frm)):
                bad(f"`proof.from` must be a list of earlier proof ids, got {frm!r}")
            elif proof.get("id") in frm:
                bad(f"`proof.from` names the proof's own id {proof.get('id')!r}")
    sup = e.get("supersedes")
    if sup is not None and sup not in ids:
        bad(f"`supersedes` ({sup!r}) does not reference an earlier entry id")
    return p


def validate(ledger):
    """Return a list of problems ([] = valid). Validates the whole choice-ledger."""
    p = []
    if not isinstance(ledger, dict):
        return ["ledger is not a JSON object"]
    for k in ("brand", "created"):
        if not _text(ledger.get(k)):
            p.append(f"ledger `{k}` is required and must be a nonblank string")
    entries = ledger.get("entries")
    if not isinstance(entries, list):
        return p + ["`entries` must be a list"]
    seen, by_id, proof_ids = set(), {}, set()
    for i, e in enumerate(entries):
        prior_ids = set(seen)  # supersedes may only point at an EARLIER entry
        p += _validate_entry(e, i, prior_ids)
        eid = e.get("id") if isinstance(e, dict) else None
        if eid in seen:
            p.append(f"entries[{i}]: duplicate id {eid!r}")
        pid = e.get("proof", {}).get("id") if isinstance(e, dict) and isinstance(e.get("proof"), dict) else None
        if isinstance(pid, str) and pid:
            if pid in proof_ids:
                p.append(f"entries[{i}]: duplicate proof id {pid!r} (a revised proof takes a new id)")
            proof_ids.add(pid)
        if eid:
            seen.add(eid)
            by_id.setdefault(eid, e)
    deferrals = ledger.get("deferrals", [])
    if not isinstance(deferrals, list):
        p.append("`deferrals` must be a list")
        deferrals = []
    for i, d in enumerate(deferrals):
        if not (isinstance(d, dict) and d.get("domain") in DOMAINS):
            p.append(f"deferrals[{i}]: needs a `domain` in {DOMAINS}")
            continue
        if d.get("decision") not in CAPTURE_SPEC[d["domain"]]:
            p.append(f"deferrals[{i}]: `decision` must be one of {CAPTURE_SPEC[d['domain']]}, got {d.get('decision')!r}")
        for k in ("reason", "who", "date"):
            if not _text(d.get(k)):
                p.append(f"deferrals[{i}]: `{k}` must be a nonblank string (a deferral states why)")
    verifs = ledger.get("verifications", [])
    if not isinstance(verifs, list):
        p.append("`verifications` must be a list")
        verifs = []
    for i, v in enumerate(verifs):
        if not (isinstance(v, dict) and v.get("domain") in DOMAINS):
            p.append(f"verifications[{i}]: needs a `domain` in {DOMAINS}")
            continue
        covers = v.get("covers")
        if not (isinstance(covers, list) and covers):
            p.append(f"verifications[{i}]: `covers` must list the entry ids the application checked")
        else:
            for c in covers:
                if not (c in by_id and isinstance(by_id[c], dict) and by_id[c].get("domain") == v["domain"]):
                    p.append(f"verifications[{i}]: covers {c!r}, which is not a {v['domain']!r} entry id")
        if not _evidence_ok(v.get("evidence")):
            p.append(f"verifications[{i}]: `evidence` must be a non-empty list of {{application, link}}, each a "
                     "nonblank string (verified needs linked evidence of an application)")
        for k in ("who", "date"):
            if not _text(v.get(k)):
                p.append(f"verifications[{i}]: `{k}` must be a nonblank string")
    refs_ok = set(DOMAINS) | seen
    for i, edge in enumerate(ledger.get("graph", []) or []):
        if not (isinstance(edge, dict) and edge.get("from") and edge.get("to")
                and edge.get("relationship") in RELATIONSHIPS):
            p.append(f"graph[{i}]: needs `from`, `to`, and a `relationship` in {RELATIONSHIPS}")
            continue
        for end in ("from", "to"):
            if edge[end] not in refs_ok:
                p.append(f"graph[{i}].{end} ({edge[end]!r}) must be a domain or an existing entry id")
    return p


def _template():
    return {
        "brand": "<brand>", "created": "<YYYY-MM-DD>",
        "entries": [{
            "id": "color-r1", "domain": "color", "round": 1,
            "axes": ["functional-expressive", "restraint-loudness"],
            "presented": ["A", "B", "C", "D"], "chosen": "B",
            "comment": "yes, but warmer — terracotta not blue",
            "move": {
                "move": "A signature accent on a near-neutral base — one hot color used sparingly as the brand's 'tell'",
                "rationale": "Lets the foundation's 'quiet confidence' read while still owning one ownable color",
                "expected_effect": "Recognition at a glance without shouting; contrast headroom for accessibility",
                "severity": "should",
                "exemplar_evidence": [{"brand": "Stripe", "what": "accent on white", "why_cited": "restrained-expressive at scale"}],
                "confidence": 0.8},
            "contributors": [{"who": "designer", "role": "chooser", "date": "<YYYY-MM-DD>"},
                             {"who": "brand-guidelines", "role": "proposer", "date": "<YYYY-MM-DD>"}],
            "supersedes": None}],
        "graph": [{"from": "color-r1", "to": "expression", "relationship": "constrains"}],
    }


def live_entries(ledger):
    """Entries not superseded — a revision replaces the entry its `supersedes` names; only live choices assemble."""
    entries = [e for e in ledger.get("entries", []) if isinstance(e, dict)]
    superseded = {e.get("supersedes") for e in entries if e.get("supersedes")}
    return [e for e in entries if e.get("id") not in superseded]


def _state_by_progress(info):
    """The progress rule: direction, then sub-decisions resolved or deferred, then linked verification."""
    if not info["choices"]:
        return "in development" if info["resolved"] or info["deferred"] else "absent"
    if info["open"]:
        return "in development" if info["resolved"] or info["deferred"] else "direction chosen"
    return "verified" if info["verification"] == "current" else "specified"


def _covers_every_live(mine_ids, covers):
    """A verification is current only when it covers every live entry of its domain (the-loop.md § Stale)."""
    return mine_ids <= set(covers)


def coverage(ledger, state_rule=_state_by_progress, covers_rule=_covers_every_live):
    """Per-domain progress over the six domains. Each domain reports its live-choice count, its state (STATES),
    the capture-spec decisions resolved, deferred (with reasons) and still open, its verification:
    `none`, `current` (its `covers` holds every live entry of the domain), `stale` (a covered entry was
    superseded, or a live entry was added that it does not cover) or `premature` (the domain is not specified),
    and the proof each live choice records. A malformed verification, or any verification of a domain whose live
    choice has an incomplete proof, counts as no verification, so a caller that skips `validate` cannot read
    `verified` from it."""
    live = live_entries(ledger)
    live_ids = {e.get("id") for e in live}
    out = {}
    for d in DOMAINS:
        mine = [e for e in live if e.get("domain") == d]
        resolved = [k for k in CAPTURE_SPEC[d] if any(k in (e.get("resolves") or []) for e in mine)]
        reasons = {}
        for df in ledger.get("deferrals", []) or []:
            if isinstance(df, dict) and df.get("domain") == d and df.get("decision") not in resolved:
                reasons[df.get("decision")] = df.get("reason", "")  # a later deferral of the same decision wins
        deferred = [{"decision": k, "reason": reasons[k]} for k in CAPTURE_SPEC[d] if k in reasons]
        open_ = [k for k in CAPTURE_SPEC[d] if k not in resolved and k not in reasons]
        verifs = [v for v in ledger.get("verifications", []) or [] if isinstance(v, dict) and v.get("domain") == d
                  and _text(v.get("who")) and _text(v.get("date")) and _evidence_ok(v.get("evidence"))
                  and all(_proof_ok(e) for e in mine)]
        mine_ids = {e.get("id") for e in mine}
        unsuperseded = [v for v in verifs if all(c in live_ids for c in v.get("covers", []))]
        current = [v for v in unsuperseded if covers_rule(mine_ids, v.get("covers", []))]
        info = {"choices": len(mine), "resolved": resolved, "deferred": deferred, "open": open_,
                "verification": "current" if current else "stale" if verifs else "none",
                "evidence": [x for v in current for x in v.get("evidence", [])],
                "proofs": [{"entry": e.get("id"), "id": e["proof"].get("id"), "revision": e["proof"].get("revision"),
                            "artifact": e["proof"].get("artifact"), "from": e["proof"].get("from", [])}
                           for e in mine if isinstance(e.get("proof"), dict)]}
        info["state"] = state_rule(info)
        if unsuperseded and info["state"] not in ("specified", "verified"):
            info["verification"] = "premature"
        out[d] = info
    return out


def coherence(ledger, domain=None):
    """The mechanized half of cross-domain coherence: compute the prior commitments + graph edges that should
    inform framing a domain's 2×2 (or the whole picture), and surface `contradicts` edges to resolve. The
    loop READS this before framing options; resolution stays the model's/designer's judgment (it informs,
    it doesn't railroad). Returns {commitments, edges, contradictions}."""
    live = live_entries(ledger)
    by_id = {e.get("id"): e for e in live}
    edges = ledger.get("graph", []) or []

    def touches(ref):
        if not domain or ref == domain:
            return not domain or ref == domain
        e = by_id.get(ref)
        return bool(e and e.get("domain") == domain)

    commitments = [{"domain": e.get("domain"), "id": e.get("id"), "move": e.get("move", {}).get("move", ""),
                    "axes": e.get("axes", []), "chosen": e.get("chosen")}
                   for e in live if not (domain and e.get("domain") == domain)]
    rel_edges = [g for g in edges if (not domain) or touches(g.get("from")) or touches(g.get("to"))]
    contradictions = [g for g in edges if g.get("relationship") == "contradicts"]
    return {"commitments": commitments, "edges": rel_edges, "contradictions": contradictions}


def _convention(out):
    """Detect the corpus convention at `out` so assembly never creates a mixed corpus (the never-mix rule)."""
    flat = folder = False
    if os.path.isdir(out):
        for name in os.listdir(out):
            if re.match(r"^\d\d-[a-z][a-z0-9-]*--.+\.md$", name):
                flat = True
            elif re.match(r"^\d\d-[a-z][a-z0-9-]*$", name) and os.path.isdir(os.path.join(out, name)):
                folder = True
    return "mixed" if (flat and folder) else "flat" if flat else "folder" if folder else "empty"


def _doc_path(out, domain, flat):
    layer = LAYER_OF[domain]
    return os.path.join(out, f"{layer}--{domain}.md") if flat else os.path.join(out, layer, f"{domain}.md")


def _render_domain_doc(domain, entries, sources_ref, progress=None):
    """Deterministic ledger → corpus doc: provenance frontmatter + each live choice as a typed rule."""
    seen, contribs = set(), []
    for e in entries:
        for c in e.get("contributors", []):
            k = (c.get("who"), c.get("role"))
            if k not in seen:
                seen.add(k)
                contribs.append(c)
    out = ["---", "contributors:"]
    for c in contribs:
        out.append(f'  - {{who: "{c.get("who")}", role: {c.get("role")}, date: {c.get("date")}}}')
    out += [f"sources: [{sources_ref}]", "---", "",
            f"# {domain.capitalize()}", "",
            f"> Assembled by `/brand-elicit` from {len(entries)} choice(s); each rule traces to a ledger entry.", ""]
    if progress:
        out.append(f"**Status:** {progress['state']}; verification {progress['verification']}.")
        out.append(f"**Open decisions:** {', '.join(progress['open']) or '(none)'}")
        out.append("")
    for e in entries:
        m = e.get("move", {})
        out.append(f"## {m.get('move', '(move)')}  ({m.get('severity', 'should')})")
        out.append(f"**Why:** {m.get('rationale', '')}  **Effect:** {m.get('expected_effect', '')}")
        for ev in m.get("exemplar_evidence", []) or []:
            out.append(f"Like: {ev.get('brand', '')} — {ev.get('what', '')} ({ev.get('why_cited', '')}).")
        if e.get("comment"):
            out.append(f"_Designer note:_ {e['comment']}")
        pf = e.get("proof") if isinstance(e.get("proof"), dict) else None
        ptrace = f" · proof:{pf.get('id')} r{pf.get('revision')}" if pf else ""
        out.append(f"_[{' × '.join(e.get('axes', []))} · chose {e.get('chosen')} · round {e.get('round')} · ledger:{e.get('id')}{ptrace}]_")
        if pf:
            out.append(f"Proof: {pf.get('artifact')} ({pf.get('text')})"
                       + (f"; earlier: {', '.join(pf.get('from', []))}" if pf.get("from") else ""))
        out.append("")
    if progress and progress["deferred"]:
        out.append("## Deferred decisions")
        out += [f"- {x['decision']}: {x['reason']}" for x in progress["deferred"]]
        out.append("")
    if progress and progress["evidence"]:
        out.append("## Verified in application")
        out += [f"- {x['application']}: {x['link']}" for x in progress["evidence"]]
        out.append("")
    return "\n".join(out) + "\n"


def _is_elicited(path):
    """True if `path` is a doc THIS assembler produced (safe to overwrite idempotently), not hand-authored: it
    carries the assembler's own quote line. A hand-written doc that only mentions the phrase does not count."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return any(line.startswith("> Assembled by `/brand-elicit` from ") for line in fh)
    except OSError:
        return False


def assemble(ledger, out, ledger_path, flat=False, apply=False, force=False, log=print):
    """Compile the live choice-ledger into per-domain corpus docs (provenance-traced). Dry-run unless apply.
    NON-DESTRUCTIVE: overwrites only a doc this assembler previously wrote (idempotent re-assembly) or under
    `force`; a hand-authored doc at the canonical name is never clobbered — the elicited version is written to
    a flagged `<name>.elicited.md` sibling instead. Every target is settled before the first write: when that
    sibling is hand-authored too, the whole assembly is refused with the conflict named, the same in a dry run and
    under `apply`, and nothing is written. Returns [(path, rule_count)], or None when refused (a mixed corpus or a
    conflict)."""
    conv = _convention(out)
    if conv == "mixed":
        log(f"assemble: '{out}' is a MIXED corpus (both flat and folder layers) — reconcile with corpus-migrate first")
        return None
    flat_mode = flat or conv == "flat"
    rel = os.path.relpath(ledger_path, out)  # so corpus-provenance can resolve `sources:` back to the ledger
    sources_ref = rel if not rel.startswith("..") else f"00-sources/{os.path.basename(ledger_path)}"
    plan, conflicts, written, cov = [], [], [], coverage(ledger)
    for d in DOMAINS:
        es = [e for e in live_entries(ledger) if e.get("domain") == d]
        if not es:
            continue
        canon = _doc_path(out, d, flat_mode)
        if force or not os.path.lexists(canon) or _is_elicited(canon):
            target, redirected = canon, False
        else:  # a hand-authored doc holds the canonical name — don't clobber it
            target, redirected = canon[:-3] + ".elicited.md", True
            if os.path.lexists(target) and not _is_elicited(target):  # nor the sibling, if it is hand-authored
                conflicts.append((canon, target))
        plan.append((d, es, canon, target, redirected))
    if conflicts:
        for canon, target in conflicts:
            log(f"assemble: conflict: {os.path.relpath(target, out)} is hand-authored, and so is {os.path.relpath(canon, out)}; "
                "neither is overwritten")
        log("assemble: refused, nothing written: move or merge the hand-authored sibling, then run again "
            "(--force replaces the canonical document instead)")
        return None
    for d, es, canon, target, redirected in plan:
        if apply:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            open(target, "w", encoding="utf-8").write(_render_domain_doc(d, es, sources_ref, cov[d]))
        note = (f"  (canonical {os.path.relpath(canon, out)} is hand-authored — not overwriting; --force to replace)"
                if redirected else "")
        log(f"  {'wrote' if apply else 'would write'} {os.path.relpath(target, out)} ({len(es)} rule(s), "
            f"{cov[d]['state']}){note}")
        written.append((target, len(es)))
    log(f"assemble: {len(written)} domain doc(s) {'written to' if apply else 'planned for'} {out} "
        f"({'flat' if flat_mode else 'folder'} convention){'' if apply else ' — dry run; pass --apply to write'}")
    return written


def project_card(ledger, idea=None):
    """Project the live ledger into a brand-spec card matching `design-skills:brand-decomposer`'s
    (`nonoun-skills` marketplace) documented `*.brand.json` shape — for the optional grading seam.
    Each chosen design-move becomes a typed `rule`
    (truth `proposed`: the designer chose it; evidence points back at the ledger entry, so it's traced). The
    brand idea comes from `--idea` (the foundation); concrete tokens/contrast are left empty — the elicitation
    captures directional rules, not hex values, and brand-decomposer will honestly flag that incompleteness."""
    rules = []
    for e in live_entries(ledger):
        m = e.get("move", {})
        conf = m.get("confidence", 0.8)
        rules.append({
            "id": e.get("id"),
            "domain": e.get("domain"),
            "statement": m.get("move", ""),
            "severity": m.get("severity", "should"),
            "evidence": [{"deck_id": "guidelines-elicitation", "slide_id": e.get("id"), "confidence": conf}],
            "confidence": conf,
            "truth": "proposed",
        })
    return {
        "brand": ledger.get("brand", "<brand>"),
        "strategy": {
            "brand_idea": idea or "<from 01-foundation — pass --idea to embed the brand idea for axis-A grading>",
            "meaning_chain": ["idea", "voice", "mark", "color", "type", "expression", "apps"],
        },
        "domains": {d: {} for d in DOMAINS},
        "tokens": [],
        "rules": rules,
        "examples": [],
        "surfaces": [],
        "color_pairs": [],
    }


def selftest():
    fails = []

    def expect(c, m):
        if not c:
            fails.append(m)

    good = _template()
    good["brand"], good["created"] = "Acme", "2026-06-20"
    good["entries"][0]["contributors"][0]["date"] = "2026-06-20"
    good["entries"][0]["contributors"][1]["date"] = "2026-06-20"
    expect(validate(good) == [], f"a well-formed ledger failed: {validate(good)}")

    def broken(mut):
        import copy
        g = copy.deepcopy(good)
        mut(g)
        return validate(g)

    expect(broken(lambda g: g["entries"][0].update(domain="branding")), "bad domain not caught")
    expect(broken(lambda g: g["entries"][0].update(chosen="E")), "chosen outside presented not caught")
    expect(broken(lambda g: g["entries"][0].update(axes=["quiet-loud"])), "single-axis 2×2 not caught")
    expect(broken(lambda g: g["entries"][0].update(axes=["nope", "quiet-loud"])), "unknown axis not caught")
    expect(broken(lambda g: g["entries"][0]["move"].pop("rationale")), "missing move.rationale not caught")
    expect(broken(lambda g: g["entries"][0]["move"].update(confidence=1.5)), "out-of-band confidence not caught")
    expect(broken(lambda g: g["entries"][0].update(contributors=[])), "empty contributors not caught")
    expect(broken(lambda g: g["entries"][0].update(supersedes="ghost")), "dangling supersedes not caught")
    expect(broken(lambda g: g["entries"].append(g["entries"][0])), "duplicate id not caught")
    expect(broken(lambda g: g["graph"][0].update(relationship="vibes")), "bad graph relationship not caught")
    # a legitimate supersession (a later entry revises an earlier one) passes
    rev = _template()["entries"][0]
    rev["id"], rev["supersedes"], rev["round"] = "color-r2", "color-r1", 2
    rev["contributors"][0]["date"] = rev["contributors"][1]["date"] = "2026-06-20"
    g2 = json.loads(json.dumps(good))
    g2["entries"].append(rev)
    expect(validate(g2) == [], f"a legitimate supersession failed: {validate(g2)}")
    # progress: one live choice sets the color direction only; it does not finish the domain
    def one_choice_problems(cov):
        probs = []
        if cov["color"]["state"] != "direction chosen":
            probs.append(f"one-choice color is {cov['color']['state']!r}, not 'direction chosen'")
        if cov["color"]["open"] != list(CAPTURE_SPEC["color"]):
            probs.append(f"one-choice color open decisions {cov['color']['open']!r} != the capture spec")
        if cov["voice"]["state"] != "absent" or cov["voice"]["choices"] != 0:
            probs.append("an empty domain (voice) is not absent")
        return probs

    expect(one_choice_problems(coverage(good)) == [], f"one-choice fixture: {one_choice_problems(coverage(good))}")
    # negative control: the old rule (any live choice resolves the domain) must fail the same check
    old_rule = lambda info: "resolved" if info["choices"] else "absent"  # noqa: E731
    expect(one_choice_problems(coverage(good, state_rule=old_rule)) != [],
           "negative control: the old one-choice-resolves rule passed the progress check")
    # an older ledger (no `resolves`, `deferrals`, `verifications`) validates and maps to direction chosen
    expect(not any(k in good for k in ("deferrals", "verifications"))
           and not any("resolves" in e for e in good["entries"]), "the older-ledger fixture carries new keys")
    expect(coverage(g2)["color"]["state"] == "direction chosen" and coverage(g2)["color"]["choices"] == 1,
           "an older ledger with a supersession did not map color to direction chosen")
    import contextlib
    import io
    import tempfile as _tf
    with _tf.TemporaryDirectory(prefix="guidelines-coverage-selftest-") as td:
        lp0 = os.path.join(td, "ledger.json")
        json.dump(good, open(lp0, "w"))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["coverage", lp0])
        txt0 = buf.getvalue()
        expect(rc == 0 and "color        direction chosen" in txt0 and "open: roles, meaning" in txt0
               and "0/6 specified" in txt0 and "frontier: mark, voice, color" in txt0,
               f"coverage CLI did not report color's open decisions: {txt0!r}")
    # partial decisions: a drill-down choice resolves some sub-decisions; the rest stay open
    import copy as _copy
    gp = _copy.deepcopy(good)
    drill = _copy.deepcopy(good["entries"][0])
    drill.update(id="color-r2", round=2, axes=["quiet-loud", "systematic-organic"], resolves=["roles", "ratios"])
    gp["entries"].append(drill)
    expect(validate(gp) == [], f"a drill-down choice with `resolves` failed: {validate(gp)}")
    cp = coverage(gp)["color"]
    expect(cp["state"] == "in development" and cp["resolved"] == ["roles", "ratios"] and "roles" not in cp["open"],
           f"partial decisions mis-reported: {cp}")
    expect(broken(lambda g: g["entries"][0].update(resolves=["kerning"])), "an unknown `resolves` key not caught")
    # a deferral is listed apart, with its reason, and is no longer open; a deferral without a reason is refused
    gd2 = _copy.deepcopy(gp)
    gd2["deferrals"] = [{"domain": "color", "decision": "misuse", "reason": "no misuse cases until launch",
                         "who": "designer", "date": "2026-06-21"}]
    expect(validate(gd2) == [], f"a well-formed deferral failed: {validate(gd2)}")
    cd = coverage(gd2)["color"]
    expect(cd["deferred"] == [{"decision": "misuse", "reason": "no misuse cases until launch"}]
           and "misuse" not in cd["open"] and "misuse" not in cd["resolved"], f"deferral not listed apart: {cd}")
    gbad = _copy.deepcopy(gd2)
    gbad["deferrals"][0]["reason"] = ""
    expect(any("`reason`" in x for x in validate(gbad)), "a deferral without a reason not caught")
    # resolving the rest specifies the domain; a verification with linked evidence makes it verified
    rest = _copy.deepcopy(drill)
    rest.update(id="color-r3", round=3, resolves=["meaning", "light-dark", "contrast-accessibility",
                                                  "product-vs-marketing"])
    gd2["entries"].append(rest)
    expect(coverage(gd2)["color"]["state"] == "specified", f"resolved + deferred did not specify color: "
           f"{coverage(gd2)['color']}")
    gv = _copy.deepcopy(gd2)
    gv["verifications"] = [{"domain": "color", "covers": ["color-r1", "color-r2", "color-r3"],
                            "evidence": [{"application": "launch poster", "link": "06-applications/launch-poster.md"}],
                            "who": "designer", "date": "2026-06-22"}]
    expect(validate(gv) == [], f"a well-formed verification failed: {validate(gv)}")
    expect(coverage(gv)["color"]["state"] == "verified" and coverage(gv)["color"]["verification"] == "current",
           f"a verification with evidence did not verify color: {coverage(gv)['color']}")
    gnoev = _copy.deepcopy(gv)
    gnoev["verifications"][0]["evidence"] = [{"application": "launch poster", "link": ""}]
    expect(any("linked evidence" in x for x in validate(gnoev)), "a verification without a link not caught")
    gcov = _copy.deepcopy(gv)
    gcov["verifications"][0]["covers"] = ["ghost"]
    expect(any("covers 'ghost'" in x for x in validate(gcov)), "a verification covering an unknown id not caught")
    # superseding a covered decision makes the verification stale and drops the domain back to specified
    gs = _copy.deepcopy(gv)
    rev3 = _copy.deepcopy(rest)
    rev3.update(id="color-r4", round=4, supersedes="color-r3")
    gs["entries"].append(rev3)
    expect(validate(gs) == [], f"a supersede after verification failed: {validate(gs)}")
    expect(coverage(gs)["color"]["verification"] == "stale" and coverage(gs)["color"]["state"] == "specified",
           f"a supersede did not mark the verification stale: {coverage(gs)['color']}")
    # a verification on a domain that is not specified does not verify it
    gpre = _copy.deepcopy(gp)
    gpre["verifications"] = [{"domain": "color", "covers": ["color-r1"], "who": "designer", "date": "2026-06-22",
                              "evidence": [{"application": "launch poster", "link": "06-applications/p.md"}]}]
    expect(coverage(gpre)["color"]["state"] == "in development"
           and coverage(gpre)["color"]["verification"] == "premature",
           f"a premature verification verified the domain: {coverage(gpre)['color']}")
    # a new live entry the verification does not cover (no supersede) stales it too; covering it verifies again
    gn = _copy.deepcopy(gv)
    extra = _copy.deepcopy(rest)
    extra.update(id="color-r5", round=5, resolves=["misuse"])
    gn["entries"].append(extra)
    expect(validate(gn) == [], f"an added live entry failed: {validate(gn)}")
    expect(coverage(gn)["color"]["verification"] == "stale" and coverage(gn)["color"]["state"] == "specified",
           f"an uncovered new live entry left the verification current: {coverage(gn)['color']}")
    # negative control: the old rule (covers need only be live) leaves it current, so the check discriminates
    old_covers = lambda mine_ids, covers: True  # noqa: E731
    expect(coverage(gn, covers_rule=old_covers)["color"]["verification"] == "current",
           "negative control: the old covers-are-live rule did not leave the uncovered entry verified")
    gn["verifications"].append({"domain": "color", "covers": ["color-r1", "color-r2", "color-r3", "color-r5"],
                                "evidence": [{"application": "launch poster v2", "link": "06-applications/p2.md"}],
                                "who": "designer", "date": "2026-06-23"})
    expect(coverage(gn)["color"]["state"] == "verified", f"a covering verification did not re-verify: {coverage(gn)['color']}")
    # a proof: the chosen rendering's stable id, revision, kept artifact and text equivalent; a blend keeps
    # the earlier proof ids in `from`, and coverage names the exact proof a resume picks up
    gpf = _copy.deepcopy(good)
    gpf["entries"][0]["proof"] = {"id": "color-r1-B-v2", "revision": 2, "from": ["color-r1-B-v1", "color-r1-C-v1"],
                                  "artifact": "00-sources/proofs/color-r1-B-v2.svg",
                                  "text": "near-neutral base, one terracotta accent at 5% of the area"}
    expect(validate(gpf) == [], f"a well-formed proof failed: {validate(gpf)}")
    expect(coverage(gpf)["color"]["proofs"] == [{"entry": "color-r1", "id": "color-r1-B-v2", "revision": 2,
                                                 "artifact": "00-sources/proofs/color-r1-B-v2.svg",
                                                 "from": ["color-r1-B-v1", "color-r1-C-v1"]}],
           f"coverage did not name the chosen proof: {coverage(gpf)['color']['proofs']}")
    for mut, why in ((lambda q: q.pop("id"), "missing proof.id"), (lambda q: q.update(revision=0), "revision 0"),
                     (lambda q: q.update(text=""), "empty text equivalent"), (lambda q: q.pop("artifact"), "no artifact"),
                     (lambda q: q.update(**{"from": ["color-r1-B-v2"]}), "proof.from naming itself")):
        gbp = _copy.deepcopy(gpf)
        mut(gbp["entries"][0]["proof"])
        expect(validate(gbp) != [], f"a bad proof not caught: {why}")
    gdp = _copy.deepcopy(gpf)
    dup = _copy.deepcopy(gpf["entries"][0])
    dup.update(id="color-r2", round=2)
    gdp["entries"].append(dup)
    expect(any("duplicate proof id" in x for x in validate(gdp)), "a reused proof id not caught")
    with _tf.TemporaryDirectory(prefix="guidelines-proof-selftest-") as td:
        lpf = os.path.join(td, "ledger.json")
        json.dump(gpf, open(lpf, "w"))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            main(["coverage", lpf])
        expect("proof: color-r1 -> color-r1-B-v2 r2" in buf.getvalue() and "earlier: color-r1-B-v1" in buf.getvalue(),
               f"coverage CLI did not name the chosen proof: {buf.getvalue()!r}")
    # proof and evidence text must be nonblank strings: each field alone, set to each wrong value, fails both CLI
    # modes and never reads as verified; a complete Toolbar reference is the positive control
    with _tf.TemporaryDirectory(prefix="guidelines-evidence-selftest-") as td:
        for rel, body in (("00-sources/proofs/color-r1-B-v1.svg", "<svg/>\n"), ("06-applications/toolbar.md", "# Toolbar\n")):
            os.makedirs(os.path.dirname(os.path.join(td, rel)), exist_ok=True)
            with open(os.path.join(td, rel), "w", encoding="utf-8") as fh:
                fh.write(body)
        tb = _copy.deepcopy(good)
        tb["entries"][0].update(resolves=list(CAPTURE_SPEC["color"]), proof={
            "id": "color-r1-B-v1", "revision": 1, "artifact": "00-sources/proofs/color-r1-B-v1.svg",
            "text": "near-neutral base, one terracotta accent"})
        tb["verifications"] = [{"domain": "color", "covers": ["color-r1"], "who": "designer", "date": "2026-12-20",
                                "evidence": [{"application": "Toolbar", "link": "06-applications/toolbar.md"}]}]
        lt = os.path.join(td, "ledger.json")

        def cli(mode, led):
            with open(lt, "w", encoding="utf-8") as fh:
                json.dump(led, fh)
            o = io.StringIO()
            with contextlib.redirect_stdout(o), contextlib.redirect_stderr(io.StringIO()):
                return main([mode, lt]), o.getvalue()

        verified = "color        verified"
        rc, txt = cli("coverage", tb)
        expect(cli("validate", tb)[0] == 0 and rc == 0 and verified in txt and "verification current" in txt,
               f"a complete Toolbar reference did not verify color: {txt!r}")
        fields = {"proof.artifact": lambda g: (g["entries"][0]["proof"], "artifact"),
                  "proof.text": lambda g: (g["entries"][0]["proof"], "text"),
                  "verification.who": lambda g: (g["verifications"][0], "who"),
                  "verification.date": lambda g: (g["verifications"][0], "date"),
                  "evidence.application": lambda g: (g["verifications"][0]["evidence"][0], "application"),
                  "evidence.link": lambda g: (g["verifications"][0]["evidence"][0], "link")}
        for fname, at in fields.items():
            for wrong in (None, False, True, 7, ["x"], {"x": "y"}, " \t\n"):
                gm = _copy.deepcopy(tb)
                rec, key = at(gm)
                rec[key] = wrong
                for mode in ("validate", "coverage"):
                    rc, txt = cli(mode, gm)
                    expect(rc == 1 and "verified" not in txt and "PASS" not in txt,
                           f"{fname}={wrong!r}: {mode} exited {rc} with {txt!r}")
                expect(coverage(gm)["color"]["state"] == "specified",
                       f"{fname}={wrong!r}: coverage() without validate reported {coverage(gm)['color']['state']}")
        # the ledger's own text, a move's and a deferral's follow the same rule; `tb` with a deferral is the control
        df = _copy.deepcopy(tb)
        df["deferrals"] = [{"domain": "mark", "decision": "misuse", "reason": "no cases yet", "who": "designer", "date": "2026-12-20"}]
        expect(cli("validate", df)[0] == 0 and cli("coverage", df)[0] == 0, f"the text-field control ledger failed: {validate(df)}")
        fields = {"brand": lambda g: (g, "brand"), "created": lambda g: (g, "created")}
        fields.update({f"move.{k}": lambda g, k=k: (g["entries"][0]["move"], k) for k in MOVE_REQUIRED})
        fields.update({f"deferral.{k}": lambda g, k=k: (g["deferrals"][0], k) for k in ("reason", "who", "date")})
        for fname, at in fields.items():
            for wrong in (None, False, True, 7, ["x"], {"x": "y"}, " \t\n"):
                gm = _copy.deepcopy(df)
                rec, key = at(gm)
                rec[key] = wrong
                probs = validate(gm)
                expect(len(probs) == 1 and f"`{fname.replace('deferral.', '')}`" in probs[0] and "nonblank string" in probs[0],
                       f"{fname}={wrong!r}: validate reported {probs}")
                expect(cli("validate", gm)[0] == 1 and cli("coverage", gm)[0] == 1, f"{fname}={wrong!r}: the CLI passed it")
        # a covered choice that changes, or a live choice that is added, stales the Toolbar verification
        for label, extra_keys in (("changed", {"supersedes": "color-r1"}), ("added", {})):
            gt = _copy.deepcopy(tb)
            new = _copy.deepcopy(tb["entries"][0])
            new.pop("proof")
            new.update(id="color-r2", round=2, **extra_keys)
            gt["entries"].append(new)
            rc, txt = cli("coverage", gt)
            expect(rc == 0 and verified not in txt and "verification stale" in txt,
                   f"a {label} choice left the Toolbar verification current: {txt!r}")
    # supersession is honored by live_entries: the revision wins, count stays 1 for color
    expect(len(live_entries(g2)) == 1 and live_entries(g2)[0]["id"] == "color-r2", "supersession not honored in live_entries")
    # assemble: dry-run plans one domain doc; --apply writes a provenance-carrying corpus doc; mixed is refused
    import shutil
    import tempfile
    d = tempfile.mkdtemp(prefix="guidelines-assemble-selftest-")
    try:
        lp = os.path.join(d, "00-sources", "guidelines-elicitation.json")
        os.makedirs(os.path.dirname(lp))
        json.dump(good, open(lp, "w"))
        plan = assemble(good, d, lp, apply=False, log=lambda *_: None)
        expect(plan is not None and len(plan) == 1 and plan[0][1] == 1, "assemble dry-run did not plan exactly the color doc")
        assemble(good, d, lp, apply=True, log=lambda *_: None)
        doc = os.path.join(d, "04-expression", "color.md")
        txt = open(doc).read() if os.path.isfile(doc) else ""
        expect("contributors:" in txt and "sources: [00-sources/guidelines-elicitation.json]" in txt,
               "assembled doc missing provenance frontmatter")
        expect("(should)" in txt and "signature accent" in txt, "assembled doc missing the typed rule")
        expect("**Status:** direction chosen" in txt and "**Open decisions:** roles, meaning" in txt,
               "assembled one-choice doc reads as complete (no status or open decisions)")
        rdoc = _render_domain_doc("color", live_entries(gv), "x", coverage(gv)["color"])
        expect("**Status:** verified" in rdoc and "## Deferred decisions\n- misuse: no misuse cases" in rdoc
               and "launch poster: 06-applications/launch-poster.md" in rdoc,
               "assembled verified doc missing its deferrals or evidence")
        # non-destructive: re-assembling overwrites OUR own elicited doc (idempotent), no sibling spawned
        assemble(good, d, lp, apply=True, log=lambda *_: None)
        expect(not os.path.isfile(os.path.join(d, "04-expression", "color.elicited.md")),
               "re-assembling our own elicited doc wrongly spawned an .elicited sibling")
        # a HAND-AUTHORED canonical doc is never clobbered — the elicited version goes to a flagged sibling
        open(doc, "w", encoding="utf-8").write("# Color\nhand-authored, do not clobber\n")
        assemble(good, d, lp, apply=True, log=lambda *_: None)
        expect("hand-authored" in open(doc).read(), "assemble clobbered a hand-authored doc")
        expect(os.path.isfile(os.path.join(d, "04-expression", "color.elicited.md")),
               "assemble did not write the .elicited sibling beside a hand-authored doc")
        # --force overwrites the hand-authored canonical
        assemble(good, d, lp, apply=True, force=True, log=lambda *_: None)
        expect("Assembled by" in open(doc).read(), "assemble --force did not overwrite the canonical doc")
        open(os.path.join(d, "01-foundation--x.md"), "w").write("x")  # now flat + folder both present
        expect(assemble(good, d, lp, apply=False, log=lambda *_: None) is None, "a mixed corpus was not refused")
    finally:
        shutil.rmtree(d, ignore_errors=True)
    # two hand-authored files (issue #449): preview and apply refuse alike, through the CLI, in both conventions
    import subprocess
    for flat, src, canon in ((False, "00-sources/guidelines-elicitation.json", "04-expression/color.md"),
                             (True, "00-sources--guidelines-elicitation.json", "04-expression--color.md")):
        with tempfile.TemporaryDirectory() as d:
            sibling = canon[:-3] + ".elicited.md"

            def put(rel, data):
                os.makedirs(os.path.dirname(os.path.join(d, rel)), exist_ok=True)
                with open(os.path.join(d, rel), "wb") as fh:
                    fh.write(data)

            def snap():
                return {os.path.relpath(os.path.join(dp, f), d): open(os.path.join(dp, f), "rb").read()
                        for dp, _dirs, fs in os.walk(d) for f in fs}

            def cli_assemble(*flags):
                r = subprocess.run([sys.executable, "-I", os.path.abspath(__file__), "assemble", os.path.join(d, src),
                                    "--out", d, *(["--flat"] if flat else []), *flags], universal_newlines=True,
                                   encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                return r.returncode, r.stdout + r.stderr

            two = json.loads(json.dumps(good))  # a second domain, assembled before color, must not be written either
            two["entries"].insert(0, dict(json.loads(json.dumps(good["entries"][0])), id="mark-r1", domain="mark"))
            expect(validate(two) == [], f"the two-domain fixture is invalid: {validate(two)}")
            put(src, json.dumps(two).encode())
            put(canon, b"# Color\nhand-written\n")
            put(sibling, b"# Notes\nhand-written; not Assembled by `/brand-elicit`.\n")
            before = snap()
            preview, applied = cli_assemble(), cli_assemble("--apply")
            for mode, (rc, text) in (("preview", preview), ("apply", applied)):
                expect(rc == 1 and f"conflict: {sibling} is hand-authored" in text, f"{mode} missed the conflict on {sibling}: {rc} {text}")
            expect(preview == applied, f"preview and apply report different conflicts: {preview} {applied}")
            expect(snap() == before, f"a refused assembly changed files: {sorted(set(snap()) ^ set(before))}")
            # with the sibling absent, two applies succeed, write the same bytes and keep the canonical file
            os.remove(os.path.join(d, sibling))
            rc, text = cli_assemble("--apply")
            first = snap()
            expect(rc == 0 and b"Assembled by" in first.get(sibling, b""), f"the free sibling was not written: {rc} {text}")
            expect(cli_assemble("--apply")[0] == 0 and snap() == first, "re-assembly into our own sibling failed or changed it")
            expect(first[canon] == before[canon], "assembly changed the hand-written canonical file")
            put(sibling, before[sibling])  # --force still means: replace the canonical doc, and only that
            rc, text = cli_assemble("--apply", "--force")
            expect(rc == 0 and b"Assembled by" in snap()[canon] and snap()[sibling] == before[sibling], f"--force changed: {rc} {text}")
    # card projection: a brand-spec card for the optional brand-decomposer grading seam
    card = project_card(good, idea="Quiet confidence, made ownable.")
    expect(card["brand"] == "Acme" and card["strategy"]["brand_idea"] == "Quiet confidence, made ownable.",
           "card projection lost brand/idea")
    expect(set(card["domains"]) == set(DOMAINS), "card domains != the six")
    expect(bool(card["rules"]) and all(r["domain"] in DOMAINS and r["severity"] in SEVERITIES and r["evidence"]
                                       and r["truth"] == "proposed" for r in card["rules"]),
           "card rules malformed (domain/severity/evidence/truth)")
    expect(card["rules"][0]["id"] == "color-r1" and "signature accent" in card["rules"][0]["statement"],
           "card rule did not project from the ledger entry")
    # coherence: prior commitments + edges relevant to a domain; contradictions surfaced; dangling refs caught
    coh = coherence(good, "expression")
    expect(any(c["domain"] == "color" for c in coh["commitments"]), "coherence missed the color commitment for expression")
    expect(any(g["from"] == "color-r1" and g["to"] == "expression" for g in coh["edges"]), "coherence missed the constrains edge")
    gc = json.loads(json.dumps(good))
    gc["graph"].append({"from": "color-r1", "to": "voice", "relationship": "contradicts"})
    expect(validate(gc) == [], f"a valid contradicts edge was rejected: {validate(gc)}")
    expect(len(coherence(gc)["contradictions"]) == 1, "coherence did not surface the contradicts edge")
    gd = json.loads(json.dumps(good))
    gd["graph"].append({"from": "ghost-id", "to": "color", "relationship": "supports"})
    expect(any("a domain or an existing entry id" in x for x in validate(gd)), "a dangling graph ref was not caught")

    if fails:
        sys.stderr.write("guidelines-ledger selftest: FAIL\n")
        for m in fails:
            sys.stderr.write(f"  - {m}\n")
        return 1
    print("guidelines-ledger selftest: OK (validate: a well-formed ledger + a legitimate supersession pass, "
          "bad domain/quadrant/axes/move/confidence/severity/contributors/supersedes/duplicate-id/graph-edge "
          "each caught; coverage reports absent/direction chosen/in development/specified/verified with open decisions "
          "and deferrals apart, the old one-choice rule fails its negative control, a superseded decision or an "
          "uncovered new live entry stales its verification (old covers rule as negative control); a proof's id, "
          "revision, artifact, text and earlier ids validate and coverage names it; a null, boolean, number, "
          "container or blank in any proof, evidence, move or deferral text field, `brand` or `created` fails validate and coverage; supersession honored; assemble dry-run + --apply write a provenance-carrying "
          "domain doc and refuse a mixed corpus; two hand-authored files are named as a conflict and kept, the same in preview "
          "and apply; card projects a brand-spec card for the brand-decomposer seam; "
          "coherence surfaces commitments + edges + contradictions, dangling graph refs caught)")
    return 0


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        sys.stderr.write(__doc__ or "")
        return 2
    cmd = argv[0]

    def _ledger():
        """The ledger path: the first positional, or the default `./brand-corpus/00-sources/…` ('no folder given')."""
        return argv[1] if len(argv) > 1 and not argv[1].startswith("-") else DEFAULT_LEDGER

    if cmd == "selftest":
        return selftest()
    if cmd == "template":
        print(json.dumps(_template(), indent=2))
        return 0
    if cmd == "schema":
        print(json.dumps({"domains": DOMAINS, "axes": AXES, "quadrants": QUADRANTS,
                          "relationships": RELATIONSHIPS, "move_required": MOVE_REQUIRED,
                          "capture_spec": CAPTURE_SPEC, "states": STATES,
                          "proof_fields": PROOF_FIELDS}, indent=2))
        return 0
    if cmd == "validate":
        path = _ledger()
        try:
            ledger = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError) as e:
            sys.stderr.write(f"guidelines-ledger: cannot read {path}: {e}\n")
            return 2
        probs = validate(ledger)
        for x in probs:
            sys.stderr.write(f"  - {x}\n")
        print(f"RESULT: {'PASS' if not probs else 'FAIL'} ({len(probs)} problem(s), "
              f"{len(ledger.get('entries', []))} entr(y/ies))")
        return 1 if probs else 0
    if cmd in ("coverage", "assemble"):
        path = _ledger()
        try:
            ledger = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError) as e:
            sys.stderr.write(f"guidelines-ledger: cannot read {path}: {e}\n")
            return 2
        probs = validate(ledger)
        if probs:
            sys.stderr.write(f"guidelines-ledger {cmd}: ledger is invalid — run `validate` first ({len(probs)} problem(s))\n")
            return 1
        if cmd == "coverage":
            cov = coverage(ledger)
            for dom in DOMAINS:
                c = cov[dom]
                n = len(CAPTURE_SPEC[dom])
                print(f"  {dom:12} {c['state']:16} ({c['choices']} choice(s); {len(c['resolved'])}/{n} decided, "
                      f"{len(c['deferred'])} deferred; verification {c['verification']})")
                if c["choices"] and c["open"]:
                    print(f"      open: {', '.join(c['open'])}")
                for pf in c["proofs"]:
                    earlier = f"; earlier: {', '.join(pf['from'])}" if pf["from"] else ""
                    print(f"      proof: {pf['entry']} -> {pf['id']} r{pf['revision']} ({pf['artifact']}{earlier})")
            deferred = [(dom, x) for dom in DOMAINS for x in cov[dom]["deferred"]]
            if deferred:
                print("  deferred (explicit, with reasons):")
                for dom, x in deferred:
                    print(f"    {dom}.{x['decision']}: {x['reason']}")
            def count(states):
                return sum(1 for dom in DOMAINS if cov[dom]["state"] in states)
            frontier = [dom for dom in DOMAINS if cov[dom]["state"] not in ("specified", "verified")]
            print(f"RESULT: {count(STATES[1:])}/{len(DOMAINS)} domains started, "
                  f"{count(('specified', 'verified'))}/{len(DOMAINS)} specified, {count(('verified',))}/{len(DOMAINS)} "
                  f"verified; frontier: {', '.join(frontier) or '(none, all specified)'}")
            return 0
        out = (argv[argv.index("--out") + 1] if "--out" in argv and argv.index("--out") + 1 < len(argv) else DEFAULT_CORPUS)
        res = assemble(ledger, out, path, flat="--flat" in argv, apply="--apply" in argv, force="--force" in argv)
        return 1 if res is None else 0
    if cmd == "card":
        path = _ledger()
        try:
            ledger = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError) as e:
            sys.stderr.write(f"guidelines-ledger: cannot read {path}: {e}\n")
            return 2
        probs = validate(ledger)
        if probs:
            sys.stderr.write(f"guidelines-ledger card: ledger is invalid — run `validate` first ({len(probs)} problem(s))\n")
            return 1
        idea = (argv[argv.index("--idea") + 1] if "--idea" in argv and argv.index("--idea") + 1 < len(argv) else None)
        card = project_card(ledger, idea)
        text = json.dumps(card, indent=2)
        out = (argv[argv.index("-o") + 1] if "-o" in argv and argv.index("-o") + 1 < len(argv) else None)
        if out:
            open(out, "w", encoding="utf-8").write(text + "\n")
            sys.stderr.write(f"guidelines-ledger card → {out} ({len(card['rules'])} rule(s)). Grade it in "
                             f"design-skills:brand-decomposer:  python3 bin/brand-spec-check.py lint {out}\n")
        else:
            print(text)
        return 0
    if cmd == "coherence":
        path = _ledger()
        try:
            ledger = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError) as e:
            sys.stderr.write(f"guidelines-ledger: cannot read {path}: {e}\n")
            return 2
        probs = validate(ledger)
        if probs:
            sys.stderr.write(f"guidelines-ledger coherence: ledger is invalid — run `validate` first ({len(probs)} problem(s))\n")
            return 1
        dom = (argv[argv.index("--domain") + 1] if "--domain" in argv and argv.index("--domain") + 1 < len(argv) else None)
        if dom and dom not in DOMAINS:
            sys.stderr.write(f"guidelines-ledger coherence: --domain must be one of {DOMAINS}\n")
            return 2
        coh = coherence(ledger, dom)
        print(f"Coherence for `{dom}` — frame the 2×2 to cohere with:" if dom else "Coherence (the whole picture):")
        print("  prior commitments:")
        for c in coh["commitments"]:
            print(f"    [{c['domain']}] {c['move']}  ({' × '.join(c['axes'])} · {c['chosen']})")
        if not coh["commitments"]:
            print("    (none yet)")
        print("  edges:")
        for g in coh["edges"]:
            print(f"    {g['from']} --{g['relationship']}--> {g['to']}")
        if not coh["edges"]:
            print("    (none)")
        if coh["contradictions"]:
            print("  ⚠ contradictions (resolve, don't bake):")
            for g in coh["contradictions"]:
                print(f"    {g['from']} --contradicts--> {g['to']}")
        n = len(coh["contradictions"])
        print(f"RESULT: {len(coh['commitments'])} commitment(s), {len(coh['edges'])} edge(s), {n} contradiction(s)")
        return 1 if ("--strict" in argv and n) else 0
    sys.stderr.write(f"guidelines-ledger: unknown command {cmd!r}\n")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
