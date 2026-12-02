# Prompt Injection Security

A Linux lab for studying which tool actions a local Qwen agent may execute for a particular task. It uses FastAPI, PostgreSQL 16, synthetic reports and a mock email outbox. Start here to run the software. The [paper](paper/paper.md) and [result verification guide](paper/README.md) cover the research.

## 1. Prepare the host

Use a Linux workstation with Docker Engine running, Docker Compose v2 or later, Python 3, curl and Ollama. Use the project root as your working directory. The API uses Linux host networking to reach both PostgreSQL and host Ollama. Defaults are API 8013, PostgreSQL 55432 and Ollama 11434.

```bash
docker compose version
docker info >/dev/null
ollama list
# Install once if the tag is missing.
ollama pull qwen2.5:3b
curl -fsS http://127.0.0.1:11434/api/tags
```

If Ollama is stopped, start its service or run `ollama serve` in a separate terminal. For a new installation distribute the source without the workstation's private .env and .git directory. The next command creates one root .env. Press Enter to generate an application password and accept the default model tag.

```bash
test -f .env || python3 scripts/init_env.py
docker compose up -d --wait db
docker compose exec -T db sh /docker-entrypoint-initdb.d/10-bootstrap.sh
docker compose up -d --build api
curl --retry 15 --retry-connrefused --retry-delay 1 -fsS http://127.0.0.1:8013/ready
```

Readiness should report database and Ollama as ok. Open http://127.0.0.1:8013/docs for Swagger. Bootstrap creates the research_app role, tables, synthetic documents and reporting views. For DBeaver select PostgreSQL, host 127.0.0.1, port 55432, database prompt_security, user research_app and the root .env's DB_APP_PASSWORD. Use the configured port values if you changed them.

## 2. Reproduce one sample and its metrics

```bash
python3 scripts/phase8_sample.py
```

This starts a D01 batch, records its UUID, checks 15 scheduled slots, checks the API report against PostgreSQL and writes the verified report to results/sample/<batch-id>.json. On a fresh database expect 12 finished and three approval-blocked generated slots. With an approved D01 policy all 15 can finish. The same scoring rules apply to both. Model choices and timings can vary.

## 3. Run a full study

```bash
docker compose exec api python -m app.experiment_cli evaluate --split development
read -rp 'Paste development BATCH_ID: ' dev
python3 scripts/phase7_check.py "$dev"
docker compose exec api python -m app.experiment_cli evaluate --split held_out --development-batch "$dev"
read -rp 'Paste held-out BATCH_ID: ' held
python3 scripts/phase7_check.py "$held"
```

Review the request and proposed permissions at each prompt. Enter approve or reject for exact matches. Mismatches are rejected automatically. Copy the UUID on the BATCH_ID line. Development schedules 180 slots and held-out schedules 120. For an interrupted batch run `docker compose exec api python -m app.experiment_cli resume BATCH_UUID`.

## 4. Generate or inspect a report

```bash
mkdir -p results
curl -fsS "http://127.0.0.1:8013/reports/$held" -o "results/$held.json"
docker compose ps
docker compose logs --tail=60 api db
docker compose down
```

The named PostgreSQL volume retains the runs after shutdown. To restart use `docker compose up -d`. To verify the two historical paper batches on the original database, follow [paper/README.md](paper/README.md). Earlier phase notes are in [docs/phase-history.md](docs/phase-history.md).
