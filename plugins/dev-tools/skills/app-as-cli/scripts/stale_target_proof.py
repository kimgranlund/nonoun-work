#!/usr/bin/env python3
"""Runnable example for A4 (targets outside the model): a simulated host. Standard library only.

Usage: stale_target_proof.py     run every case against the correct host and two faulty hosts,
                                 print evidence, exit 0 when the correct host passes every
                                 assertion and each faulty host fails exactly its expected ones

Every document, node, marker and URL is synthetic. Pending work uses explicit completion
barriers (dispatch, then release), never sleeps or threads, so each run is deterministic.

Rules under test (references/language.md, targets outside the model):
- dispatch: session, document incarnation and node identity must match; a read pins the
  target's current revision; a write also needs the handle's expected revision
- completion: the same identity checks run again; a read whose pinned revision moved is
  dropped; a write applies only if the revision is still the one captured at its dispatch
- a write's own revision bump advances its handle; an unrelated change does not, so a later
  write on that handle is stale while a later read is allowed
- a rejection applies nothing: no state change, no undo step, no rebound handle

Faulty hosts, one isolated flag each:
- rebind: on an identity mismatch it resolves the selector again and carries on
- accept_stale: it skips the completion revision check for a read
"""
import copy, hashlib, itertools, json, sys

URL = "https://example.test/shared"  # synthetic; shared by every document on purpose
SELECTOR = "#note"


class Stale(Exception):
    def __init__(self, field):
        super().__init__(f"stale_target ({field})")
        self.field = field


class SelectError(Exception):
    def __init__(self, count):
        super().__init__(f"select stopped: {count} matches")
        self.count = count


class Host:
    """A browser-like host: tabs hold frames, a frame holds one document incarnation."""

    def __init__(self, session, rebind=False, accept_stale=False):
        self.session = session
        self.rebind = rebind
        self.accept_stale = accept_stale
        self.ids = itertools.count(1)
        self.tabs = {}        # tab id -> {"frames": [frame id]}
        self.frames = {}      # frame id -> {"doc": doc id, "load": n, "url": str, "title": str}
        self.docs = {}        # doc id -> {"nodes": {node id: node}}
        self.active_tab = None
        self.handles = {}     # handle id -> binding
        self.mirror = {}      # handle id -> last value published into the app model
        self.undo = []        # app undo stack
        self.failed_acts = [] # in-memory outcome of rejected acts

    # world setup -------------------------------------------------------------------------
    def new_id(self, prefix):
        return f"{prefix}{next(self.ids)}"

    def add_tab(self):
        tab = self.new_id("tab")
        self.tabs[tab] = {"frames": []}
        self.active_tab = self.active_tab or tab
        return tab

    def load_frame(self, tab, title, marker, frame=None):
        """Load (or navigate) a frame to URL; every load is a new document incarnation."""
        doc = self.new_id("doc")
        node = self.new_id("node")
        self.docs[doc] = {"nodes": {node: {"selector": SELECTOR, "text": marker, "rev": 1}}}
        if frame is None:
            frame = self.new_id("frame")
            self.tabs[tab]["frames"].append(frame)
            self.frames[frame] = {"doc": doc, "load": 1, "url": URL, "title": title}
        else:
            old = self.frames[frame]
            self.docs.pop(old["doc"])
            self.frames[frame] = {"doc": doc, "load": old["load"] + 1, "url": URL, "title": title}
        return frame

    def delete_node(self, frame):
        nodes = self.docs[self.frames[frame]["doc"]]["nodes"]
        nodes.clear()

    def replace_node(self, frame, marker):
        """Remove the node and insert a new one that matches the same selector."""
        self.delete_node(frame)
        node = self.new_id("node")
        self.docs[self.frames[frame]["doc"]]["nodes"][node] = {
            "selector": SELECTOR, "text": marker, "rev": 1}
        return node

    def outside_change(self, frame, text):
        """A change made by something other than this app: bumps the revision."""
        for node in self.docs[self.frames[frame]["doc"]]["nodes"].values():
            node["text"] = text
            node["rev"] += 1

    # selection ---------------------------------------------------------------------------
    def matches(self, url, selector, title=None):
        found = []
        for tab, t in self.tabs.items():
            for frame in t["frames"]:
                f = self.frames[frame]
                if f["url"] != url or (title is not None and f["title"] != title):
                    continue
                for node, n in self.docs[f["doc"]]["nodes"].items():
                    if n["selector"] == selector:
                        found.append((tab, frame, node))
        return found

    def select(self, url, selector, title=None):
        """Mint a handle as an act of its own. Zero or several matches stop with the count."""
        found = self.matches(url, selector, title)
        if len(found) != 1:
            raise SelectError(len(found))
        tab, frame, node = found[0]
        return self.mint(tab, frame, node, {"url": url, "selector": selector, "title": title})

    def mint(self, tab, frame, node, hints):
        f = self.frames[frame]
        handle = self.new_id(f"{self.session}-h")  # handle ids never repeat across sessions
        self.handles[handle] = {
            "session": self.session, "tab": tab, "frame": frame,
            "doc": f["doc"], "load": f["load"], "node": node,
            "rev": self.docs[f["doc"]]["nodes"][node]["rev"], "hints": hints}
        return handle

    # binding checks ----------------------------------------------------------------------
    def node_of(self, b):
        frame = self.frames.get(b["frame"])
        if frame is None or frame["doc"] != b["doc"] or frame["load"] != b["load"]:
            raise Stale("document")
        node = self.docs[b["doc"]]["nodes"].get(b["node"])
        if node is None:
            raise Stale("target")
        return node

    def resolve(self, handle):
        """Check session, document incarnation and node identity; return (binding, node)."""
        b = self.handles.get(handle)
        try:
            if b is None or b["session"] != self.session:
                raise Stale("session")
            return b, self.node_of(b)
        except Stale:
            if not self.rebind:
                raise
            return self.rebind_handle(handle, b)

    def rebind_handle(self, handle, b):
        """FAULT: resolve the selector again and silently replace the binding."""
        hints = b["hints"] if b else self.recorded_hints[handle]
        found = self.matches(hints["url"], hints["selector"])
        if not found:
            raise Stale("target")
        tab, frame, node = found[0]
        f = self.frames[frame]
        self.handles[handle] = {
            "session": self.session, "tab": tab, "frame": frame, "doc": f["doc"],
            "load": f["load"], "node": node,
            "rev": self.docs[f["doc"]]["nodes"][node]["rev"], "hints": hints}
        b = self.handles[handle]
        return b, self.docs[f["doc"]]["nodes"][node]

    # operations: dispatch returns a pending op; release() is the completion barrier -------
    def read(self, handle):
        b, node = self.resolve(handle)
        pinned, value = node["rev"], node["text"]  # the host reads now, the reply comes later

        def complete():
            b2, node2 = self.resolve(handle)
            if not self.accept_stale and node2["rev"] != pinned:
                raise Stale("revision")
            self.publish(handle, value, "read")
            return value
        return Pending(self, handle, complete)

    def write(self, handle, text):
        b, node = self.resolve(handle)
        expected = b["rev"]
        if node["rev"] != expected:
            raise Stale("revision")

        def complete():
            b2, node2 = self.resolve(handle)
            if node2["rev"] != expected:  # not b2["rev"]: a sibling write advances the handle
                raise Stale("revision")
            node2["text"] = text
            node2["rev"] += 1
            b2["rev"] = node2["rev"]  # the write's own bump advances its own handle only
            self.publish(handle, text, "write")
            return text
        return Pending(self, handle, complete)

    def publish(self, handle, value, kind):
        self.undo.append({"kind": kind, "handle": handle, "before": self.mirror.get(handle)})
        self.mirror[handle] = value

    # evidence ----------------------------------------------------------------------------
    def snapshot(self):
        def digest(obj):
            return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:16]
        return {
            "documents": digest({"frames": self.frames, "docs": self.docs, "tabs": self.tabs}),
            "selection": digest({"mirror": self.mirror, "active_tab": self.active_tab}),
            "undo": copy.deepcopy(self.undo),
            "handles": copy.deepcopy(self.handles),
        }

    def text_in(self, frame):
        return [n["text"] for n in self.docs[self.frames[frame]["doc"]]["nodes"].values()]


class Pending:
    def __init__(self, host, handle, complete):
        self.host, self.handle, self.complete = host, handle, complete

    def release(self):
        """Deliver the reply. Returns ("ok", value) or ("stale_target", field)."""
        try:
            return ("ok", self.complete())
        except Stale as e:
            self.host.failed_acts.append({"handle": self.handle, "error": str(e)})
            return ("stale_target", e.field)


# cases: each records named assertions; an unrelated exception is an error, not a detection
class Case:
    def __init__(self, name):
        self.name, self.failed, self.checked = name, [], []

    def check(self, label, ok):
        self.checked.append(label)
        if not ok:
            self.failed.append(f"{self.name}: {label}")


def unchanged(c, before, after, what):
    for key in ("documents", "selection", "undo", "handles"):
        c.check(f"{what} leaves {key} unchanged", before[key] == after[key])


def two_docs_same_url(flags):
    c, h = Case("two documents, one URL"), Host("s1", **flags)
    tab = h.add_tab()
    h.load_frame(tab, "first", "MARKER-A")
    h.load_frame(tab, "second", "MARKER-B")
    c.check("two documents match the URL and selector", len(h.matches(URL, SELECTOR)) == 2)
    handle = h.select(URL, SELECTOR, title="second")
    c.check("only the second document's marker is read",
            h.read(handle).release() == ("ok", "MARKER-B"))
    return c


def deletion(flags):
    c, h = Case("deletion"), Host("s1", **flags)
    frame = h.load_frame(h.add_tab(), "only", "MARKER-D")
    handle = h.select(URL, SELECTOR)
    pending = h.read(handle)
    h.delete_node(frame)
    before = h.snapshot()
    c.check("read is stale_target (target)", pending.release() == ("stale_target", "target"))
    unchanged(c, before, h.snapshot(), "rejected read")
    return c


def navigation(flags):
    c, h = Case("navigation"), Host("s1", **flags)
    frame = h.load_frame(h.add_tab(), "page", "MARKER-OLD")
    handle = h.select(URL, SELECTOR)
    pending = h.read(handle)
    h.load_frame(None, "page", "MARKER-NEW", frame=frame)  # same URL, new incarnation
    before = h.snapshot()
    c.check("read is stale_target (document)", pending.release() == ("stale_target", "document"))
    c.check("late reply is dropped", h.mirror.get(handle) is None)
    unchanged(c, before, h.snapshot(), "rejected read")
    return c


def same_selector_replacement(flags):
    c, h = Case("same selector, new node"), Host("s1", **flags)
    frame = h.load_frame(h.add_tab(), "page", "MARKER-ORIG")
    handle = h.select(URL, SELECTOR)
    pending = h.write(handle, "EDIT")
    h.replace_node(frame, "MARKER-REPL")
    before = h.snapshot()
    c.check("write is stale_target (target)", pending.release() == ("stale_target", "target"))
    c.check("identity: the replacement node is untouched", h.text_in(frame) == ["MARKER-REPL"])
    unchanged(c, before, h.snapshot(), "rejected write")
    return c


def tab_switch(flags):
    c, h = Case("tab switch"), Host("s1", **flags)
    tab1, tab2 = h.add_tab(), h.add_tab()
    f1 = h.load_frame(tab1, "one", "MARKER-T1")
    f2 = h.load_frame(tab2, "two", "MARKER-T2")
    handle = h.select(URL, SELECTOR, title="one")
    pending = h.write(handle, "EDIT")
    h.active_tab = tab2
    other_before = json.dumps(h.docs[h.frames[f2]["doc"]], sort_keys=True)
    c.check("write lands", pending.release() == ("ok", "EDIT"))
    c.check("the write lands in its bound tab", h.text_in(f1) == ["EDIT"])
    c.check("the newly active tab is unchanged",
            json.dumps(h.docs[h.frames[f2]["doc"]], sort_keys=True) == other_before)
    return c


def out_of_order(flags):
    c, h = Case("out of order"), Host("s1", **flags)
    frame = h.load_frame(h.add_tab(), "page", "MARKER-V1")
    handle = h.select(URL, SELECTOR)
    slow = h.read(handle)                    # pins revision 1
    c.check("newer write lands", h.write(handle, "MARKER-V2").release() == ("ok", "MARKER-V2"))
    before = h.snapshot()
    c.check("delayed read is stale_target (revision)",
            slow.release() == ("stale_target", "revision"))
    after = h.snapshot()
    c.check("newer state: the published result stays MARKER-V2", h.mirror[handle] == "MARKER-V2")
    c.check("newer state: the document keeps MARKER-V2", h.text_in(frame) == ["MARKER-V2"])
    unchanged(c, before, after, "rejected read")
    c.check("a fresh read on the same handle is allowed",
            h.read(handle).release() == ("ok", "MARKER-V2"))
    return c


def reverse_write_completion(flags):
    c, h = Case("reverse write completion"), Host("s1", **flags)
    frame = h.load_frame(h.add_tab(), "page", "MARKER-W0")
    handle = h.select(URL, SELECTOR)
    older = h.write(handle, "older")         # both writes expect revision 1
    newer = h.write(handle, "newer")
    c.check("the write that completes first lands", newer.release() == ("ok", "newer"))
    before = h.snapshot()
    c.check("the older write is stale_target (revision)",
            older.release() == ("stale_target", "revision"))
    unchanged(c, before, h.snapshot(), "rejected write")
    c.check("the document keeps newer", h.text_in(frame) == ["newer"])
    c.check("the undo stack holds one entry", len(h.undo) == 1)
    c.check("a fresh write on the same handle lands",
            h.write(handle, "fresh").release() == ("ok", "fresh"))
    c.check("the document holds the fresh write", h.text_in(frame) == ["fresh"])
    return c


def own_versus_outside_change(flags):
    c, h = Case("own versus outside revision change"), Host("s1", **flags)
    frame = h.load_frame(h.add_tab(), "page", "MARKER-R1")
    handle = h.select(URL, SELECTOR)
    c.check("first write lands", h.write(handle, "W1").release() == ("ok", "W1"))
    c.check("a second write after its own bump lands",
            h.write(handle, "W2").release() == ("ok", "W2"))
    h.outside_change(frame, "OUTSIDE")
    before = h.snapshot()
    try:
        h.write(handle, "W3")
        stale = None
    except Stale as e:
        stale = e.field
    c.check("a write after an outside change is stale_target (revision)", stale == "revision")
    unchanged(c, before, h.snapshot(), "rejected write")
    c.check("a read after an outside change is allowed",
            h.read(handle).release() == ("ok", "OUTSIDE"))
    return c


def fresh_session_replay(flags):
    c = Case("fresh-session replay")
    first = Host("s1", **flags)
    tab = first.add_tab()
    first.load_frame(tab, "first", "MARKER-A")
    first.load_frame(tab, "second", "MARKER-B")
    recorded = first.select(URL, SELECTOR, title="second")
    script = [{"op": "select", "url": URL, "selector": SELECTOR, "title": "second"},
              {"op": "read", "handle": recorded}]

    replay = Host("s2", **flags)  # fresh session; same synthetic pages, nothing live carried over
    replay.recorded_hints = {recorded: {"url": URL, "selector": SELECTOR, "title": "second"}}
    tab = replay.add_tab()
    replay.load_frame(tab, "first", "MARKER-A")
    replay.load_frame(tab, "second", "MARKER-B")
    before = replay.snapshot()
    try:
        outcome = ("ok", replay.read(script[1]["handle"]).release()[1])
    except Stale as e:
        outcome = ("stale_target", e.field)
    c.check("identity: the recorded handle is stale_target (session)",
            outcome == ("stale_target", "session"))
    unchanged(c, before, replay.snapshot(), "rejected replay step")
    try:
        replay.select(URL, SELECTOR)
        count = None
    except SelectError as e:
        count = e.count
    c.check("an ambiguous select stops with the count", count == 2)
    fresh = replay.select(script[0]["url"], script[0]["selector"], script[0]["title"])
    c.check("an explicit select mints a new handle", fresh != recorded and fresh in replay.handles)
    c.check("the new handle reads the second document",
            replay.read(fresh).release() == ("ok", "MARKER-B"))
    return c


CASES = [two_docs_same_url, deletion, navigation, same_selector_replacement, tab_switch,
         out_of_order, reverse_write_completion, own_versus_outside_change, fresh_session_replay]

HOSTS = {
    "correct": ({}, set()),
    "rebind": ({"rebind": True}, {
        "same selector, new node: write is stale_target (target)",
        "same selector, new node: identity: the replacement node is untouched",
        "same selector, new node: rejected write leaves documents unchanged",
        "same selector, new node: rejected write leaves selection unchanged",
        "same selector, new node: rejected write leaves undo unchanged",
        "same selector, new node: rejected write leaves handles unchanged",
        "navigation: read is stale_target (document)",
        "navigation: late reply is dropped",
        "navigation: rejected read leaves selection unchanged",
        "navigation: rejected read leaves undo unchanged",
        "navigation: rejected read leaves handles unchanged",
        "fresh-session replay: identity: the recorded handle is stale_target (session)",
        "fresh-session replay: rejected replay step leaves selection unchanged",
        "fresh-session replay: rejected replay step leaves undo unchanged",
        "fresh-session replay: rejected replay step leaves handles unchanged",
    }),
    "accept_stale": ({"accept_stale": True}, {
        "out of order: delayed read is stale_target (revision)",
        "out of order: newer state: the published result stays MARKER-V2",
        "out of order: rejected read leaves selection unchanged",
        "out of order: rejected read leaves undo unchanged",
    }),
}


def run(flags):
    failed, errors = [], []
    for case in CASES:
        try:
            failed += case(flags).failed
        except Exception as e:  # not a detection: an unrelated exception fails the run
            errors.append(f"{case.__name__}: {type(e).__name__}: {e}")
    return failed, errors


def main():
    print("simulated host run (synthetic documents; not an installed browser or frame transport)")
    ok = True
    for name, (flags, expected) in HOSTS.items():
        failed, errors = run(flags)
        match = set(failed) == expected and len(failed) == len(set(failed)) and not errors
        ok = ok and match
        verdict = "as expected" if match else "UNEXPECTED"
        print(f"\nhost {name}: {len(failed)} failed assertion(s), {len(errors)} error(s): {verdict}")
        for line in failed:
            print(f"  FAIL {line}")
        for line in errors:
            print(f"  ERROR {line}")
        for line in sorted(expected - set(failed)):
            print(f"  MISSED expected failure: {line}")
    rebind, stale = HOSTS["rebind"][1], HOSTS["accept_stale"][1]
    ok = ok and not (rebind & stale)
    print("\nidentity assertion trips only under rebind; newer-state only under accept_stale:",
          "yes" if not (rebind & stale) else "NO")
    print("result:", "pass" if ok else "fail")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
