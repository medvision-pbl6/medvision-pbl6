"""Protect immutable outputs and signed reports.

Revision ID: 0003_immutable_guards
Revises: 7254568c7535
"""
from alembic import op

revision = "0003_immutable_guards"
down_revision = "7254568c7535"
branch_labels = None
depends_on = None

IMMUTABLE = ("ai_results", "ai_findings", "ai_localizations", "hermes_assessments",
             "hermes_evidence", "hermes_citations", "audit_logs", "study_events",
             "doctor_review_items", "doctor_annotations")


def upgrade() -> None:
    op.execute("""
        CREATE FUNCTION medvision_deny_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN RAISE EXCEPTION 'immutable record' USING ERRCODE = '23514'; END; $$;
    """)
    for table in IMMUTABLE:
        op.execute(f"CREATE TRIGGER immutable_record BEFORE UPDATE OR DELETE ON {table} "
                   "FOR EACH ROW EXECUTE FUNCTION medvision_deny_mutation()")
    op.execute("""
        CREATE FUNCTION medvision_protect_signed_report() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          IF OLD.signed_at IS NOT NULL THEN
            IF TG_OP = 'DELETE' THEN
              RAISE EXCEPTION 'signed report is immutable' USING ERRCODE = '23514';
            END IF;
            IF (to_jsonb(NEW) - 'released_at' - 'updated_at')
               IS DISTINCT FROM (to_jsonb(OLD) - 'released_at' - 'updated_at')
               OR (OLD.released_at IS NOT NULL AND NEW.released_at IS DISTINCT FROM OLD.released_at)
            THEN RAISE EXCEPTION 'signed report is immutable' USING ERRCODE = '23514';
            END IF;
          END IF;
          IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
          RETURN NEW;
        END; $$;
        CREATE TRIGGER signed_report BEFORE UPDATE OR DELETE ON report_versions
        FOR EACH ROW EXECUTE FUNCTION medvision_protect_signed_report();
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER signed_report ON report_versions")
    op.execute("DROP FUNCTION medvision_protect_signed_report()")
    for table in IMMUTABLE:
        op.execute(f"DROP TRIGGER immutable_record ON {table}")
    op.execute("DROP FUNCTION medvision_deny_mutation()")
