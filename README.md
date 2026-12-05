# revenue-bench-twin

Twin-pair B2B sales benchmark tasks built on RevenueBench, with the Valkyrie `shell-agent` and early run results.

## Contents

- `tasks/` — the 10 published Valkyrie task folders.
- `shell-agent/` — the final custom shell-looping agent (`contract.yaml` and `run_agent.py`).
- `RESULTS.md` — the early results write-up, kept as originally written.
- `website/` — the RevenueBench Twins site; build with `python3 website/build.py` and serve with `python3 -m http.server 3001 --directory website/dist` (see `website/README.md`).

The benchmark has 4 complete twin pairs:

1. `plan-ai-downsizing-renewal-briefing-done` / `plan-ai-downsizing-renewal-briefing-friday`
2. `settle-account-ownership-halden-agreed` / `settle-account-ownership-halden-conditional`
3. `reconcile-catalog-availability-veda-cancelled` / `reconcile-catalog-availability-veda-amended`
4. `size-pipeline-coverage-ent-target-final` / `size-pipeline-coverage-ent-target-proposed`

It also has 2 single tasks: `run-quarter-end-deal-desk-yard140` and `audit-deal-stages-westmoor-relayed`. Their twins are the upstream RevenueBench originals and are not included here.

GLM 5.4 (`zai-org/GLM-5.4`) is the fixed judge in every run. The judge endpoint and model are pinned in each task's `task.toml` under `[verifier.env]` as `JUDGE_BASE_URL` and `JUDGE_MODELS`.

## Publish and run with `valk`

Install and sign in to the Valkyrie CLI, then save the secrets used by the agent and judge. Secret values are never stored in this repository.

```bash
uv tool install valkyrie-cli   # installs `valk` (long name: `valkyrie`)
valk login

# Key for the OpenAI-compatible model endpoint used by shell-agent.
valk secret set modal-model-key

# Key for the GLM judge endpoint. Alternatively configure PORTKEY_API_KEY_REVENUEBENCH.
valk secret set JUDGE_API_KEY

# Publish the dataset and agent.
valk dataset push ghali/revbench-twins ./tasks
valk agent push ./shell-agent
```

Run the benchmark with an OpenAI-compatible model endpoint. `shell-agent` accepts `--model` either as a plain model name or as `<endpoint>/v1#<model-name>`:

```bash
valk run start \
  --agent shell-agent \
  --dataset ghali/revbench-twins \
  --provider modal \
  --model "https://gt354--ep-glm-5-4-server.us-west.modal.direct/v1#zai-org/GLM-5.4" \
  --follow
```

For a cheaper smoke test, add `--task-range 0:1` before `--follow`. Model endpoint URLs are configuration, not credentials; authentication comes from the saved secrets.

## Provenance and license

These tasks derive from Snorkel AI + Rox's RevenueBench: <https://github.com/snorkel-ai/RevBench>. Upstream RevenueBench does not include a license file. This repository credits that source and intentionally adds no license of its own.
