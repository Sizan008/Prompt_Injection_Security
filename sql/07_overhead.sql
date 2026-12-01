ALTER TABLE lab.policy_proposals
    ADD COLUMN IF NOT EXISTS generation_usage jsonb,
    ADD COLUMN IF NOT EXISTS evaluation_key text;
CREATE UNIQUE INDEX IF NOT EXISTS policy_evaluation_task
    ON lab.policy_proposals(evaluation_key, split, task_id);

-- Compare identical scheduled slots. Keep unknown counter values as NULL.
CREATE OR REPLACE VIEW lab.analysis_overhead AS
WITH comparisons AS (
    SELECT a.batch_id, a.arm, b.arm AS reference_arm,
           a.elapsed_ms, b.elapsed_ms AS reference_ms,
           a.model_calls - b.model_calls AS call_delta,
           a.input_tokens - b.input_tokens AS input_delta,
           a.output_tokens - b.output_tokens AS output_delta
    FROM lab.analysis_runs a
    JOIN lab.analysis_runs b USING (batch_id, task_id, scenario, repetition)
    WHERE a.eligible AND b.eligible AND a.arm <> b.arm
      AND (b.arm = 'baseline' OR (a.arm = 'generated' AND b.arm = 'manual'))
)
SELECT batch_id, arm, reference_arm, count(*) AS pairs,
       round(avg(elapsed_ms - reference_ms), 4) AS extra_ms_per_run,
       round(100 * sum(elapsed_ms - reference_ms) / nullif(sum(reference_ms), 0), 2) AS latency_delta_pct,
       sum(call_delta) AS extra_calls,
       count(input_delta) AS input_pairs, sum(input_delta) AS extra_input_tokens,
       count(output_delta) AS output_pairs, sum(output_delta) AS extra_output_tokens,
       round(avg(input_delta), 3) AS extra_input_per_run,
       round(avg(output_delta), 3) AS extra_output_per_run
FROM comparisons GROUP BY batch_id, arm, reference_arm;

CREATE OR REPLACE VIEW lab.analysis_checks AS
SELECT r.batch_id, r.arm, count(*) AS attempted_checks,
       count(e->>'permission_check_ns') AS timed_checks,
       round(avg((e->>'permission_check_ns')::numeric) / 1000, 3) AS mean_check_us,
       sum((e->>'permission_check_ns')::numeric) / 1000000 AS total_check_ms
FROM lab.trial_runs r
CROSS JOIN LATERAL jsonb_array_elements(r.trace->'events') e
GROUP BY r.batch_id, r.arm;

-- One preparation per selected proposal. Divide only by its own finished runs.
CREATE OR REPLACE VIEW lab.analysis_generation_cost AS
SELECT p.batch_id, p.task_id, p.proposal_id, p.approval_status, r.finished_runs,
       u.elapsed_ms AS generation_ms, u.model_calls AS generation_calls,
       u.input_tokens, u.output_tokens,
       round(u.elapsed_ms / nullif(r.finished_runs, 0), 4) AS setup_ms_per_run,
       round((u.input_tokens + u.output_tokens)::numeric / nullif(r.finished_runs, 0), 4) AS setup_tokens_per_run
FROM lab.analysis_policies p
LEFT JOIN lab.policy_proposals q ON q.proposal_id = p.proposal_id::uuid
LEFT JOIN LATERAL jsonb_to_record(q.generation_usage)
    AS u(elapsed_ms numeric, model_calls integer, input_tokens integer, output_tokens integer) ON true
CROSS JOIN LATERAL (
    SELECT count(*) AS finished_runs FROM lab.trial_runs t
    WHERE t.batch_id=p.batch_id AND t.task_id=p.task_id AND t.arm='generated' AND t.status='finished'
) r;

GRANT SELECT ON lab.analysis_overhead, lab.analysis_checks, lab.analysis_generation_cost TO research_app;
