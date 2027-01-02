#!/usr/bin/env python3
"""Prevention example: disposable local servers with an owned lifecycle. Standard library only.

Usage: owned_servers.py          run every case, print evidence, exit 0 when all pass
       owned_servers.py --child MARKER   (internal) a subprocess fixture

Every server binds 127.0.0.1 on port 0, signals ready only after a bounded request returns its
unique run marker, and is closed by the run that started it. The harness owns one separate
control listener for the whole run; no teardown and no sweep may stop it. Evidence is limited
to the endpoints this run created. Nothing else on the host is touched.
"""
import contextlib, http.server, json, os, signal, socket, subprocess, sys, tempfile
import threading, time, urllib.request, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
WAIT = 5.0  # every wait is bounded by this many seconds


class Cancelled(Exception):
    pass


def handler_for(marker):
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = marker.encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass
    return H


def fetch(addr, timeout=1.0):
    with urllib.request.urlopen(f"http://{addr[0]}:{addr[1]}/", timeout=timeout) as r:
        return r.read().decode()


def wait_ready(addr, marker):
    """Ready means this run's marker came back, not merely that the port accepts connections."""
    deadline = time.monotonic() + WAIT
    while time.monotonic() < deadline:
        with contextlib.suppress(OSError):
            if fetch(addr, 0.5) == marker:
                return
        time.sleep(0.05)
    raise TimeoutError(f"{addr} never answered with {marker}")


def listening(port):
    """lsof evidence for one port this run created; a refused connect is the fallback."""
    with contextlib.suppress(FileNotFoundError):
        out = subprocess.run(["lsof", "-b", "-w", "-nP", f"-iTCP@127.0.0.1:{port}", "-sTCP:LISTEN", "-t"],
                             capture_output=True, text=True, timeout=WAIT).stdout
        return bool(out.strip())
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


@contextlib.contextmanager
def thread_fixture(name, fail_start=False):
    """An in-process fixture. Cleanup is registered the moment each resource exists."""
    marker = f"{name}-{uuid.uuid4().hex[:8]}"
    with contextlib.ExitStack() as stack:
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler_for(marker))
        stack.callback(srv.server_close)  # the socket is ours from here on
        if fail_start:  # bound, serve loop never started: do not call shutdown(), it would hang
            raise RuntimeError(f"{name}: startup failed after bind", srv.server_address)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        stack.callback(t.join, WAIT)
        stack.callback(srv.shutdown)  # runs before join, after the loop is known to be running
        wait_ready(srv.server_address, marker)
        yield srv.server_address, marker


@contextlib.contextmanager
def child_fixture(name, run_id):
    """A subprocess fixture. The handle, run id and endpoint stay with the owner."""
    marker = f"{name}-{uuid.uuid4().hex[:8]}"
    p = subprocess.Popen([sys.executable, __file__, "--child", marker],
                         stdout=subprocess.PIPE, text=True, start_new_session=True)
    try:
        port = int(p.stdout.readline())
        addr = ("127.0.0.1", port)
        owner = {"run": run_id, "pid": p.pid, "pgid": p.pid, "addr": addr, "marker": marker}
        wait_ready(addr, marker)
        yield addr, marker, owner
    finally:
        stop_child(p)


def stop_child(p):
    if p.poll() is None:
        p.terminate()
        try:
            p.wait(WAIT)
        except subprocess.TimeoutExpired:  # our own child, so escalation is ours to make
            p.kill()
            p.wait(WAIT)
    if p.stdout:
        p.stdout.close()


def child_main(marker):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler_for(marker))
    signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=srv.shutdown).start())
    print(srv.server_address[1], flush=True)
    srv.serve_forever()
    srv.server_close()


def owner_main(record_path, run_id):
    """An owner that writes its ownership record, then is killed abruptly by the supervisor."""
    marker = f"orphan-{uuid.uuid4().hex[:8]}"
    p = subprocess.Popen([sys.executable, __file__, "--child", marker],
                         stdout=subprocess.PIPE, text=True, start_new_session=True)
    try:
        port = int(p.stdout.readline())
        wait_ready(("127.0.0.1", port), marker)
        rec = {"run": run_id, "pid": p.pid, "pgid": p.pid, "addr": ["127.0.0.1", port],
               "marker": marker}
        with open(record_path + ".tmp", "w") as f:
            json.dump(rec, f)
        os.replace(record_path + ".tmp", record_path)
    except BaseException:
        stop_child(p)  # an owner that fails before its record exists still cleans up
        raise
    time.sleep(60)  # stands in for work; the supervisor kills this process long before


# ---------------------------------------------------------------- harness

results = []


def check(case, ok, detail):
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {case:<22} {detail}")


def gone(case, addrs, control):
    left = [a[1] for a in addrs if listening(a[1])]
    check(case, not left and fetch(control[0]) == control[1],
          f"owned listeners left {left or 0}; lsof on {[a[1] for a in addrs]}; control answers")


def run_cases(control):
    run_id = uuid.uuid4().hex[:8]

    # 1. Concurrency: two fixtures at once, unique addresses, distinct markers.
    with thread_fixture("alpha") as (a, ma), thread_fixture("beta") as (b, mb):
        check("concurrent", a != b and ma != mb and fetch(a) == ma and fetch(b) == mb,
              f"{a[1]} -> {ma}, {b[1]} -> {mb}")
        # Negative control: swap the expected markers. Both ports are open, so an open-port
        # check would pass; the marker check fails, which is the point.
        open_only = listening(a[1]) and listening(b[1])
        swapped = fetch(a) == mb or fetch(b) == ma
        check("swapped-markers", open_only and not swapped,
              "both ports open (open-port check passes); swapped markers match nothing")
    gone("success", [a, b], control)

    # 2. Failure: an assertion inside the block still runs the same teardown.
    seen = []
    with contextlib.suppress(AssertionError):
        with thread_fixture("alpha") as (a, _), thread_fixture("beta") as (b, _):
            seen += [a, b]
            assert False, "simulated test failure"
    gone("failure", seen, control)

    # 3. Startup error after partial acquisition: alpha is up, beta binds then fails.
    seen = []
    try:
        with contextlib.ExitStack() as stack:
            a, _ = stack.enter_context(thread_fixture("alpha"))
            seen.append(a)
            stack.enter_context(thread_fixture("beta", fail_start=True))
    except RuntimeError as e:
        seen.append(e.args[1])  # beta's bound address: its socket must be closed too
    gone("startup-error", seen, control)

    # 4. Cooperative cancellation with both fixtures active.
    cancel, seen = threading.Event(), []
    threading.Timer(0.2, cancel.set).start()
    with contextlib.suppress(Cancelled):
        with thread_fixture("alpha") as (a, ma), thread_fixture("beta") as (b, mb):
            seen += [a, b]
            deadline = time.monotonic() + WAIT
            while time.monotonic() < deadline:
                assert fetch(a) == ma and fetch(b) == mb
                if cancel.wait(0.05):
                    raise Cancelled
    gone("cancellation", seen, control)

    # 5. Subprocess fixtures: the owner keeps handle, run id and endpoint, and stops them.
    seen = []
    with child_fixture("gamma", run_id) as (a, ma, oa), child_fixture("delta", run_id) as (b, mb, ob):
        seen += [a, b]
        check("subprocess-owned", oa["pid"] != ob["pid"] and fetch(a) == ma and fetch(b) == mb,
              f"pids {oa['pid']},{ob['pid']} run {run_id}")
    gone("subprocess-teardown", seen, control)

    # 6. Abrupt owner exit: a supervisor reaps only what the ownership record proves is ours.
    supervise(run_id, control)


def proven(rec):
    """Ownership holds only when the recorded endpoint still answers with the recorded marker."""
    with contextlib.suppress(OSError):
        return fetch(tuple(rec["addr"])) == rec["marker"]
    return False


def supervise(run_id, control):
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "owner.json")
        owner = subprocess.Popen([sys.executable, __file__, "--owner", path, run_id])
        try:
            deadline = time.monotonic() + WAIT
            while not os.path.exists(path) and time.monotonic() < deadline:
                time.sleep(0.05)
        finally:
            owner.kill()  # SIGKILL: no finally block in the owner runs, its child is left behind
            owner.wait(WAIT)
        if not os.path.exists(path):
            return check("abrupt-exit", False, "owner wrote no record in time; nothing to reap")
        with open(path) as record:
            rec = json.load(record)
        survived = listening(rec["addr"][1])

        # Unclear ownership, checked while the orphan is live: a record whose marker does not
        # match the endpoint is reported for review and never acted on.
        stale = dict(rec, marker="someone-else")
        unclear = not proven(stale)
        if unclear:
            print(f"REVIEW survivor pid {stale['pid']} on {stale['addr'][1]}: "
                  "marker does not match, ownership unclear, left alone")
        check("unclear-ownership", unclear and fetch(tuple(rec["addr"])) == rec["marker"],
              f"live endpoint {rec['addr'][1]}, mismatched record: reported, still answering")

        if rec["run"] == run_id and proven(rec):
            try:
                os.killpg(rec["pgid"], signal.SIGTERM)
            except ProcessLookupError:
                pass
            except PermissionError:
                # This orphan is not our child. Verify a zombie or a vanished PID.
                leader = rec["pgid"]  # owner_main starts the server in its own session
                state = subprocess.run(["ps", "-p", str(leader), "-o", "stat="],
                                       capture_output=True, text=True, timeout=WAIT)
                if state.returncode or not state.stdout.strip().startswith("Z"):
                    try:
                        os.kill(leader, 0)
                    except ProcessLookupError:
                        pass
                    else:
                        raise
            deadline = time.monotonic() + WAIT
            while listening(rec["addr"][1]) and time.monotonic() < deadline:
                time.sleep(0.05)
            check("abrupt-exit", survived and not listening(rec["addr"][1]),
                  f"orphan on {rec['addr'][1]} survived owner kill, reaped by record + marker")
        else:
            print(f"REVIEW survivor pid {rec['pid']} on {rec['addr'][1]}: ownership not proven, left alone")
            check("abrupt-exit", False, "ownership unclear; reported, not killed")
        gone("abrupt-exit-teardown", [tuple(rec["addr"])], control)


def main():
    if sys.argv[1:2] == ["--child"]:
        return child_main(sys.argv[2])
    if sys.argv[1:2] == ["--owner"]:
        return owner_main(sys.argv[2], sys.argv[3])

    # The harness owns the control listener: a separate long-running process.
    cmarker = f"control-{uuid.uuid4().hex[:8]}"
    ctl = subprocess.Popen([sys.executable, __file__, "--child", cmarker],
                           stdout=subprocess.PIPE, text=True, start_new_session=True)
    try:
        control = (("127.0.0.1", int(ctl.stdout.readline())), cmarker)
        wait_ready(*control)
        print(f"control listener pid {ctl.pid} on {control[0][1]}")
        run_cases(control)

        # The read-only sweep leaves the control alone and never suggests it.
        sweep = [subprocess.run([sys.executable, os.path.join(HERE, "sweep.py"), flag],
                                capture_output=True, text=True, timeout=60)
                 for flag in ("--each", "--kill-list")]
        saw = str(ctl.pid) in sweep[0].stdout.split()  # the sweep did see the control
        suggested = str(ctl.pid) in sweep[1].stdout.split()
        check("sweep-read-only", all(r.returncode == 0 for r in sweep) and saw
              and not suggested and fetch(control[0]) == control[1],
              f"sweep saw control: {saw}; suggested: {suggested}; control answers")
    finally:
        stop_child(ctl)  # released only after every survival assertion above
    check("control-released", not listening(control[0][1]), f"port {control[0][1]} closed by its owner")

    failed = results.count(False)
    print(f"{len(results) - failed}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
