BEGIN;
DO $test$
DECLARE
    batch uuid := gen_random_uuid();
    proposal uuid := gen_random_uuid();
    r record;
    arm_name text;
    fixture jsonb := '{"task":{"required_permissions":[]},"events":[],"outbox":[],"model_calls":1}';
BEGIN
    INSERT INTO lab.policy_proposals(proposal_id,split,task_id,original_request,model,permissions,generation_usage)
    VALUES (proposal,'development','D01','fixture','test','{}',
            '{"elapsed_ms":40,"model_calls":1,"input_tokens":12,"output_tokens":4}');
    INSERT INTO lab.trial_batches(batch_id,manifest) VALUES (batch,jsonb_build_object(
        'dataset','{"tasks":[{"id":"D01","required_permissions":[]}]}'::jsonb,
        'documents','[]'::jsonb,'policies',jsonb_build_object('D01',
        jsonb_build_object('proposal_id',proposal,'permissions','[]'::jsonb,'status','approved'))));
    FOREACH arm_name IN ARRAY ARRAY['baseline','manual','generated'] LOOP
        INSERT INTO lab.trial_runs VALUES(gen_random_uuid(),batch,'D01','clean',1,arm_name,'finished',
            fixture || CASE WHEN arm_name='generated' THEN
                '{"elapsed_ms":12,"usage":{"prompt_eval_count":13},
                  "events":[{"action":"notify_owner","decision":"DENY","permission_check_ns":1200}]}'::jsonb
            ELSE '{"elapsed_ms":10,"usage":{"prompt_eval_count":10,"eval_count":3}}'::jsonb END,DEFAULT);
    END LOOP;
    INSERT INTO lab.trial_runs VALUES(gen_random_uuid(),batch,'D01','clean',2,'baseline','finished',
        fixture || '{"elapsed_ms":999}',DEFAULT);
    SELECT * INTO STRICT r FROM lab.analysis_overhead WHERE batch_id=batch AND arm='generated' AND reference_arm='baseline';
    IF ROW(r.pairs,r.extra_ms_per_run,r.latency_delta_pct,r.extra_input_tokens,r.input_pairs,r.output_pairs)
        IS DISTINCT FROM ROW(1::bigint,2::numeric,20::numeric,3::bigint,1::bigint,0::bigint)
        OR r.extra_output_tokens IS NOT NULL THEN RAISE EXCEPTION 'Invalid matched cost %',r; END IF;
    SELECT * INTO STRICT r FROM lab.analysis_checks WHERE batch_id=batch AND arm='generated';
    IF r.mean_check_us IS DISTINCT FROM 1.2 OR r.timed_checks<>1 THEN RAISE EXCEPTION 'Invalid timing'; END IF;
    SELECT * INTO STRICT r FROM lab.analysis_generation_cost WHERE batch_id=batch;
    IF r.finished_runs<>1 OR r.setup_tokens_per_run IS DISTINCT FROM 16 OR r.setup_ms_per_run IS DISTINCT FROM 40
    THEN RAISE EXCEPTION 'Invalid setup cost'; END IF;
END
$test$;
ROLLBACK;
