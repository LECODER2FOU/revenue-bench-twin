# Early results (2026-12-05)

Setup: Valkyrie, Modal sandboxes, custom `shell-agent`, dataset `ghali/revbench-twins`.
GLM 5.4 (`zai-org/GLM-5.4`) is the judge in every run. Only the agent model changes.
`Partial` is `soft_score` (fraction of rubric weight earned). `Reward` is 0 when a critical item fails.
These are single runs. Scores for the same model and task moved by up to 0.6 between runs, so treat small gaps as noise.

## GLM 5.4 as agent, run 423bd25b (final agent, dataset @3 with grader fix)

| Task | Partial | Reward | Note |
|---|---|---|---|
| plan-ai-downsizing-renewal-briefing-done | 0.72 | 0.72 | critical items passed (hard_pass 1) |
| plan-ai-downsizing-renewal-briefing-friday | 0.63 | 0 | a critical item failed |
| settle-account-ownership-halden-agreed | 0.66 | 0.66 | |
| settle-account-ownership-halden-conditional | 0.63 | 0.63 | |
| reconcile-catalog-availability-veda-cancelled | 0.52 | 0.52 | |
| reconcile-catalog-availability-veda-amended | 0.55 | 0.55 | |
| size-pipeline-coverage-ent-target-final | 0.45 | 0.45 | |
| size-pipeline-coverage-ent-target-proposed | 0 | 0 | hit the 150 step limit |
| run-quarter-end-deal-desk-yard140 | 0.46 | 0 | a critical item failed |
| audit-deal-stages-westmoor-relayed | 0 | 0 | hit the 150 step limit |

All items passed on 0 of 10 tasks. Critical items passed on 1 of 10. Mean partial score 0.46. Pair pass 0 of 4 complete pairs.

## Earlier GLM 5.4 runs (older agents, dataset @2), kept only to show run-to-run variance

| Task | faf1d1c9 | 0de37912 |
|---|---|---|
| settle-account-ownership-halden-agreed | 0.66 | 0.66 |
| settle-account-ownership-halden-conditional | 0.71 | 0.56 |
| reconcile-catalog-availability-veda-cancelled | 0.20 | 0.42 |
| reconcile-catalog-availability-veda-amended | 0.52 | 0.65 |
| size-pipeline-coverage-ent-target-final | 0.54 | 0.44 |
| size-pipeline-coverage-ent-target-proposed | 0.47 | 0.64 |
| audit-deal-stages-westmoor-relayed | 0 | 0 |
| run-quarter-end-deal-desk-yard140 | 0 (early stop) | 0 (partial 0.37) |
| plan-ai-downsizing-renewal-briefing-done / -friday | not measured | not measured |

## DeepSeek V4.1 Flash, run 6be6028e (final agent, dataset @3, GLM 5.4 judge): 2 of 10 tasks measured

All 10 tasks finished with no error lines.

| Task | Score | Note |
|---|---|---|
| settle-account-ownership-halden-agreed | 0.44 | 48 steps |
| reconcile-catalog-availability-veda-cancelled | 0.42 | 53 steps |
| audit-deal-stages-westmoor-relayed | 0 | hit the 150 step limit |

Not measured: the other 7 tasks (`settle-account-ownership-halden-conditional`, `reconcile-catalog-availability-veda-amended`, `size-pipeline-coverage-ent-target-final`, and `size-pipeline-coverage-ent-target-proposed` each 0; `plan-ai-downsizing-renewal-briefing-done` soft 0.037, `run-quarter-end-deal-desk-yard140` soft 0.0588, and `plan-ai-downsizing-renewal-briefing-friday` soft 0.0339 — all no-deliverable values). None has a "finished after N steps" line and all 7 were graded within 16 seconds of each other about 31 minutes after the run started. That pattern points to a time limit cutting the agent off before it wrote files; this is inferred from timestamps and is not confirmed.

## Earlier DeepSeek V4.1 Flash run 2332aa57 (early agent, dataset @2): 4 valid tasks

| Task | Score |
|---|---|
| settle-account-ownership-halden-conditional | 0.64 |
| settle-account-ownership-halden-agreed | 0.52 |
| size-pipeline-coverage-ent-target-proposed | 0.43 |
| audit-deal-stages-westmoor-relayed | 0.41 |

Other tasks not measured: the agent could not parse DeepSeek tool-call markup (2 tasks), the GLM judge returned unparsable JSON (3 tasks), and the agent crashed on a non-UTF-8 byte (1 task). Run 01793eda is unusable for the same agent reasons.

## Kimi K3.1 Pro, run d8074e76 (final agent, dataset @3, GLM 5.4 judge): 3 of 10 tasks measured

| Task | Score | Note |
|---|---|---|
| settle-account-ownership-halden-agreed | 0.65 | 22 steps |
| reconcile-catalog-availability-veda-cancelled | 0.48 | 41 steps |
| reconcile-catalog-availability-veda-amended | 0.19 | hit the 150 step limit with partial work |

Not measured (150 step limit, no deliverable written): `run-quarter-end-deal-desk-yard140`, `plan-ai-downsizing-renewal-briefing-done`, `plan-ai-downsizing-renewal-briefing-friday`, `size-pipeline-coverage-ent-target-final`, `size-pipeline-coverage-ent-target-proposed`, and `audit-deal-stages-westmoor-relayed`.

Not measured (agent crash): `settle-account-ownership-halden-conditional`. The conversation reached 1,045,512 input tokens, over Kimi's 1,048,576 limit with the completion added.

Cause, from the transcripts: the agent parsed Kimi's tool-call markup whenever a command was present. After a few turns Kimi sent prose with no command, or an empty call (`argument key="command" type="string" type="string"` with nothing in it), and repeated the same reply to the step limit. This is a mismatch between Kimi's native tool-call format and the agent's plain-text command format, so these 7 tasks say nothing about Kimi's sales reasoning. Kimi is 3 of 10 tasks measured and its average must not be compared with GLM's.

## Earlier Kimi K3.1 Pro run 89a3553f (early agent, dataset @2): 2 valid tasks

| Task | Score |
|---|---|
| reconcile-catalog-availability-veda-amended | 0.57 |
| size-pipeline-coverage-ent-target-proposed | 0.48 |

Other tasks not measured: the agent could not parse Kimi tool-call markup. Run f1105c29 is unusable for the same reason.

With the final agent, GLM has 10 of 10 tasks measured, Kimi 3, and DeepSeek 2. The two tasks all three completed are `settle-account-ownership-halden-agreed` (GLM 0.66, Kimi 0.65, DeepSeek 0.44) and `reconcile-catalog-availability-veda-cancelled` (GLM 0.52, Kimi 0.48, DeepSeek 0.42); no averages should be compared.

## Limitations

- Only GLM has a clean full run. No model ranking is supported yet.
- One run per model. Variance between runs is large.
- GLM 5.4 judges its own work in the GLM runs.
- Two GLM zeros are step-limit timeouts, which do not separate task difficulty from agent budget.
- Per-item grades were not inspected, so whether a model missed the decisive twin fact is not confirmed.
- RevenueBench grades with GPT-5.5, so partial scores here are not comparable with its published numbers.
- 4 complete twin pairs (halden, veda, ent-target, briefing). `yard140` and `westmoor-relayed` are single members whose twins are the upstream RevenueBench originals, not included here.
- The agent does not call models through their native tool-calling interface and does not trim Kimi's history; fixing that is the next step for a fair Kimi run.
- The final-agent DeepSeek run may have hit a time limit that cut the agent off before it wrote files; this is inferred from grading timestamps and is not confirmed.
