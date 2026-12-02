"""Atualiza bancos com base na v0.5.6.9 ou posterior."""

from hashlib import sha256
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine

MIGRATION_015 = "015_v0_5_6_10_cluster_extra_dimensions.sql"
MIGRATION_016 = "016_cluster_access_and_cutover.sql"
MIGRATION_017 = "017_temporary_queue_groups.sql"
MIGRATION_DIRECTORY = Path(__file__).resolve().parents[2] / "mysql/upgrade"


def verify_baseline(conn: Connection) -> None:
    legacy_columns = conn.execute(text("""
        SELECT COUNT(*) FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'rabbitmq_clusters'
          AND COLUMN_NAME IN ('connection_type', 'metrics_endpoints')
    """)).scalar_one()
    conn.execute(text("SELECT notify_sre_ops FROM rabbitmq_queues LIMIT 0"))
    conn.execute(text("SELECT 1 FROM datadog_webhook_org_states LIMIT 0"))
    if legacy_columns != 2:
        raise RuntimeError("Aplique as migrações históricas até a versão v0.5.6.9.")


def dimensions_ready(conn: Connection) -> bool:
    columns = conn.execute(text("""
        SELECT COLUMN_NAME FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'rabbitmq_clusters'
          AND COLUMN_NAME IN ('datadog_use_cluster_dimension', 'datadog_extra_dimensions')
          AND IS_NULLABLE = 'NO'
    """)).scalars()
    return set(columns) == {'datadog_use_cluster_dimension', 'datadog_extra_dimensions'}


def cutover_ready(conn: Connection) -> bool:
    count = conn.execute(text("""
        SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE()
          AND ((TABLE_NAME = 'entra_access_groups' AND COLUMN_NAME = 'can_edit')
            OR (TABLE_NAME = 'queue_monitor_templates'
                AND COLUMN_NAME IN ('imported_from_zabbix', 'migration_sre_ops_disabled'))
            OR (TABLE_NAME = 'rabbitmq_clusters'
                AND COLUMN_NAME IN ('datadog_maintenance_tag', 'datadog_downtime_id', 'datadog_maintenance_requested')))
    """)).scalar_one()
    index_count = conn.execute(text("""
        SELECT COUNT(*) FROM information_schema.STATISTICS
        WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'rabbitmq_clusters'
          AND INDEX_NAME = 'datadog_maintenance_tag' AND NON_UNIQUE = 0
    """)).scalar_one()
    return count == 6 and index_count == 1


def upgrade_schema(engine: Engine) -> None:
    migrations = (
        (dimensions_ready, MIGRATION_015),
        (cutover_ready, MIGRATION_016),
        (temporary_groups_ready, MIGRATION_017),
    )
    with engine.connect() as conn:
        verify_baseline(conn)
        if all(ready(conn) for ready, _ in migrations):
            return
        database = conn.execute(text("SELECT DATABASE()")).scalar_one()
        lock_name = 'portal-schema:' + sha256(database.encode()).hexdigest()[:48]
        # Libera locks de metadados das consultas antes de aguardar outro migrador.
        conn.rollback()
        locked = conn.execute(text("SELECT GET_LOCK(:name, 60)"), {"name": lock_name}).scalar_one()
        if locked != 1:
            raise RuntimeError("Tempo excedido ao aguardar a migração de outro processo.")
        try:
            for ready, migration in migrations:
                if ready(conn):
                    continue
                sql = (MIGRATION_DIRECTORY / migration).read_text(encoding="utf-8")
                lines = [line for line in sql.splitlines() if not line.lstrip().startswith("--")]
                # O arquivo usa instruções independentes, sem procedures ou DELIMITER.
                for statement in "\n".join(lines).split(";"):
                    if statement.strip():
                        conn.exec_driver_sql(statement.strip())
                conn.commit()
                if not ready(conn):
                    raise RuntimeError(f"Migração incompleta: {migration}")
        finally:
            conn.execute(text("SELECT RELEASE_LOCK(:name)"), {"name": lock_name})


def temporary_groups_ready(conn: Connection) -> bool:
    return bool(conn.execute(text("""
        SELECT EXISTS(SELECT 1 FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'rabbitmq_queues' AND COLUMN_NAME = 'temporary_regex')
        AND EXISTS(SELECT 1 FROM information_schema.KEY_COLUMN_USAGE
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'rabbitmq_queues'
              AND COLUMN_NAME = 'temporary_group_id' AND REFERENCED_TABLE_NAME = 'rabbitmq_queues')
    """)).scalar_one())
