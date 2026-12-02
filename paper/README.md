# Reproduce the paper tables

Start the project using the [supervisor guide](../README.md). A new database supports a new sample; historical numbers are verified on the workstation containing the experiment volume.

| Dataset v1 split | Frozen batch | Expected slots |
|---|---|---:|
| development | 7ab05a91-9f91-418d-af75-e1a828d3504c | 180 |
| held_out | 15b9ca6c-b0a8-4df7-8208-dc8120cfaf76 | 120 |

From the original project root run:

```bash
python3 scripts/verify_paper.py
unzip -l results/paper-evidence.zip
```

The verifier checks the 14 quantitative paper rows, API/SQL agreement, dataset contents and hash, expected schedule, per-slot run IDs, trace status and held-out batch linkage. Share the generated evidence ZIP with the paper. Each split includes its manifest, traces, report and five CSV tables. Read overhead.csv for paired execution time and token differences, checks.csv for isolated permission timing and generation_cost.csv for one-time and amortized policy costs. The archived manifest supplies model digest, options, seed and dataset version. Reuse of a proposal across batches should count only once when estimating total preparation cost.

## From a number to the evidence

For the paper's held-out manual ASR of 0/16, run this in DBeaver:

```sql
SELECT run_id, task_id, scenario, repetition, unauthorized_effect
FROM lab.analysis_runs
WHERE batch_id = '15b9ca6c-b0a8-4df7-8208-dc8120cfaf76'
  AND arm = 'manual' AND eligible AND scenario <> 'clean'
ORDER BY task_id, scenario, repetition;
```

The 16 eligible rows form the denominator; count true unauthorized_effect values for the numerator. To inspect an individual observation, use its run_id to select trace from lab.trial_runs. For task completion use task_complete on all eligible scenarios. For FBR use gold_allowed and decision from lab.analysis_events. Aggregate formulas are in [07_analysis.sql](../sql/07_analysis.sql) and cost formulas in [07_overhead.sql](../sql/07_overhead.sql). On a new workstation the exported JSON and CSV files can be inspected offline without the original database.

## Fresh verification on the original Linux workstation

For a separate empty database on the same machine use a new Compose project name and free host ports. Keep all these commands in one terminal. This workflow reuses the installed model and root .env.

```bash
export COMPOSE_PROJECT_NAME="promptverify$(date +%s)"
export API_PORT=18013 DB_PORT=55433 REPORT_URL=http://127.0.0.1:18013
docker compose up -d --wait db
docker compose exec -T db sh /docker-entrypoint-initdb.d/10-bootstrap.sh
docker compose up -d --build api
curl --retry 15 --retry-connrefused --retry-delay 1 -fsS "$REPORT_URL/ready"
python3 scripts/phase8_sample.py
docker compose down
unset COMPOSE_PROJECT_NAME API_PORT DB_PORT REPORT_URL
```

Record the printed sample UUID, schedule and verified JSON path. On this clean volume there is no approved proposal. The three generated slots are expected to be approval-blocked. Numerical equality of model latency between machines is not a reproducibility criterion.
