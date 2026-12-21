#!/usr/bin/env python3
"""Recording privacy proof: a synthetic recorder, a byte scanner and a safe replay. Standard library only.

Usage: recording_proof.py               clean run, diagnostic-leak control, replay; exit 0 when all pass
       recording_proof.py --leak-only   run the diagnostic-leak fault alone; exits 1 (the control fails)

A synthetic session seeds a distinct marker in a nested argument, a reason, a failed command, a URL,
a binary payload, a fixture-policy text and an undeclared nested child. The recorder resolves each
leaf path against the declared policy (full, meta, redact, fixture, omit) before any durable write.
Seven sinks are written to a disposable directory: script, history, undo labels, log, diagnostics,
crash report and export. The scanner reads every byte and checks raw, URL-escaped, hex and base64
forms (any alignment, and base64 runs decoded inside structured fields). Inputs of one to three
characters, too short to scan for, are checked by comparing each saved file whole with its expected
safe text. Output names marker ids and sinks, never a value. Replay loads the saved script into a
fresh session whose live input providers are tripwires; a required input that was omitted or
redacted stops replay and names the fixture it needs. Nothing reads the real clipboard, a
personal file or host history.
"""
import base64, binascii, contextlib, hashlib, io, json, os, re, shlex, sys, tempfile, urllib.parse

# Distinct synthetic markers. Each holds a space, '/', '&' or '"', so the URL-escaped and base64
# forms differ from the raw form and every encoded check is a separate check.
MARKERS = {
    "nested": 'zq nested/7f3a&"n1',
    "reason": 'zq reason/91c2&"r1',
    "failed": 'zq failed/4be0&"f1',
    "url": 'zq url/c55d&"u1',
    "binary": 'zq binary/0a9e&"b1',
    "clipboard": 'zq clip/e3d7&"c1',
    "undeclared": 'zq undeclared/66f1&"x1',
}
BINARY_BLOB = b"\x89PNG\r\n\x1a\n\x00\xff\xfe" + MARKERS["binary"].encode() + bytes(range(0, 256, 7))

SINKS = ["script", "history", "undo", "log", "diagnostics", "crash", "export"]
SINK_FILES = {"script": "session.cmds", "history": "history.json", "undo": "undo.json",
              "log": "app.log", "diagnostics": "diagnostics.jsonl", "crash": "crash.txt",
              "export": "export.json"}

# Command declarations: a policy per leaf path (A2). A parent's policy never covers an undeclared
# child; only a `meta` parent passes the children on its allowlist.
def F(policy, required=False, fixture=None, allow=()):
    return {"policy": policy, "required": required, "fixture": fixture, "allow": list(allow)}

OPS = {
    "resize": {"fields": {"width": F("full", True), "height": F("full", True)}, "why": "full"},
    "annotate": {"fields": {"target": F("full"), "target.id": F("full", True),
                            "target.label": F("full", True),
                            "target.note": F("redact", True, "note-text")}, "why": "redact"},
    "paste": {"fields": {"text": F("fixture", True, "clip-text-short")}, "why": "redact"},
    "paste_image": {"fields": {"clipboard": F("omit", True, "clipboard-image")}, "why": "redact"},
    "import_image": {"fields": {"image": F("meta", True, "image-small",
                                           ("format", "width", "height", "size"))}, "why": "redact"},
    "open_url": {"fields": {"url": F("redact", True, "url-example")}, "why": "redact"},
    "open_file": {"fields": {"path": F("redact", True, "doc-path")}, "why": "redact"},
    "export": {"fields": {"file": F("meta", False, None, ("format", "width", "height", "count"))},
               "why": "redact", "leaves_app": True},
    "fetch_preview": {"fields": {"url": F("redact", True, "url-example")}, "why": "redact"},
}


class OpError(Exception):
    """An expected failure whose message may echo an input (the easiest leak to miss)."""

    def __init__(self, category, message):
        super().__init__(message)
        self.category = category


# Fixed text for durable sinks, keyed by operation and error category (an OpError's category, or the
# class name of anything else). A field appears as its {name}; the exception's own text is never read.
SAFE_ERRORS = {
    ("open_file", "not_found"): "cannot open {path}: no such file",
    ("fetch_preview", "RuntimeError"): "unhandled: preview fetch failed for {url}",
}


def safe_error(op, exc):
    category = exc.category if isinstance(exc, OpError) else type(exc).__name__
    return SAFE_ERRORS.get((op, category), f"{op} failed: unclassified error")


class ReplayStopped(Exception):
    def __init__(self, step, op, fixture):
        super().__init__(f"replay stopped at step {step} ({op}): needs fixture {fixture}")
        self.step, self.op, self.fixture = step, op, fixture


def leaves(value, path=""):
    """Flatten an argument tree to (leaf path, value); list items share the `[]` path."""
    if isinstance(value, dict):
        for k, v in value.items():
            yield from leaves(v, f"{path}.{k}" if path else k)
    elif isinstance(value, list):
        for v in value:
            yield from leaves(v, f"{path}[]")
    else:
        yield path, value


def type_name(v):
    return {bytes: "bytes", str: "string", int: "int", float: "float", bool: "bool"}.get(type(v), "value")


def resolve(op, args):
    """Apply the policy to every leaf before anything is written. Returns (recorded, needs)."""
    fields = OPS[op]["fields"]
    recorded, needs = [], []
    for path, value in leaves(args):
        decl, suffix = fields.get(path), None
        if decl is None:  # an undeclared leaf: look for a meta parent that allowlists it
            parts = path.split(".")
            for i in range(len(parts) - 1, 0, -1):
                parent = fields.get(".".join(parts[:i]))
                if parent and parent["policy"] == "meta":
                    decl, suffix = parent, ".".join(parts[i:])
                    break
        if decl is None:  # unknown means omitted, with no trace of the field
            continue
        pol = decl["policy"]
        if pol == "meta":
            if suffix in decl["allow"] and not isinstance(value, bytes):
                recorded.append((path, json.dumps(value)))
            elif decl["required"] and decl["fixture"] not in needs:
                needs.append(decl["fixture"])
        elif pol == "full":
            recorded.append((path, json.dumps(value)))
        elif pol == "redact":
            recorded.append((path, f"<redacted:{type_name(value)}>"))
            if decl["required"]:
                needs.append(decl["fixture"])
        elif pol == "fixture":
            recorded.append((path, f"@fixture:{decl['fixture']}"))
        elif pol == "omit" and decl["required"]:
            needs.append(decl["fixture"])
    return recorded, needs


def render(op, recorded, why_text):
    parts = [op] + [f"{p}={shlex.quote(v)}" for p, v in recorded]
    if why_text:
        parts += ["--", shlex.quote(why_text)]
    return " ".join(parts)


# --- the synthetic app ------------------------------------------------------------------------

def new_state():
    return {"size": None, "items": [], "links": []}


def apply(state, op, args):
    if op == "resize":
        state["size"] = [args["width"], args["height"]]
    elif op == "annotate":
        t = args["target"]
        state["items"].append({"kind": "note", "id": t["id"], "label": t["label"], "note": t["note"]})
    elif op == "paste":
        state["items"].append({"kind": "text", "text": args["text"]})
    elif op == "paste_image":
        state["items"].append({"kind": "image", "sha": hashlib.sha256(args["clipboard"]).hexdigest()[:12]})
    elif op == "import_image":
        im = args["image"]
        state["items"].append({"kind": "image", "sha": hashlib.sha256(im["bytes"]).hexdigest()[:12],
                               "w": im["width"], "h": im["height"]})
    elif op == "open_url":
        state["links"].append(args["url"])
    elif op == "open_file":
        raise OpError("not_found", f"cannot open {args['path']}: no such file")
    elif op == "fetch_preview":
        raise RuntimeError(f"unhandled: preview fetch failed for {args['url']}")
    elif op == "export":
        return args["file"]
    return None


def digest(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class Recorder:
    """Every durable writer goes through resolve() or safe_error(); `leak_diagnostics` is the fault."""

    def __init__(self, out, leak_diagnostics=False):
        self.out, self.leak = out, leak_diagnostics
        self.script, self.history, self.undo, self.log, self.diag = [], [], [], [], []
        self.crash, self.export = None, None

    def run(self, state, steps):
        for n, (op, args, why) in enumerate(steps, 1):
            recorded, needs = resolve(op, args)
            why_rec = None
            if why:
                why_rec = why if OPS[op]["why"] == "full" else "<redacted:string>"
            line = render(op, recorded, why_rec)
            entry = {"step": n, "op": op, "args": dict(recorded), "needs": needs}
            try:
                result = apply(state, op, args)
            except OpError as e:
                self.script.append(f"# failed: {line} (error: {safe_error(op, e)})")
                self.history.append({**entry, "status": "failed"})
                self.log.append(f"WARN step={n} op={op} status=failed")
                record = {"step": n, "op": op, "error_class": type(e).__name__,
                          "error": safe_error(op, e), "fields": [p for p, _ in recorded]}
                if self.leak:  # FAULT: the request is stripped, but the raw input is copied here
                    record["raw_input"] = args
                self.diag.append(json.dumps(record))
                continue
            except Exception as e:  # a crash: the report uses the same fixed text
                self.crash = "\n".join([f"crash at step {n}", f"exception: {type(e).__name__}",
                                        f"message: {safe_error(op, e)}", f"last step: {line}"])
                self.script.append(f"# crashed: {line} (not replayed)")
                self.history.append({**entry, "status": "crashed"})
                self.log.append(f"ERROR step={n} op={op} status=crashed")
                continue
            if OPS[op].get("leaves_app"):
                self.script.append(f"# {line} (not replayed)")
                self.export = {p.split(".", 1)[1]: json.loads(v) for p, v in recorded}
            elif needs:
                self.script.append(f"{line}  # not replayable; needs fixture {','.join(needs)}")
            else:
                self.script.append(line)
            if op == "paste_image":  # the omitted input leaves only the command name
                self.script[-1] = f"# paste_image: input omitted (not replayable; needs fixture {needs[0]})"
            self.history.append({**entry, "status": "ok"})
            self.undo.append(f"{op} " + " ".join(f"{p}={v}" for p, v in recorded if not v.startswith("<")))
            self.log.append(f"INFO step={n} op={op} status=ok")

    def save(self):
        files = {"script": "# app-script v1\n# request: (stripped)\n" + "\n".join(self.script) + "\n",
                 "history": json.dumps(self.history, indent=1), "undo": json.dumps(self.undo, indent=1),
                 "log": "\n".join(self.log) + "\n", "diagnostics": "\n".join(self.diag) + "\n",
                 "crash": (self.crash or "") + "\n", "export": json.dumps(self.export or {}, sort_keys=True)}
        for sink, text in files.items():
            with open(os.path.join(self.out, SINK_FILES[sink]), "w") as fh:
                fh.write(text)


def session_steps():
    """The synthetic live session: every marker enters through a different path."""
    return [
        ("resize", {"width": 800, "height": 600}, "fit the frame"),
        ("annotate", {"target": {"id": "n1", "label": "card", "note": MARKERS["nested"],
                                 "meta": {"private": MARKERS["undeclared"]}}}, MARKERS["reason"]),
        ("paste", {"text": MARKERS["clipboard"]}, None),
        ("paste_image", {"clipboard": BINARY_BLOB}, None),
        ("import_image", {"image": {"format": "png", "width": 64, "height": 32, "size": len(BINARY_BLOB),
                                    "bytes": BINARY_BLOB}}, None),
        ("open_url", {"url": "https://example.invalid/share?t=" + urllib.parse.quote(MARKERS["url"])},
         MARKERS["reason"]),
        ("open_file", {"path": "/synthetic/" + MARKERS["failed"] + ".txt"}, None),
        ("export", {"file": {"format": "png", "width": 1200, "height": 800, "count": 3,
                             "path": "/synthetic/out/" + MARKERS["nested"], "preview": BINARY_BLOB}}, None),
        ("fetch_preview", {"url": "https://example.invalid/p/" + MARKERS["url"]}, None),
    ]


# --- the scanner ------------------------------------------------------------------------------

def b64_cores(data):
    """Substrings that appear in any base64 text containing `data`, at each of the three alignments."""
    out = []
    for shift in range(3):
        enc = base64.b64encode(b"\0" * shift + data).decode()
        start, end = -(-8 * shift // 6), (8 * (shift + len(data))) // 6
        core = enc[start:end]
        out += [core, core.replace("+", "-").replace("/", "_")]
    return out


def forms(marker):
    raw = marker.encode()
    f = {"raw": [raw], "url": [urllib.parse.quote(marker, safe="").encode(),
                              urllib.parse.quote_plus(marker).encode(),
                              urllib.parse.quote(marker).encode()],
         "hex": [binascii.hexlify(raw), binascii.hexlify(raw).upper()],
         "json": [json.dumps(marker)[1:-1].encode()],
         "base64": [c.encode() for c in b64_cores(raw)]}
    return f


B64_RUN = re.compile(rb"[A-Za-z0-9+/_-]{12,}={0,2}")


def decoded_views(data):
    """Extra views of a sink: URL-unescaped text and every base64 run decoded (two levels)."""
    views, frontier = [], [data]
    for _ in range(2):
        nxt = []
        for blob in frontier:
            text = blob.decode("latin-1")
            views.append(urllib.parse.unquote_plus(text).encode("latin-1", "replace"))
            for m in B64_RUN.finditer(blob):
                tok = m.group(0)
                for dec in (base64.b64decode, base64.urlsafe_b64decode):
                    with contextlib.suppress(binascii.Error, ValueError):
                        nxt.append(dec(tok + b"=" * (-len(tok) % 4)))
        frontier = nxt
    return views + frontier


def scan(sinks):
    """Return {(marker id, sink, form)} for every hit; never the value."""
    hits = set()
    for sink, data in sinks.items():
        views = decoded_views(data)
        for mid, marker in MARKERS.items():
            for form, needles in forms(marker).items():
                if any(n and n in data for n in needles):
                    hits.add((mid, sink, form))
            if any(marker.encode() in v for v in views):
                hits.add((mid, sink, "decoded"))
    return hits


def read_sinks(out):
    sinks = {}
    for sink in SINKS:
        path = os.path.join(out, SINK_FILES[sink])
        if not os.path.isfile(path):
            raise AssertionError(f"sink {sink} missing")
        with open(path, "rb") as fh:
            sinks[sink] = fh.read()
        if not sinks[sink].strip():
            raise AssertionError(f"sink {sink} is empty")
    return sinks


# --- replay -----------------------------------------------------------------------------------

class LiveInputs:
    """Tripwires for the live clipboard, a file at the recorded path and the current selection."""

    def __init__(self):
        self.reads = {"clipboard": 0, "recorded_path": 0, "selection": 0}

    def _trip(self, name):
        self.reads[name] += 1
        raise AssertionError(f"live input read: {name}")

    def clipboard(self):
        self._trip("clipboard")

    def read_path(self, path):
        self._trip("recorded_path")

    def selection(self):
        self._trip("selection")


# Synthetic fixtures kept with the tests: none of them is a seeded marker.
FIXTURE_STORE = {"clip-text-short": "synthetic clip text"}
SUPPLIED = {"note-text": "synthetic note", "clipboard-image": b"synthetic-image-a",
            "image-small": b"synthetic-image-b", "url-example": "https://example.invalid/fixture"}

# Independently specified expected outcome: written by hand, not derived from the recording run.
EXPECTED_STATE = {
    "size": [800, 600],
    "items": [
        {"kind": "note", "id": "n1", "label": "card", "note": "synthetic note"},
        {"kind": "text", "text": "synthetic clip text"},
        {"kind": "image", "sha": hashlib.sha256(b"synthetic-image-a").hexdigest()[:12]},
        {"kind": "image", "sha": hashlib.sha256(b"synthetic-image-b").hexdigest()[:12], "w": 64, "h": 32},
    ],
    "links": ["https://example.invalid/fixture"],
}
EXPECTED_ITEMS = 4


def set_path(tree, path, value):
    parts = path.split(".")
    for p in parts[:-1]:
        tree = tree.setdefault(p, {})
    tree[parts[-1]] = value


def replay(script_path, live, store, supplied, fill_from_live=False):
    """Fresh session from the saved file. `fill_from_live` is the unsafe variant the tripwires catch."""
    state = new_state()
    with open(script_path) as fh:
        lines = fh.read().splitlines()
    n = 0
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.startswith("# paste_image: input omitted"):
            n += 1
            fx = re.search(r"needs fixture ([\w-]+)", line).group(1)
            if fill_from_live:
                live.clipboard()
            if fx not in supplied:
                raise ReplayStopped(n, "paste_image", fx)
            apply(state, "paste_image", {"clipboard": supplied[fx]})
            continue
        if line.startswith("#"):
            continue
        n += 1
        body, _, note = line.partition("  # ")
        tokens = shlex.split(body)
        if "--" in tokens:
            tokens = tokens[:tokens.index("--")]
        op, args = tokens[0], {}
        needs = re.findall(r"[\w-]+", note.split("needs fixture", 1)[1]) if "needs fixture" in note else []
        for tok in tokens[1:]:
            path, _, val = tok.partition("=")
            if val.startswith("@fixture:"):
                set_path(args, path, store[val[len("@fixture:"):]])
            elif val.startswith("<redacted:"):
                set_path(args, path, None)
            else:
                set_path(args, path, json.loads(val))
        for fx in needs:
            if fill_from_live:
                live.read_path("recorded")
            if fx not in supplied:
                raise ReplayStopped(n, op, fx)
        fields = OPS[op]["fields"]
        for path, decl in fields.items():
            if decl["fixture"] in needs:
                if decl["policy"] == "meta":
                    set_path(args, path + ".bytes", supplied[decl["fixture"]])
                else:
                    set_path(args, path, supplied[decl["fixture"]])
        apply(state, op, args)
    return state


# --- the proof --------------------------------------------------------------------------------

def record(out, leak=False):
    rec = Recorder(out, leak_diagnostics=leak)
    rec.run(new_state(), session_steps())
    rec.save()
    return read_sinks(out)


def check_positive(out, sinks, check):
    script = sinks["script"].decode()
    check("full: safe values kept", "resize width=800 height=600 -- 'fit the frame'" in script)
    check("meta: export metadata only",
          "# export file.format='\"png\"' file.width=1200 file.height=800 file.count=3 (not replayed)" in script)
    check("meta: binary recorded as type, size and dimensions",
          "import_image image.format='\"png\"' image.width=64 image.height=32 image.size=" in script)
    check("redact: field place and type kept", "target.note='<redacted:string>'" in script)
    check("fixture: named stand-in", "paste text=@fixture:clip-text-short" in script)
    check("omit: command name only", "# paste_image: input omitted (not replayable; needs fixture clipboard-image)" in script)
    check("undeclared nested field omitted, declared siblings kept",
          "target.id='\"n1\"'" in script and "target.label='\"card\"'" in script
          and not any(b"private" in d for d in sinks.values()))
    check("reason passes through its policy", "-- '<redacted:string>'" in script)
    check("failed command recorded as a comment naming the field",
          "# failed: open_file path='<redacted:string>' (error: cannot open {path}: no such file)" in script)
    diag = [json.loads(x) for x in sinks["diagnostics"].decode().splitlines() if x.strip()]
    check("diagnostics hold the failure by field name",
          len(diag) == 1 and diag[0]["error"] == "cannot open {path}: no such file" and diag[0]["fields"] == ["path"])
    crash = sinks["crash"].decode()
    check("crash report from a raised exception names the field",
          "exception: RuntimeError" in crash and "failed for {url}" in crash)
    hist = json.loads(sinks["history"])
    check("history has every step", [h["status"] for h in hist].count("ok") == 7 and len(hist) == 9)
    undo = json.loads(sinks["undo"])
    check("undo labels present", len(undo) == 7 and undo[0] == "resize width=800 height=600")
    check("log present", sinks["log"].decode().count("status=") == 9)
    export = json.loads(sinks["export"])
    check("export holds exactly format, width, height and count",
          export == {"format": "png", "width": 1200, "height": 800, "count": 3})


# Inputs too short to scan for: "a" also occurs in ordinary words, so each saved file is compared
# whole with text written by hand, which also proves that no letter inside a message was replaced.
SHORT_VALUES = {"one-character": "Q", "two-character": "QA", "three-character": "QAB", "common-letter": "a"}
SHORT_EXPECTED = {
    "script": "# app-script v1\n# request: (stripped)\n"
              "# failed: open_file path='<redacted:string>' (error: cannot open {path}: no such file)\n"
              "# crashed: fetch_preview url='<redacted:string>' (not replayed)\n",
    "history": [{"step": 1, "op": "open_file", "args": {"path": "<redacted:string>"},
                 "needs": ["doc-path"], "status": "failed"},
                {"step": 2, "op": "fetch_preview", "args": {"url": "<redacted:string>"},
                 "needs": ["url-example"], "status": "crashed"}],
    "undo": [],
    "log": "WARN step=1 op=open_file status=failed\nERROR step=2 op=fetch_preview status=crashed\n",
    "diagnostics": '{"step": 1, "op": "open_file", "error_class": "OpError", '
                   '"error": "cannot open {path}: no such file", "fields": ["path"]}\n',
    "crash": "crash at step 2\nexception: RuntimeError\n"
             "message: unhandled: preview fetch failed for {url}\n"
             "last step: fetch_preview url='<redacted:string>'\n",
    "export": {},
}


def check_short_values(scratch, check):
    """A field is protected however short its value is, in a handled failure and in a crash."""
    want = {s: (v if isinstance(v, str) else json.dumps(v, indent=1)).encode()
            for s, v in SHORT_EXPECTED.items()}
    for name, value in SHORT_VALUES.items():
        out = os.path.join(scratch, name)
        os.mkdir(out)
        rec = Recorder(out)
        rec.run(new_state(), [("open_file", {"path": value}, None), ("fetch_preview", {"url": value}, None)])
        rec.save()
        sinks = read_sinks(out)
        for sink in SINKS:
            check(f"{name} input: {sink} holds only the safe text", sinks[sink] == want[sink])
    check("an error with no fixed text falls back without quoting the exception",
          safe_error("open_file", OpError("new_category", "QA")) == "open_file failed: unclassified error"
          and safe_error("open_url", ValueError("QA")) == "open_url failed: unclassified error")


def check_scanner(scratch, check):
    """The scanner must catch each form planted inside a structured field, and pass a clean file."""
    m = MARKERS["failed"]
    planted = {
        "raw": json.dumps({"x": "pre " + m}),
        "url": json.dumps({"x": "u=" + urllib.parse.quote(m, safe="")}),
        "url_plus": json.dumps({"x": "u=" + urllib.parse.quote_plus(m)}),
        "hex": json.dumps({"x": binascii.hexlify(m.encode()).decode()}),
        "base64_a0": json.dumps({"x": base64.b64encode(m.encode()).decode()}),
        "base64_a1": json.dumps({"x": base64.b64encode(b"a" + m.encode() + b"tail").decode()}),
        "base64_a2": json.dumps({"x": base64.b64encode(b"ab" + m.encode()).decode()}),
        "urlsafe_b64": json.dumps({"x": base64.urlsafe_b64encode(b"z" + m.encode()).decode()}),
        "b64_of_url": json.dumps({"x": base64.b64encode(urllib.parse.quote(m).encode()).decode()}),
    }
    for name, text in planted.items():
        hits = scan({"scratch": text.encode()})
        check(f"scanner catches {name} form", {h[0] for h in hits} == {"failed"})
    check("scanner passes a clean file", not scan({"scratch": b'{"x": "nothing here"}'}))


def check_replay(out, check):
    script = os.path.join(out, SINK_FILES["script"])
    live = LiveInputs()
    try:
        replay(script, live, FIXTURE_STORE, {})
        check("replay without fixtures stops", False)
    except ReplayStopped as e:
        check("replay stops at the first non-replayable step and names its fixture",
              e.fixture == "note-text" and e.op == "annotate" and "needs fixture note-text" in str(e))
    for fx in SUPPLIED:
        partial = {k: v for k, v in SUPPLIED.items() if k != fx}
        try:
            replay(script, live, FIXTURE_STORE, partial)
            check(f"replay stops without {fx}", False)
        except ReplayStopped as e:
            check(f"replay stops without {fx} and names it", e.fixture == fx)
    state = replay(script, live, FIXTURE_STORE, SUPPLIED)
    check("replay with synthetic fixtures reaches the expected count", len(state["items"]) == EXPECTED_ITEMS)
    check("replay with synthetic fixtures reaches the expected digest", digest(state) == digest(EXPECTED_STATE))
    check("zero live input reads", sum(live.reads.values()) == 0)
    trap = LiveInputs()
    try:
        replay(script, trap, FIXTURE_STORE, SUPPLIED, fill_from_live=True)
    except AssertionError:
        pass
    check("control: a replay that fills from live input trips the wire", sum(trap.reads.values()) > 0)


def main(argv):
    leak_only = "--leak-only" in argv
    results = []

    def check(name, ok):
        results.append((name, bool(ok)))
        print(f"{'PASS' if ok else 'FAIL'} {name}")

    try:
        with tempfile.TemporaryDirectory(prefix="recording-proof-") as tmp:
            clean, leaky = os.path.join(tmp, "clean"), os.path.join(tmp, "leaky")
            os.mkdir(clean)
            os.mkdir(leaky)
            if not leak_only:
                sinks = record(clean)
                check("all seven sinks exist and are non-empty", set(sinks) == set(SINKS))
                check_positive(clean, sinks, check)
                check_short_values(tmp, check)
                check_scanner(tmp, check)
                hits = scan(sinks)
                for mid, sink, form in sorted(hits):
                    print(f"  leak marker={mid} sink={sink} form={form}")
                check("clean run: no marker in any sink, raw or encoded", not hits)
            leak_hits = scan(record(leaky, leak=True))
            for mid, sink, form in sorted(leak_hits):
                print(f"  {'control ' if not leak_only else ''}leak marker={mid} sink={sink} form={form}")
            found = {(mid, sink) for mid, sink, _ in leak_hits}
            if leak_only:
                check("leak run: no marker in any sink", not leak_hits)
            else:
                check("control: diagnostic fault caught as failed marker in diagnostics only",
                      found == {("failed", "diagnostics")})
                check_replay(clean, check)
    except Exception as e:  # a missing sink or any exception is a failed test
        check(f"no exception ({type(e).__name__})", False)
    failed = [n for n, ok in results if not ok]
    print(f"{len(results) - len(failed)} passed, {len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = main(sys.argv[1:])
    text = buf.getvalue()
    printed = [mid for mid, m in MARKERS.items() if any(n in text.encode() for f in forms(m).values() for n in f)]
    sys.stdout.write(text)
    if printed:
        print(f"FAIL output names a marker value: {','.join(printed)}")
        code = 1
    else:
        print("PASS output holds marker ids and sink names only")
    sys.exit(code)
