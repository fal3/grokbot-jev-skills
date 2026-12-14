#!/usr/bin/env python3
"""Replay a synthetic build monitor. Never send a notification or consult a provider."""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

# run, observation, expected alert. These builds have one attempt per event type.
EVENTS = (
    ("build-1", "running", False),
    ("build-1", "running", False),
    ("build-1", "failed", True),
    ("build-1", "failed", False),
    ("build-2", "running", False),
    ("build-2", "failed", True),
    ("build-3", "approval_required", True),
    ("build-3", "approval_required", False),
    ("build-3", "passed", False),
)


def disposition(build, event, acknowledged, attempt=1):
    """Return a proposal. The caller owns delivery and durable acknowledgements."""
    key = (build, event, attempt)
    if not build or not attempt:
        return "review"
    if key in acknowledged or event in ("running", "passed"):
        return "quiet"
    if event in ("failed", "approval_required"):
        return "alert"
    return "review"


def replay():
    seen = set()
    for build, event, expected in EVENTS:
        action = disposition(build, event, seen)
        if action == "alert":
            # Simulate successful delivery for this single run.
            seen.add((build, event, 1))
        if action != ("alert" if expected else "quiet"):
            raise ValueError("unexpected alert decision")
        yield build, event, action


def verify_cli(launcher, rows):
    """Optionally compare the installed, trusted Jev CLI with the same nine events."""
    from verify_skills import offline_environment

    with tempfile.TemporaryDirectory(prefix="quiet-replay-") as scratch:
        root = Path(scratch)
        env = offline_environment(root, launcher.resolve(strict=True))
        subprocess.run(["python3", "-c",
                        "import os,sys; sys.exit(os.getenv('GJS_OFFLINE_GUARD_ACTIVE') != '1')"],
                       env=env, cwd=root, check=True, timeout=10)
        previous = "No earlier report"
        for i, (build, event, action) in enumerate(rows):
            state = {"job": "Build watch", "purpose": "Alert once per new failure or approval per build.",
                     "changes": build + " " + event, "last_report": previous}
            (root / "state.json").write_text(json.dumps(state))
            (root / "facts.json").write_text(json.dumps({"first_run": i == 0, "source_failed": False}))
            result = subprocess.run(["jev", "decide", "--policy", "cron-wake", "--state", "state.json",
                                     "--facts", "facts.json"], cwd=root, env=env, text=True,
                                    capture_output=True, timeout=20, check=True)
            choice = json.loads(result.stdout)
            if (choice["sent_to_jev"] or choice["action"] != "wake"
                    or choice["source"] != ("code" if i == 0 else "fallback")
                    or (i and choice["error"] != "no_key")):
                raise ValueError("unexpected no-key result at event %d" % (i + 1))
            if action == "alert":
                previous = state["changes"]
    print("Verified 9 CLI wakes offline (1 first run, 8 no-key fallbacks).")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-cli", type=Path, metavar="JEV", help="also check a trusted local launcher")
    args = parser.parse_args()
    rows = list(replay())
    for build, event, action in rows:
        print(f"{build}  {event:18}  {action}")
    alerts = sum(row[2] == "alert" for row in rows)
    print(f"{len(rows)} events, {alerts} alerts, {len(rows) - alerts} quiet. No messages sent.")
    if args.verify_cli:
        verify_cli(args.verify_cli, rows)


if __name__ == "__main__":
    main()
