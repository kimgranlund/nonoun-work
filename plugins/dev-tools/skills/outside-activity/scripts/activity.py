"""Read conversations and forks from github.com, using gh's credentials."""
import argparse
import json
import re
import subprocess
from datetime import date, datetime, timedelta, timezone
from pathlib import Path


def read(endpoint, query=None, **variables):
    command = ["gh", "api", "--hostname", "github.com", endpoint]
    payload = None
    if query:
        command.extend(["--method", "POST", "--input", "-"])
        payload = json.dumps({"query": query, "variables": variables}).encode()
    else:
        command.extend(["--method", "GET"])
    result = subprocess.run(command, input=payload, capture_output=True, check=True, timeout=90)
    answer = json.loads(result.stdout)
    if not query:
        return answer
    if answer.get("errors"):
        raise ValueError("incomplete query")
    return answer["data"]["root"]


def rest(repo, path, options):
    page = 1
    while True:
        rows = read(f"repos/{repo}/{path}?per_page=100&page={page}&{options}")
        if not isinstance(rows, list):
            raise ValueError("missing page")
        yield from rows
        if len(rows) < 100:
            return
        page += 1


# Follow each nested connection separately when the first batch overflows.
PAGE = "pageInfo { hasNextPage endCursor }"
AUTHOR = "author { login __typename } url body"
REVIEW = "submittedAt state " + AUTHOR
REPLY = "createdAt " + AUTHOR


def batch(name, fields):
    return f"{name}(first:20) {{ {PAGE} nodes {{ {fields} }} }}"


COMMENT = "id " + REPLY + " " + batch("replies", REPLY)
DISCUSSION = "id title " + REPLY + " " + batch("comments", COMMENT)
PULL = "id number " + batch("reviews", REVIEW)


def connection(repo, name, fields, parent=None, typename=None):
    if parent is None:
        owner, project = repo.split("/")
        params = "$owner:String!, $project:String!"
        variables = dict(owner=owner, project=project)
        root = "repository(owner:$owner,name:$project) {"
        end = "}"
        page = None
    else:
        params = "$id:ID!"
        variables = dict(id=parent["id"])
        root = "node(id:$id) { ... on " + typename + " {"
        end = "}}"
        page = parent[name]
        if page is None:
            raise ValueError("missing nested page")
    query = (f"query({params}, $cursor:String) {{ root: {root} "
             f"{name}(first:20,after:$cursor) {{ {PAGE} nodes {{ {fields} }} }} {end} }}")
    cursor = None
    while True:
        if page is None:
            page = read("graphql", query, cursor=cursor, **variables)[name]
        if not isinstance(page["nodes"], list):
            raise ValueError("missing nodes")
        yield from page["nodes"]
        info = page["pageInfo"]
        if info["hasNextPage"] is False:
            return
        if not info["endCursor"] or cursor == info["endCursor"]:
            raise ValueError("missing cursor")
        cursor = info["endCursor"]
        page = None


def reviews(repo):
    for pull in connection(repo, "pullRequests", PULL):
        for row in connection(repo, "reviews", REVIEW, pull, "PullRequest"):
            if row["state"] != "PENDING":
                yield ("review", pull["number"], row["submittedAt"], row["author"],
                       row["url"], row["body"] or row["state"])


def discussions(repo):
    for topic in connection(repo, "discussions", DISCUSSION):
        thread = topic["id"]
        yield ("discussion", thread, topic["createdAt"], topic["author"],
               topic["url"], topic["title"])
        for comment in connection(repo, "comments", COMMENT, topic, "Discussion"):
            yield ("discussion-comment", thread, comment["createdAt"], comment["author"],
                   comment["url"], comment["body"])
            for reply in connection(repo, "replies", REPLY, comment, "DiscussionComment"):
                yield ("discussion-reply", thread, reply["createdAt"], reply["author"],
                       reply["url"], reply["body"])


def issues(repo, since):
    for row in rest(repo, "issues", "state=all&since=" + since):
        kind = "pull-request" if "pull_request" in row else "issue"
        yield kind, row["number"], row["created_at"], row["user"], row["html_url"], row["title"]


def comments(repo, since, review=False):
    path, key, kind = (("pulls/comments", "pull_request_url", "review-comment") if review
                       else ("issues/comments", "issue_url", "comment"))
    for row in rest(repo, path, "since=" + since):
        thread = int(row[key].rsplit("/", 1)[1])
        yield kind, thread, row["created_at"], row["user"], row["html_url"], row["body"]


def forks(repo):
    for row in rest(repo, "forks", "sort=newest"):
        yield "fork", None, row["created_at"], row["owner"], row["html_url"], row["full_name"]


def excerpt(value):
    # Remove terminal sequences before replacing any remaining control or format characters.
    value = re.sub(r"(?:\x1b\[|\x9b)[0-?]*[ -/]*[@-~]", "", value or "")
    clean = "".join(c if c.isprintable() else " " for c in value)
    return " ".join(clean.split())[:200]


FAILURES = (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError)


def scan(repo, start, owner, excluded, errors):
    # REST's since is exclusive. GitHub timestamps have second resolution.
    since = (start - timedelta(seconds=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    sources = {"issues/pulls": issues(repo, since), "comments": comments(repo, since),
               "review-comments": comments(repo, since, True), "reviews": reviews(repo),
               "discussions": discussions(repo), "forks": forks(repo)}
    answers = {}
    items = []
    for source, rows in sources.items():
        failed = False
        try:
            for kind, thread, stamp, user, url, body in rows:
                when = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
                if when < start:
                    continue
                # A deleted account can leave a null author in an otherwise valid page.
                if not user or not user.get("login"):
                    failed = True
                    continue
                author = user["login"]
                account = author.lower()
                if (user.get("type", user.get("__typename")) == "Bot"
                        or account.endswith("[bot]")):
                    continue
                if account == owner:
                    if kind in {"comment", "review", "review-comment",
                                "discussion-comment", "discussion-reply"}:
                        answers[thread] = max(when, answers.get(thread, start))
                elif account not in excluded:
                    if not url.startswith("https://github.com/"):
                        raise ValueError("missing metadata")
                    items.append((thread, when, dict(date=stamp, repository=repo, kind=kind,
                                                     author=author, link=url, quote=excerpt(body))))
        except FAILURES:
            failed = True
        if failed:
            errors.append(f"{repo} {source}")
    for thread, when, item in items:
        item["answered"] = answers.get(thread, start) > when
        yield item


def day(text):
    # Python 3.11 and newer would also take 20261201, and older ones would not.
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text, re.ASCII):
        raise ValueError("expected YYYY-MM-DD")
    return date.fromisoformat(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repositories", nargs="*", metavar="OWNER/REPO")
    parser.add_argument("--file", type=Path, help="one OWNER/REPO per line")
    parser.add_argument("--since", type=day, required=True, metavar="YYYY-MM-DD")
    parser.add_argument("--owner", help="account answering, defaults to the signed-in user")
    parser.add_argument("--exclude", action="append", default=[], metavar="LOGIN")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_intermixed_args()
    repos = args.repositories
    if args.file:
        try:
            repos.extend(line.strip() for line in args.file.read_text(encoding="utf-8").splitlines()
                         if line.strip() and not line.lstrip().startswith("#"))
        except (OSError, UnicodeError):
            parser.error("cannot read repository file")
    if not repos or any(not re.fullmatch(r"[\w-]+/[\w.-]+", r, re.ASCII)
                        or r.split("/")[1] in (".", "..") for r in repos):
        parser.error("expected OWNER/REPO")
    if any(not re.fullmatch(r"[A-Za-z0-9_-]+", name) for name in
           args.exclude + ([args.owner] if args.owner is not None else [])):
        parser.error("use bare account names without @")
    if args.since == date.min:
        parser.error("start date is too early")
    start = datetime.combine(args.since, datetime.min.time(), timezone.utc)
    errors, items = [], []
    excluded = {name.lower() for name in args.exclude}
    try:
        owner = (args.owner or read("user")["login"]).lower()
        if not owner:
            raise ValueError("missing account")
    except FAILURES:
        errors.append("owner (user)")
    else:
        for repo in dict.fromkeys(r.lower() for r in repos):
            items.extend(scan(repo, start, owner, excluded, errors))
    items.sort(key=lambda row: (row["answered"], row["date"], row["repository"], row["link"]))
    if args.json:
        print(json.dumps(dict(items=items, errors=errors)))
    else:
        for error in errors:
            print("Incomplete read:", error)
        for item in items:
            print("{date} {repository} {kind} @{author} {link}".format(**item),
                  "answered" if item["answered"] else "unanswered",
                  json.dumps(item["quote"], ensure_ascii=False))
        if not items and not errors:
            print("No outside activity.")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
