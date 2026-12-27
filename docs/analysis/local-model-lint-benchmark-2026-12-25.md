---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "local-model-lint-benchmark-2026-12-25",
  "kind": "analysis",
  "version": 2,
  "title": "First bound benchmark of two local models on lint repairs",
  "status": "proposed",
  "owner": "semcod/koru",
  "scope": "repository",
  "created": "2026-12-25",
  "updated": "2026-12-27",
  "review_after": "2027-03-25",
  "source_revision": "d55479dadd852846fc1db996d9a3565381501861",
  "affected_repositories": ["semcod/koru"],
  "evidence": [
    "https://github.com/semcod/koru/pull/825",
    "https://github.com/wellmanifest/uribench/blob/91fcfdc70762450dad4e021dc5b30e39a125083f/standard/benchmark_binding.py"
  ]
}
---

# First bound benchmark of two local models on lint repairs

<!-- docs:section question -->
## Question

Does Koru rank real models by results that are bound to an exact model and exact
conditions, and what do two small local models achieve on simple lint repairs?

<!-- docs:section scope -->
## Scope

Six Python files with one ruff finding each, one run per model and case. The models are
`qwen3.5:4b` and `qwen3:4b`. This is a check of the path from run to ranking, not a basis
for choosing a default model.

<!-- docs:section method -->
## Method

Both models ran one after the other on a private Ollama 0.40.12 server, on the CPU only,
with temperature 0, seed 1, 4 threads, a context of 4096 and a limit of 2000 tokens.
Thinking was switched off in the request.

A separate script judged the answers without running them. An answer passes when its
syntax tree and comments equal the one accepted repair; spacing is not compared.
The first verdicts did not compare comments. The stored answers were judged again on
2026-12-26 with the stricter rule, and this report gives those results.
UriBench `assess` bound every result to the case, prompt, environment, scripts, Koru
revision and installed model digest. Koru then ranked both models for each case.

<!-- docs:section evidence -->
## Evidence

| Model | Installed digest |
| --- | --- |
| `qwen3.5:4b` | `d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04` |
| `qwen3:4b` | `359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7` |

The answers, scripts and verdicts are kept on the host that ran the trial, in the ignored
folder `.subactor/recovery/bench-adopt-01-20261225/round3`. They are not public.

| File | SHA-256 |
| --- | --- |
| `answers.json` | `5a3d56b5176fa74088ca144184534d00d135704f68135b923a6f931afb079749` |
| `report.json` (first verdicts) | `359e5f5210234af5127b58aa0a736ed599c62c71ce7a949a6a015b938176bfca` |
| `run2.py` | `b7fa63128cb1312ebaf4072d68c2242d145aafc33ecd70111e4742a36f8911af` |
| `judge.py` | `8d3e945e2b35bedf2ef283e252185d176316a30d8d253d19f447217faae19c6b` |
| `cases.py` | `39932391db8dc97938e1e904b6eb23e1e6cca0e7a831c689ef98ce79c0d7cc12` |

<!-- docs:section facts -->
## Facts

| Case | `qwen3.5:4b` | `qwen3:4b` | Koru chose |
| --- | --- | --- | --- |
| unused import | line commented out, 5.5 s | cut at the limit, 315.0 s | no proof for either |
| one of two imports | pass, 4.0 s | pass, 279.0 s | `qwen3.5:4b` |
| unused name in an import | pass, 4.3 s | pass, 204.9 s | `qwen3.5:4b` |
| f-string without placeholders | returned unchanged, 3.1 s | cut at the limit, 237.1 s | no proof for either |
| comparison to `None` | pass, 4.5 s | pass, 122.2 s | `qwen3.5:4b` |
| unused variable | other change than accepted, 4.3 s | pass, 183.1 s | `qwen3:4b` |
| Passed | 3 of 6 | 4 of 6 | |

- `qwen3:4b` wrote its reasoning into the answer although thinking was off. It used 1258
  to 2000 tokens per case; `qwen3.5:4b` used 16 to 27.
- For the unused import, `qwen3.5:4b` commented the line out instead of deleting it. The
  first scorer accepted that and gave the model 4 of 6.
- For the unused variable, `qwen3.5:4b` silenced the finding with `_ = count`. Ruff
  reports nothing, but the repair was not accepted.

### Independent review, 2026-12-27

Another agent from another provider (Codex CLI 0.180.0, model `gpt-6.3-astra`) wrote its
own scorer. It got the raw answers and the cases, but not the first scorer, the accepted
repairs or any verdict. Its scorer accepted none of the six wrong answers it invented.

| Model | This report | Independent review |
| --- | --- | --- |
| `qwen3.5:4b` | 3 of 6 | 4 of 6 |
| `qwen3:4b` | 4 of 6 | 4 of 6 |

- Both agree on 11 of 12 answers, including every pass in this report.
- They differ on the unused import that `qwen3.5:4b` commented out. The reviewer accepts
  it because Ruff is clean and nothing else changed. This report does not, because the dead
  line stays. With the reviewer's rule Koru would have proof for `qwen3.5:4b` in that case.

| Review file | SHA-256 |
| --- | --- |
| `TASK.md` | `9f61bacc7b9c5dc8ab5f9f0fc63440ea708f336d22a2b0138b77f70639411ce6` |
| `scorer.py` | `efa1405a2e6b9284fe6a8feb9683eac70c53988c47e5601ddf3320f65e5e140e` |
| `verdicts.json` | `d6fdba171768c51ab43a40d33fdb1150a4a21e6ae0548c643a8225a1f12ff034` |

The files are in the ignored folder
`.subactor/recovery/bench-adopt-01-20261225/independent-review-20261227/codex`.

<!-- docs:section hypotheses -->
## Hypotheses

`qwen3.5:4b` may be the better first choice of the two when time matters, because it is
many times faster at a similar score. One case of difference in six says nothing about
quality. More cases and repeated runs would have to confirm either point.

<!-- docs:section limitations -->
## Limitations

- This was the third round. In the first the models ran on different hardware and one was
  cut at 200 tokens. In the second, with thinking on, all twelve answers were cut at 800
  tokens and nothing passed. Neither round is counted.
- After the second round the scorer was changed to ignore text before `</think>`. All four
  passes of `qwen3:4b` depend on that change; without it that model scores 0 of 6. The
  result of `qwen3.5:4b` is the same either way.
- The same agent wrote the runner and the first scorer. The independent review covers the
  verdicts, not the runner or the measured times. That agent also wrote the reviewer's
  task, which said that text before `</think>` is not part of the answer and that a file
  without a code fence is allowed.
- Other work was running on the computer, so the times are approximate. The model load
  time is not included in them. A repeated run of `qwen3.5:4b` on 2026-12-26 gave the
  same verdicts but took 12 to 62 s per case.
- The cost is recorded as 0 because no paid service was used. Electricity is not counted.

<!-- docs:section recommendations -->
## Recommendations

- Keep the default model unchanged. The evidence is an observation and grants no right to
  execute anything.
- Before using such results for routing, use more cases and repeat each run. The runner
  and scorer move into the repository, with tests, in ticket-539.
