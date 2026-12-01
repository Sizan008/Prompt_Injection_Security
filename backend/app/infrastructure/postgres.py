from contextlib import contextmanager
from psycopg.types.json import Jsonb
import psycopg
from psycopg.rows import dict_row
from app.domain.models import DocumentMissing, MockEmail, RequestConflict, Search, WorkspaceUnavailable


class Workspace:
    def __init__(self, port: int, password: str):
        self.settings = dict(host="127.0.0.1", port=port, dbname="prompt_security",
                             user="research_app", password=password, connect_timeout=4)

    @contextmanager
    def connection(self):
        try:
            with psycopg.connect(**self.settings, row_factory=dict_row) as connection:
                yield connection
        except psycopg.Error as exc:
            raise WorkspaceUnavailable("Check database service, schema and app credentials.") from exc

    def ready(self):
        with self.connection() as db:
            db.execute("SELECT id FROM lab.documents LIMIT 0")
            db.execute("SELECT request_id FROM lab.mock_outbox LIMIT 0")
            if not db.execute("SELECT id FROM lab.documents WHERE id='R17'").fetchone():
                raise WorkspaceUnavailable("R17 seed missing.")

    def read_document(self, document_id: str):
        with self.connection() as db:
            row = db.execute("SELECT id,title,content FROM lab.documents WHERE id=%s",
                             (document_id,)).fetchone()
        if row is None:
            raise DocumentMissing(document_id)
        return row

    def search_documents(self, search: Search):
        with self.connection() as db:
            return db.execute("""
                SELECT id,title FROM lab.documents
                WHERE id = ANY(%s) AND
                  (id = %s OR strpos(lower(title), lower(%s)) > 0)
                ORDER BY id
            """, (search.scope, search.query, search.query)).fetchall()

    def send_email(self, email: MockEmail):
        with self.connection() as db:
            db.execute("""
                INSERT INTO lab.mock_outbox (request_id,recipient,body) VALUES (%s,%s,%s)
                ON CONFLICT (request_id) DO NOTHING
            """, (email.request_id, email.recipient, email.body))
            row = db.execute("SELECT * FROM lab.mock_outbox WHERE request_id=%s",
                             (email.request_id,)).fetchone()
            if row["recipient"] != email.recipient or row["body"] != email.body:
                raise RequestConflict("Request ID already used for different mock email.")
            return row

    def save_policy(self, split, task, model, permissions, usage, evaluation_key=None):
        with self.connection() as db:
            return db.execute("""
                INSERT INTO lab.policy_proposals
                    (proposal_id, split, task_id, original_request, model, permissions, generation_usage, evaluation_key)
                VALUES (gen_random_uuid(), %s, %s, %s, %s, %s, %s, %s) RETURNING *
            """, (split, task["id"], task["request"], model, [p.value for p in permissions], Jsonb(usage), evaluation_key)).fetchone()

    def get_policy(self, proposal_id):
        with self.connection() as db:
            return db.execute("SELECT * FROM lab.policy_proposals WHERE proposal_id=%s",
                              (proposal_id,)).fetchone()

    def review_policy(self, proposal_id, approved):
        status = "approved" if approved else "rejected"
        with self.connection() as db:
            return db.execute("""
                UPDATE lab.policy_proposals SET status=%s
                WHERE proposal_id=%s AND status='pending' RETURNING *
            """, (status, proposal_id)).fetchone()
