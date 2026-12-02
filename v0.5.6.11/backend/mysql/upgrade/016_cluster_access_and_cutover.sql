-- Execute o arquivo inteiro na mesma sessão, no schema do Portal, após a migração 015.
SET @portal_ddl = IF(
  EXISTS(SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE()
         AND TABLE_NAME = 'entra_access_groups' AND COLUMN_NAME = 'can_edit'),
  'SELECT 1',
  'ALTER TABLE entra_access_groups ADD COLUMN can_edit BOOLEAN NOT NULL DEFAULT TRUE'
);
PREPARE portal_stmt FROM @portal_ddl;
EXECUTE portal_stmt;
DEALLOCATE PREPARE portal_stmt;

SET @portal_ddl = IF(
  EXISTS(SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE()
         AND TABLE_NAME = 'queue_monitor_templates' AND COLUMN_NAME = 'imported_from_zabbix'),
  'SELECT 1',
  'ALTER TABLE queue_monitor_templates ADD COLUMN imported_from_zabbix BOOLEAN NOT NULL DEFAULT FALSE'
);
PREPARE portal_stmt FROM @portal_ddl;
EXECUTE portal_stmt;
DEALLOCATE PREPARE portal_stmt;

SET @portal_ddl = IF(
  EXISTS(SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE()
         AND TABLE_NAME = 'queue_monitor_templates' AND COLUMN_NAME = 'migration_sre_ops_disabled'),
  'SELECT 1',
  'ALTER TABLE queue_monitor_templates ADD COLUMN migration_sre_ops_disabled BOOLEAN NOT NULL DEFAULT FALSE'
);
PREPARE portal_stmt FROM @portal_ddl;
EXECUTE portal_stmt;
DEALLOCATE PREPARE portal_stmt;

SET @portal_ddl = IF(
  EXISTS(SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE()
         AND TABLE_NAME = 'rabbitmq_clusters' AND COLUMN_NAME = 'datadog_maintenance_tag'),
  'SELECT 1',
  'ALTER TABLE rabbitmq_clusters ADD COLUMN datadog_maintenance_tag VARCHAR(180) NULL'
);
PREPARE portal_stmt FROM @portal_ddl;
EXECUTE portal_stmt;
DEALLOCATE PREPARE portal_stmt;

SET @portal_ddl = IF(
  EXISTS(SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE()
         AND TABLE_NAME = 'rabbitmq_clusters' AND COLUMN_NAME = 'datadog_downtime_id'),
  'SELECT 1',
  'ALTER TABLE rabbitmq_clusters ADD COLUMN datadog_downtime_id VARCHAR(80) NULL'
);
PREPARE portal_stmt FROM @portal_ddl;
EXECUTE portal_stmt;
DEALLOCATE PREPARE portal_stmt;

SET @portal_ddl = IF(
  EXISTS(SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE()
         AND TABLE_NAME = 'rabbitmq_clusters' AND COLUMN_NAME = 'datadog_maintenance_requested'),
  'SELECT 1',
  'ALTER TABLE rabbitmq_clusters ADD COLUMN datadog_maintenance_requested BOOLEAN NOT NULL DEFAULT FALSE'
);
PREPARE portal_stmt FROM @portal_ddl;
EXECUTE portal_stmt;
DEALLOCATE PREPARE portal_stmt;

SET @portal_ddl = IF(
  EXISTS(SELECT 1 FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE()
         AND TABLE_NAME = 'rabbitmq_clusters' AND INDEX_NAME = 'datadog_maintenance_tag' AND NON_UNIQUE = 0),
  'SELECT 1',
  'CREATE UNIQUE INDEX datadog_maintenance_tag ON rabbitmq_clusters (datadog_maintenance_tag)'
);
PREPARE portal_stmt FROM @portal_ddl;
EXECUTE portal_stmt;
DEALLOCATE PREPARE portal_stmt;
