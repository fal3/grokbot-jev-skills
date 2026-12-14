#!/usr/bin/env python3
"""Labeled synthetic monitor and snippet-selection trials. Offline unless explicitly requested."""
import argparse
import datetime
import http.client
import io
import json
import math
import os
import re
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import zipfile

from quiet_replay import EVENTS, disposition
from synthetic_cases import SEARCH, WAKE, snippets, state

PIN = "6e606eb66389b6556d694bb1069bc5a9c8288f7b"
TOP_K = 2
RATE = 0.042 / 1_000_000


def mandatory():
    seen, missed, duplicates = set(), 0, 0
    for build, event, required in EVENTS:
        key = (build, event, 1)
        alert = disposition(build, event, seen) == "alert"
        if alert:
            duplicates += key in seen
            seen.add(key)
        missed += required and not alert
    return {"missed_mandatory": missed, "duplicate_alerts": duplicates, "alerts": len(seen)}


def keyword_rule(previous, change):
    """A small conventional baseline for the ambiguous stream."""
    return previous != change and bool(re.search(
        r"\b(failed|error|blocked|stuck|missing|finished|approval|decision|expired|delayed)\b",
        change, re.IGNORECASE))


def wake_score(choices):
    labels = [label for _, _, label in WAKE]
    if len(choices) != len(labels) or any(type(x) is not bool for x in choices):
        raise ValueError("expected one yes/no per update")
    return {"decisions": len(labels), "correct": sum(a == b for a, b in zip(choices, labels)),
            "false_alarms": sum(a and not b for a, b in zip(choices, labels)),
            "missed_useful": sum(b and not a for a, b in zip(choices, labels))}


def search_score(choices):
    if len(choices) != len(SEARCH):
        raise ValueError("missing search results")
    hits = selected = relevant = total = 0
    for picks, (_, texts, expected) in zip(choices, SEARCH):
        if (not isinstance(picks, list) or any(type(p) is not int or p not in range(len(texts)) for p in picks)
                or len(set(picks)) != len(picks)):
            raise ValueError("expected distinct valid snippet IDs")
        hits += len(set(picks) & set(expected))
        relevant += len(expected)
        total += len(texts)
        selected += len(picks)
    return {"selected": selected, "relevant": relevant, "hits": hits,
            "avoided_vs_all": total - selected, "precision": round(hits / selected, 3) if selected else None,
            "recall": round(hits / relevant, 3)}


def timings(times):
    return {"first_ms": round(times[0], 1), "median_ms": round(statistics.median(times), 1),
            "p95_ms": round(sorted(times)[math.ceil(len(times) * .95) - 1], 1)}


def evaluate(model):
    results = {}
    for task, cases, score in (("wake", WAKE, wake_score), ("search", SEARCH, search_score)):
        times, choices, usage = [], [], []
        for first, second, _ in cases:
            start = time.monotonic()
            answer, tokens = getattr(model, task)(first, second)
            times.append((time.monotonic() - start) * 1000)
            if task == "search" and len(answer) > TOP_K:
                raise ValueError("too many passages")
            choices.append(answer)
            usage.append(tokens)
        results[task] = dict(score(choices), **timings(times), choices=choices,
                             input_tokens=sum(usage) if None not in usage else None)
    return results


class Local:
    """Fixed loopback host, no proxy, redirects, credentials, cloud models or downloads."""
    def __init__(self, name):
        self.name = name
        info = self.post("show", {"model": name})
        if (info.get("remote_host") or info.get("remote_model") or not info.get("model_info")
                or "cloud" in name.lower()):
            raise SystemExit("Specify an installed local model.")
        self.output_tokens = 0

    @staticmethod
    def post(path, data):
        conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=150)
        try:
            conn.request("POST", "/api/" + path, json.dumps(data), {"Content-Type": "application/json"})
            resp = conn.getresponse()
            if resp.status != 200:
                raise SystemExit(f"Local model failed with HTTP {resp.status}")
            return json.loads(resp.read())
        finally:
            conn.close()

    def ask(self, instruction, data, shape):
        schema = {"type": "object", "required": ["answer"], "properties": {"answer": shape},
                  "additionalProperties": False}
        reply = self.post("chat", {"model": self.name, "stream": False, "format": schema, "think": False,
                                   "options": {"temperature": 0, "num_predict": 64, "num_ctx": 2048},
                                   "messages": [{"role": "system", "content": instruction},
                                                {"role": "user", "content": json.dumps(data)}]})
        if not reply.get("done") or reply.get("done_reason") == "length":
            raise SystemExit("Incomplete local result.")
        self.output_tokens += reply["eval_count"]
        return json.loads(reply["message"]["content"])["answer"], reply["prompt_eval_count"]

    def wake(self, previous, change):
        return self.ask("Return answer=true if the change merits an interruption given the purpose and last report.",
                        state(previous, change), {"type": "boolean"})

    def search(self, question, texts):
        return self.ask("Return up to two distinct zero-based indices of passages directly answering all or part "
                        "of the question. Use an empty list if none qualify.",
                        {"question": question, "passages": dict(enumerate(texts))},
                        {"type": "array", "items": {"type": "integer", "minimum": 0, "maximum": len(texts)-1},
                         "maxItems": TOP_K})


class TypeSafe:
    """Use the validated client from a trusted, clean pinned clone in this process only."""
    def __init__(self, checkout, work):
        if any(os.getenv(k) for k in ("TYPESAFE_BASE_URL", "JEV_PROXY_API_KEY", "TYPESAFE_MODEL")):
            raise SystemExit("Clear endpoint, proxy key and model overrides before benchmarking.")
        checkout = checkout.resolve(strict=True)

        def git(*args):
            return subprocess.check_output(["git", "-C", str(checkout), *args], text=True).strip()

        if (git("rev-parse", "HEAD") != PIN or git("status", "--porcelain", "--", "jevkit")
                or Path(git("rev-parse", "--show-toplevel")) != checkout):
            raise SystemExit("Use a trusted clean checkout of " + PIN)
        # A previous CLI run may have left ignored bytecode in the checkout.
        # Load only committed files from the pin, never those caches.
        archive = subprocess.check_output(["git", "--no-replace-objects", "-C", str(checkout),
                                           "archive", "--format=zip", PIN, "jevkit"])
        with zipfile.ZipFile(io.BytesIO(archive)) as package:
            package.extractall(work)
        sys.path.insert(0, str(work))
        from jevkit import client, decide, search, policy
        from jev_runtime import install_validation
        install_validation(client)
        self.decide = decide.decide
        self.drift_action = policy.load("cron-wake")["on_drift"]
        self.live = []
        self.gate = search.gate
        self.usage, self.models, self.drift = [], set(), 0
        self.calls = 0
        lock = threading.Lock()
        ask = client.ask

        def measured(data, questions, **kwargs):
            with lock:
                if self.calls >= 32 or len(json.dumps([data, questions])) > 20000:
                    raise client.JevError("benchmark_limit")
                self.calls += 1
            kwargs.update(provider="typesafe", retries=0)
            response = ask(data, questions, **kwargs)
            with lock:
                self.usage.append(response.get("input_tokens"))
                self.models.add(response.get("jev_model") or "unknown")
            return response

        client.ask = measured

    def tokens(self, start):
        part = self.usage[start:]
        return sum(part) if part and None not in part else None

    def wake(self, previous, change):
        start = len(self.usage)
        result = self.decide(state(previous, change), "cron-wake", mode="shadow", retries=0,
                             facts={"first_run": False, "source_failed": False}, record=False, timeout=12)
        if result["source"] != "jev" or result["action"] not in ("wake", "skip"):
            raise SystemExit("Stopped on Jev fallback: " + str(result.get("error")))
        self.drift += bool(result.get("drift"))
        # The pin replaces the rule action on drift outside shadow mode.
        self.live.append((self.drift_action if result.get("drift") else result["action"]) == "wake")
        return result["action"] == "wake", self.tokens(start)

    def search(self, question, texts):
        start = len(self.usage)
        result = self.gate(question, snippets(texts), today=datetime.date(2026, 12, 14), timeout=12, top_k=TOP_K)
        if result["status"] != "ok" or result["unjudged_ids"]:
            raise SystemExit("Stopped on incomplete search screening.")
        return [int(p[1:]) for p in result["selected_ids"]], self.tokens(start)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    models = parser.add_mutually_exclusive_group()
    models.add_argument("--ollama", metavar="LOCAL_MODEL", help="use an already installed local model")
    models.add_argument("--typesafe", type=Path, metavar="TRUSTED_CHECKOUT",
                        help="send synthetic prompts to the official TypeSafe API (may incur charges)")
    args = parser.parse_args()
    results = {"hard_rules": mandatory(),
               "keywords": wake_score([keyword_rule(a, b) for a, b, _ in WAKE]),
               "review_all_updates": wake_score([True] * len(WAKE)),
               "quiet_all_updates": wake_score([False] * len(WAKE)),
               "read_all": search_score([list(range(len(items))) for _, items, _ in SEARCH]),
               "first_two": search_score([list(range(TOP_K)) for _ in SEARCH])}
    if args.ollama:
        model = Local(args.ollama)
        results["local"] = dict(evaluate(model), model=args.ollama, output_tokens=model.output_tokens)
    if args.typesafe:
        with tempfile.TemporaryDirectory() as work:
            os.environ["HERMES_HOME"] = work
            model = TypeSafe(args.typesafe, work)
            try:
                metrics = evaluate(model)
            finally:
                print(f"TypeSafe requests attempted: {model.calls}, responses: {len(model.usage)}, "
                      f"reported input tokens: {model.tokens(0)}", file=sys.stderr)
            total = model.tokens(0)
            results["typesafe"] = dict(metrics, requests=model.calls, models=sorted(model.models),
                                       drifted_decisions=model.drift, projected_live=wake_score(model.live),
                                       list_usd=round(total * RATE, 9) if total is not None else None)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
