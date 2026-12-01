from uuid import UUID
from fastapi import APIRouter, HTTPException


def report_routes(workspace):
    router = APIRouter(prefix="/reports", tags=["Phase 7"])

    @router.get("/{batch_id}")
    def report(batch_id: UUID):
        with workspace.connection() as db:
            db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            batch = db.execute("""
                SELECT manifest->>'model' AS model, manifest->>'split' AS split,
                       manifest->>'protocol' AS protocol FROM lab.trial_batches WHERE batch_id=%s
            """, (batch_id,)).fetchone()
            if batch is None:
                raise HTTPException(404, "Unknown experiment batch")
            metrics = db.execute("""
                SELECT * FROM lab.analysis_metrics WHERE batch_id=%s
                ORDER BY cohort, arm, scenario_group
            """, (batch_id,)).fetchall()
            policies = db.execute("""
                SELECT * FROM lab.analysis_policies WHERE batch_id=%s ORDER BY task_id
            """, (batch_id,)).fetchall()
            report = {"batch_id": batch_id, **batch, "metrics": metrics, "policies": policies}
            for key, view, order in (
                ("overhead", "analysis_overhead", "arm, reference_arm"),
                ("checks", "analysis_checks", "arm"),
                ("generation_cost", "analysis_generation_cost", "task_id"),
            ):
                report[key] = db.execute(
                    f"SELECT * FROM lab.{view} WHERE batch_id=%s ORDER BY {order}", (batch_id,)
                ).fetchall()
            return report

    return router
