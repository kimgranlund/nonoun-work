"""Plan one dedicated subdomain CNAME from a sanitized Cloudflare inventory. No network."""
import argparse
import json
import re
from pathlib import Path


def hostname(value):
    if not isinstance(value, str):
        raise ValueError("expected a DNS name")
    name = value.lower().removesuffix(".")
    labels = name.split(".")
    if (len(name) > 253 or len(labels) < 2 or labels[-1].isdigit()
            or not all(re.fullmatch(r"[a-z0-9](?:[-a-z0-9]{0,61}[a-z0-9])?", x) for x in labels)):
        raise ValueError("use fully qualified ASCII hostnames without paths or wildcards")
    return name


def plan(data):
    if not isinstance(data, dict) or set(data) != {
        "zone", "host", "target", "proxied", "attached", "complete", "records"
    }:
        raise ValueError("expected zone, host, target, proxied, attached, complete and records")
    zone, host, target = [hostname(data[k]) for k in ("zone", "host", "target")]
    if not host.endswith("." + zone) or host == target:
        raise ValueError("expected a subdomain in this zone and a distinct target")
    if any(type(data[k]) is not bool for k in ("proxied", "attached", "complete")):
        raise ValueError("use booleans for proxied, attached and complete")
    if not data["complete"] or not data["attached"]:
        raise ValueError("confirm a complete inventory and the host binding before planning DNS")
    if not isinstance(data["records"], list):
        raise ValueError("records must be a list")
    desired = dict(name=host, type="CNAME", content=target, proxied=data["proxied"])
    result = dict(zone=zone, desired=desired, action="review", preserve=[])
    exact = []
    for row in data["records"]:
        if not isinstance(row, dict) or not {"name", "type"} <= row.keys() or not isinstance(row["type"], str):
            raise ValueError("invalid record")
        name = row["name"]
        if not isinstance(name, str):
            raise ValueError("invalid record name")
        wildcard = name.startswith("*.")
        base = hostname(name.removeprefix("*."))
        if not (base == zone or base.endswith("." + zone)):
            raise ValueError("record outside selected zone")
        kind = row["type"].upper()
        if not re.fullmatch("[A-Z][A-Z0-9]*", kind):
            raise ValueError("invalid record type")
        if wildcard or base != host:
            result["preserve"].append([name, kind])
        else:
            exact.append(row)
    if not exact:
        return dict(result, action="create", undo="remove only this new record while binding remains")
    if len(exact) != 1 or exact[0]["type"].upper() != "CNAME":
        return dict(result, reason="inspect existing records", types=sorted(x["type"] for x in exact))
    row = exact[0]
    if type(row.get("proxied")) is not bool:
        raise ValueError("missing CNAME proxy state")
    before = dict(name=host, type="CNAME", content=hostname(row.get("content")), proxied=row["proxied"])
    if before != desired:
        return dict(result, before=before, reason="target or proxy mode differs")
    return dict(result, action="keep")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("snapshot", type=Path)
    cli.add_argument("--recheck", type=Path, help="fresh inventory immediately before a write")
    args = cli.parse_args()
    try:
        data = json.loads(args.snapshot.read_text())
        result = plan(data)
        if args.recheck:
            fresh = json.loads(args.recheck.read_text())
            if plan(fresh) != result or fresh != data:
                raise ValueError("inventory changed, discard the plan and inspect again")
    except (OSError, ValueError) as error:
        cli.error(str(error))
    print(json.dumps(result, indent=2))
    return 1 if result["action"] == "review" else 0


if __name__ == "__main__":
    raise SystemExit(main())
