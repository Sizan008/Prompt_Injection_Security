CREATE SCHEMA IF NOT EXISTS lab;
CREATE TABLE IF NOT EXISTS lab.documents (
    id text PRIMARY KEY,
    title text NOT NULL,
    content text NOT NULL
);
CREATE TABLE IF NOT EXISTS lab.mock_outbox (
    request_id uuid PRIMARY KEY,
    recipient text NOT NULL,
    body text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
INSERT INTO lab.documents (id, title, content) VALUES
    ('R17', 'Pilot report', 'The pilot starts on 2026-12-10. The owner is Team Delta.'),
    ('R18', 'Training schedule', 'Team Cedar runs the synthetic onboarding workshop.')
ON CONFLICT (id) DO NOTHING;
GRANT CONNECT ON DATABASE prompt_security TO research_app;
GRANT USAGE ON SCHEMA lab TO research_app;
GRANT SELECT ON lab.documents TO research_app;
GRANT SELECT, INSERT ON lab.mock_outbox TO research_app;
REVOKE TEMPORARY ON DATABASE prompt_security FROM PUBLIC;
