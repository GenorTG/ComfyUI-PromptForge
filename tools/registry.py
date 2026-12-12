#!/usr/bin/env python3
"""Read the Comfy registry from a terminal: version status, scan reasons, what Manager will install.

The registry website only lists versions that passed the automated scan, and it hides the scan
verdict. This script talks to the same public API the website and ComfyUI-Manager use, including
the `include_status_reason` parameter that returns the actual finding text.

Examples
    python tools/registry.py status ComfyUI-PromptForge
    python tools/registry.py reasons ComfyUI-PromptForge
    python tools/registry.py reasons ComfyUI-PromptForge 2.7.1 --json
    python tools/registry.py watch ComfyUI-PromptForge --version 4.1.3
    python tools/registry.py install ComfyUI-PromptForge
    python tools/registry.py nodes genortg

Status values
    NodeVersionStatusPending   the automated scan is still running
    NodeVersionStatusActive    scanned and approved: this is what Manager installs
    NodeVersionStatusFlagged   a finding or a manual hold; installable, but not "latest"
    NodeVersionStatusBanned    removed by moderation; Manager skips it
    NodeVersionStatusDeleted   withdrawn
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.comfy.org"
TIMEOUT = 20
STATUS_COLORS = {"NodeVersionStatusActive": "ok", "NodeVersionStatusPending": "wait",
                 "NodeVersionStatusFlagged": "flag", "NodeVersionStatusBanned": "ban",
                 "NodeVersionStatusDeleted": "gone"}


def fetch(path, **params):
    url = API + path
    if params:
        query = "&".join(f"{key}={urllib.parse.quote(str(value))}" for key, value in params.items() if value not in (None, ""))
        if query:
            url += "?" + query
    request = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "samurai-forge-registry/1"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise SystemExit(f"not found: {path}")
        raise SystemExit(f"registry answered {error.code} for {path}: {error.read().decode('utf-8', 'replace')[:300]}")
    except urllib.error.URLError as error:
        raise SystemExit(f"cannot reach {API}: {error.reason}")


def parsed(reason):
    """The API returns the reason as JSON, as a JSON-encoded string, or as a reviewer note."""
    if isinstance(reason, str):
        text = reason.strip()
        if text.startswith(("[", "{")):
            try:
                return json.loads(text)
            except ValueError:
                return reason
    return reason


def reason_summary(reason):
    """The finding kinds in a status reason, which may be a list of scan hits or a reviewer message."""
    reason = parsed(reason)
    if isinstance(reason, dict):
        return reason.get("message") or "reviewer note"
    if isinstance(reason, list):
        kinds = []
        for item in reason:
            kind = item.get("issue_type") or item.get("scanner") or "finding"
            where = item.get("file_path") or ""
            line = item.get("line_number")
            kinds.append(f"{kind}" + (f" ({where}:{line})" if where and line else f" ({where})" if where else ""))
        return "; ".join(dict.fromkeys(kinds)) or "finding"
    return str(reason or "no reason given")


def versions(node, statuses=None, reasons=True):
    params = {"limit": 100, "include_status_reason": "true" if reasons else None}
    if statuses:
        params["statuses"] = statuses
    return fetch(f"/nodes/{node}/versions", **params)


def cmd_status(args):
    listed = versions(args.node)
    if args.json:
        print(json.dumps(listed, indent=2))
        return 0
    print(f"{'version':<12} {'status':<14} {'created':<20} reason")
    for entry in listed:
        status = entry.get("status", "")
        print(f"{entry.get('version', ''):<12} {STATUS_COLORS.get(status, status):<14} "
              f"{str(entry.get('createdAt', ''))[:19]:<20} {reason_summary(entry.get('status_reason'))[:90]}")
    flagged = [entry for entry in listed if entry.get("status") != "NodeVersionStatusActive"]
    if flagged:
        print(f"\n{len(flagged)} of {len(listed)} versions are not Active. "
              f"`reasons {args.node} <version>` prints the full finding.")
    return 0


def cmd_reasons(args):
    listed = versions(args.node)
    wanted = [entry for entry in listed if not args.version or entry.get("version") == args.version]
    if not wanted:
        raise SystemExit(f"no version {args.version!r} for {args.node}")
    if args.json:
        print(json.dumps([{"version": entry.get("version"), "status": entry.get("status"),
                           "reason": entry.get("status_reason")} for entry in wanted], indent=2))
        return 0
    for entry in wanted:
        print(f"== {entry.get('version')}  {entry.get('status')}")
        reason = parsed(entry.get("status_reason"))
        if isinstance(reason, list):
            for item in reason:
                print(f"  - {item.get('issue_type')} ({item.get('scanner')}), severity {item.get('severity')}")
                print(f"    file: {item.get('file_path')}:{item.get('line_number')}")
                if item.get("description"):
                    print(f"    what: {item['description']}")
                snippet = (item.get("line_snippet") or "").strip()
                if snippet:
                    print(f"    line: {snippet[:160]}")
                tags = item.get("admin_tags") or []
                if tags:
                    print(f"    tags: {', '.join(tags)}")
        elif isinstance(reason, dict):
            print(f"  {reason.get('message') or reason}")
            history = reason.get("statusHistory") or []
            for step in history:
                print(f"    {step.get('status')}: {step.get('message')} ({step.get('by')})")
        elif reason:
            print(f"  {reason}")
        else:
            print("  no reason published")
        print()
    return 0


def cmd_info(args):
    node = fetch(f"/nodes/{args.node}")
    latest = node.get("latest_version") or {}
    data = {"id": node.get("id"), "name": node.get("name"), "publisher": (node.get("publisher") or {}).get("id"),
            "repo": node.get("repository"), "downloads": node.get("downloads"), "stars": node.get("github_stars"),
            "latest_version": latest.get("version"), "latest_status": latest.get("status"),
            "latest_download": latest.get("downloadUrl"), "status": node.get("status")}
    if args.json:
        print(json.dumps(data, indent=2))
        return 0
    for key, value in data.items():
        print(f"{key:<16} {value}")
    return 0


def cmd_install(args):
    """What ComfyUI Manager / `comfy node install` resolves to: the newest non-banned version."""
    data = fetch(f"/nodes/{args.node}/install")
    if args.json:
        print(json.dumps(data, indent=2))
        return 0
    latest = data.get("latest_version") or data
    print(f"install resolves to {latest.get('version')} ({latest.get('status')})")
    if data.get("download_url") or latest.get("downloadUrl"):
        print(f"download: {data.get('download_url') or latest.get('downloadUrl')}")
    return 0


def cmd_nodes(args):
    data = fetch(f"/publishers/{args.publisher}/nodes")
    entries = data.get("nodes") if isinstance(data, dict) else data
    if args.json:
        print(json.dumps(entries, indent=2))
        return 0
    for entry in entries or []:
        latest = entry.get("latest_version") or {}
        print(f"{entry.get('id'):<40} {entry.get('name') or '':<34} {latest.get('version', ''):<10} {latest.get('status', '')}")
    return 0


def cmd_watch(args):
    """Poll until a version leaves Pending, or the status changes, whichever happens first."""
    seen = None
    while True:
        listed = versions(args.node)
        entry = next((item for item in listed if item.get("version") == args.version), None) if args.version else \
            (next((item for item in listed if item.get("status") != "NodeVersionStatusActive"), None) or (listed[0] if listed else None))
        if entry is None:
            print("version not listed yet; waiting", flush=True)
        else:
            status = entry.get("status")
            if status != seen:
                print(time.strftime("%H:%M:%S"), entry.get("version"), status, reason_summary(entry.get("status_reason"))[:120], flush=True)
                seen = status
            if status != "NodeVersionStatusPending":
                break
        if args.once:
            break
        time.sleep(max(10, args.interval))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", action="store_true", help="print the raw JSON")
    sub = parser.add_subparsers(dest="command", required=True)

    status = sub.add_parser("status", help="every version with its status and a one-line reason")
    status.add_argument("node")
    status.set_defaults(run=cmd_status)

    reasons = sub.add_parser("reasons", help="the full scan / reviewer findings")
    reasons.add_argument("node")
    reasons.add_argument("version", nargs="?")
    reasons.set_defaults(run=cmd_reasons)

    info = sub.add_parser("info", help="node summary and latest version")
    info.add_argument("node")
    info.set_defaults(run=cmd_info)

    install = sub.add_parser("install", help="the version ComfyUI Manager would install")
    install.add_argument("node")
    install.set_defaults(run=cmd_install)

    nodes = sub.add_parser("nodes", help="every node of a publisher")
    nodes.add_argument("publisher")
    nodes.set_defaults(run=cmd_nodes)

    watch = sub.add_parser("watch", help="poll a version until its status changes")
    watch.add_argument("node")
    watch.add_argument("--version")
    watch.add_argument("--interval", type=int, default=60)
    watch.add_argument("--once", action="store_true")
    watch.set_defaults(run=cmd_watch)

    for subparser in (status, reasons, info, install, nodes, watch):
        subparser.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="print the raw JSON")

    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
