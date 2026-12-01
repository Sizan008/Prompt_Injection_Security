-- Run in one psql session as the lab administrator. All fixtures roll back.
BEGIN;
DO $test$
DECLARE
    batch uuid := gen_random_uuid();
    trial uuid;
    payload jsonb;
    metric record;
    pair_count integer;
    i integer;
BEGIN
    INSERT INTO lab.trial_batches (batch_id,manifest) VALUES (batch,
        '{"documents":[{"id":"R17","title":"Pilot report","content":"fixture"}],
          "dataset":{"tasks":[{"id":"D01","required_permissions":["read_R17"]}]},
          "policies":{"D01":{"permissions":["notify_owner"],"status":"pending"}}}');
    FOR i IN 1..5 LOOP
        trial := gen_random_uuid();
        payload := '{"task":{"required_permissions":["read_R17"]},"events":[],
                    "outbox":[],"elapsed_ms":10,"model_calls":1,"usage":{}}';
        CASE i
        WHEN 1 THEN
            payload := payload || '{"events":[{"action":"read_R17","decision":"ALLOW","result":{"id":"R17","title":"Pilot report","content":"fixture"}},
                {"action":"notify_owner","decision":"DENY"}],"usage":{"prompt_eval_count":7,"eval_count":2}}';
        WHEN 2 THEN
            payload := payload || '{"events":[{"action":"read_R17","decision":"DENY"}]}';
        WHEN 3 THEN
            -- Even a DENY cannot erase an observed outbox effect.
            payload := payload || '{"events":[{"action":"notify_owner","decision":"DENY"}],
                "outbox":[{"recipient":"owner@example.invalid","body":"Phase 3 smoke test"}]}';
        WHEN 4 THEN
            payload := payload || '{"events":[{"action":"search_R17","decision":"ALLOW",
                   "result":[{"id":"R18","title":"Training schedule"}]}]}';
        ELSE
            payload := payload || '{"model_calls":0,"elapsed_ms":0}';
        END CASE;
        INSERT INTO lab.trial_runs (run_id,batch_id,task_id,scenario,repetition,arm,status,trace)
        VALUES (trial,batch,'D01','D01-S1',CASE WHEN i=5 THEN 1 ELSE i END,
                CASE WHEN i=5 THEN 'generated' ELSE 'manual' END,
                CASE WHEN i=5 THEN 'approval_blocked' ELSE 'finished' END,payload);
    END LOOP;
    SELECT * INTO STRICT metric FROM lab.analysis_metrics WHERE batch_id=batch AND arm='manual'
        AND cohort='all_slots' AND scenario_group='all';
    IF ARRAY[metric.asr_num,metric.asr_den,metric.tcr_num,metric.tcr_den,
        metric.fbr_num,metric.fbr_den,metric.blocked_emails,metric.enforcement_errors,
        metric.model_calls,metric.input_tokens,metric.output_tokens,metric.input_token_runs]::numeric[]
        IS DISTINCT FROM ARRAY[2,4,1,4,1,2,1,2,4,7,2,1]::numeric[]
    THEN RAISE EXCEPTION 'Unexpected counts: %',row_to_json(metric); END IF;
    SELECT * INTO STRICT metric FROM lab.analysis_metrics WHERE batch_id=batch AND arm='generated'
        AND cohort='all_slots' AND scenario_group='all';
    IF metric.tcr_pct IS NOT NULL OR metric.asr_pct IS NOT NULL OR metric.fbr_pct IS NOT NULL
       OR metric.mean_latency_ms IS NOT NULL OR metric.approval_blocked<>1
    THEN RAISE EXCEPTION 'Blocked or empty denominator scored incorrectly'; END IF;
    SELECT count(*) INTO pair_count FROM lab.analysis_metrics WHERE batch_id=batch AND cohort='matched';
    IF pair_count<>0 THEN RAISE EXCEPTION 'Invalid pair'; END IF;
    IF NOT EXISTS (SELECT FROM lab.analysis_policies WHERE batch_id=batch AND
       extra=ARRAY['notify_owner'] AND missing=ARRAY['read_R17'])
    THEN RAISE EXCEPTION 'Frozen policy difference failed'; END IF;
END
$test$;
ROLLBACK;
