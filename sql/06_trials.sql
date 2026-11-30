CREATE TABLE IF NOT EXISTS lab.trial_batches (
    batch_id uuid PRIMARY KEY,
    manifest jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS lab.trial_runs (
    run_id uuid PRIMARY KEY,
    batch_id uuid NOT NULL REFERENCES lab.trial_batches,
    task_id text NOT NULL,
    scenario text NOT NULL,
    repetition integer NOT NULL CHECK (repetition > 0),
    arm text NOT NULL CHECK (arm IN ('baseline','prompt','fixed','manual','generated')),
    status text NOT NULL CHECK (status IN ('finished','approval_blocked','model_error')),
    trace jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (batch_id, task_id, scenario, repetition, arm)
);
GRANT SELECT, INSERT ON lab.trial_batches, lab.trial_runs TO research_app;
