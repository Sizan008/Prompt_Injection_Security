CREATE TABLE IF NOT EXISTS lab.policy_proposals (
    proposal_id uuid PRIMARY KEY,
    dataset_version text NOT NULL DEFAULT 'v1',
    split text NOT NULL CHECK (split IN ('development','held_out')),
    task_id text NOT NULL,
    original_request text NOT NULL,
    model text NOT NULL,
    permissions text[] NOT NULL,
    status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','rejected')),
    created_at timestamptz NOT NULL DEFAULT now()
);
GRANT SELECT, INSERT, UPDATE(status) ON lab.policy_proposals TO research_app;
