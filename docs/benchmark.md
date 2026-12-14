# When should a build monitor speak up?

A caller can turn nine build observations into three alerts without a model. A new failure on a second build counts even if the text matches. In the [offline replay](../tools/quiet_replay.py), the pinned CLI proposes nine wakes (one first-run rule and eight no-key fallbacks). The caller allows alerts at steps 3, 6 and 7. It misses zero required alerts and raises zero duplicates.

This fixture simulates acknowledgement. For a real monitor use a durable pending queue keyed by job, build, event and attempt. Confirm delivery before recording success. Reconcile uncertain deliveries. Keep mandatory triggers and source failures outside a classifier.

## Ambiguous updates

On December 14, 2026 we scored [16 independent pairs of old and new reports](../tools/synthetic_cases.py) with eight useful changes. Each model received the report, purpose and change without labels. The rules below compare what would be referred for attention. No notifications were sent.

| Policy | Correct | False alarms | Missed useful | Median / p95 per update |
| --- | ---: | ---: | ---: | ---: |
| Review all | 8/16 | 8 | 0 | Local rule |
| Keyword rule | 11/16 | 1 | 4 | Local rule |
| Jev in shadow mode, first run | 15/16 | 1 | 0 | 120 / 323 ms |
| Jev in shadow mode, repeat | 15/16 | 1 | 0 | 173 / 527 ms |
| Pinned policy in live mode, projected | 8/16 | 8 | 0 | Same provider decisions |
| Local Qwen, one run | 16/16 | 0 | 0 | 1,181 / 18,667 ms |

**Why the live result differs.** The [pinned policy](https://github.com/kerpopule/hermes-jev-skills/blob/6e606eb66389b6556d694bb1069bc5a9c8288f7b/jevkit/policies/cron-wake.json) was tuned for `jev-1.13.0`. TypeSafe returned `jev-1.14.0` on both runs. All 16 decisions flagged drift in each run. The live projection applies the policy's `on_drift: wake` to the same responses. Shadow mode exposes the rule answer for evaluation. Both shadow runs would interrupt on a routine upload reaching 40 percent. Keep the fallback intact and validate new versions on held-out data before trusting silence.

The keyword baseline matches a short list of explicit status terms in changed reports. It was added after the initial trial. This tiny, hand-labeled example illustrates tradeoffs. It cannot establish a production error rate. The mandatory rules run identically ahead of each option.

## Selecting passages

Six independent questions each have five synthetic search results. One has no answer. Methods can choose up to two results per question, except for the read-all baseline. A hit is one of the eight labeled passages. No pages were fetched. Avoided reads are a projection assuming one page per selected ID.

| Method | Selected / 30 | Hits / 8 | Precision | Recall | Median / p95 per question |
| --- | ---: | ---: | ---: | ---: | ---: |
| All | 30 | 8 | 26.7% | 100% | Local rule |
| First two | 12 | 3 | 25% | 37.5% | Local rule |
| Jev search, first run | 8 | 8 | 100% | 100% | 213 / 272 ms |
| Jev search, repeat | 8 | 8 | 100% | 100% | 310 / 407 ms |
| Local Qwen | 8 | 8 | 100% | 100% | 1,914 / 2,548 ms |

Both models would avoid 22 reads in this fixture. Jev runs the full search gate, including sufficiency checks. Qwen selects IDs in one call. We score only selection. No claims about answer quality, page costs or safety screening follow from this test.

## Cost and timing

Each Jev trial used 27 successful requests, with 12,399 input tokens for monitor decisions and 7,112 for search. At the [published TypeSafe price](https://help.typesafe.ai/articles/5187202169-how-much-does-jev-cost) of $0.042 per million input tokens with free output, that is **$0.000819462 per trial**. Both trials together used 39,022 tokens, or $0.001638924 at list price. These estimates use provider-reported tokens. We did not inspect an invoice. There were no failed provider calls.

The already-installed local model was `qwen3.8:latest` (27.3B, digest prefix `22130167c4c2`). Its 22 calls reported 2,209 prompt tokens and 149 output tokens, with zero hosted inference fees. Local hardware, power and setup costs are excluded. Ollama used JSON schemas, temperature zero, a 2,048-token context and thinking disabled. Providers tokenize and format prompts differently.

Elapsed wall time includes the first request, network time for Jev and model loading for the local run. The first local update took 18.7 seconds. p95 uses nearest rank and equals the maximum at these sample sizes. This comparison measures two complete workflows on one Mac. It cannot isolate model speed.

## Reproduce

From the repository root, Python 3.9+ runs both offline commands without credentials or dependencies.

```bash
python3 tools/quiet_replay.py
python3 tools/benchmark.py
```

After installation, verify the nine CLI responses in an isolated temporary home with the bundled credential and socket guard.

```bash
python3 tools/quiet_replay.py --verify-cli "$HOME/.local/bin/jev"
```

Optional model comparisons run separately. Inspect the code, fixtures and checkout first. The local variant only addresses an existing Ollama server on loopback. Use a local model that is already installed. The TypeSafe variant sends the synthetic fixtures and policy questions to the official service **and can incur charges**. Run it only with permission for that provider, account and data. It uses the pinned client’s TypeSafe credential lookup, installs the same response validator as the launcher, and uses temporary Jev state. It rejects endpoint and model overrides. It stops on fallback or incomplete screening. A 32-request guard bounds attempts, with zero configured retries. Check current rates separately.

```bash
python3 tools/benchmark.py --ollama qwen3.8:latest

# Optional paid run against a trusted, clean clone at the installer's pin
python3 -B tools/benchmark.py --typesafe "$HOME/.local/share/hermes-jev-skills"
```

The JSON includes choices in fixture order, reported usage, timing, drift and the projected live result. Missing usage stays unknown. CI runs only the offline paths.
