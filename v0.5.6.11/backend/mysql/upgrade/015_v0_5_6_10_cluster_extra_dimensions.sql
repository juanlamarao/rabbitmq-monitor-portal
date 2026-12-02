-- Use a conexão do banco do Portal e execute o arquivo inteiro na mesma sessão.
-- Compatível com MySQL 8.4. Pode retomar uma aplicação parcial da migração 015.
SET @portal_ddl = IF(
  EXISTS(SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE()
         AND TABLE_NAME = 'rabbitmq_clusters' AND COLUMN_NAME = 'datadog_use_cluster_dimension'),
  'SELECT 1',
  'ALTER TABLE rabbitmq_clusters ADD COLUMN datadog_use_cluster_dimension BOOLEAN NOT NULL DEFAULT TRUE'
);
PREPARE portal_stmt FROM @portal_ddl;
EXECUTE portal_stmt;
DEALLOCATE PREPARE portal_stmt;

SET @portal_ddl = IF(
  EXISTS(SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE()
         AND TABLE_NAME = 'rabbitmq_clusters' AND COLUMN_NAME = 'datadog_extra_dimensions'),
  'SELECT 1',
  'ALTER TABLE rabbitmq_clusters ADD COLUMN datadog_extra_dimensions JSON NULL'
);
PREPARE portal_stmt FROM @portal_ddl;
EXECUTE portal_stmt;
DEALLOCATE PREPARE portal_stmt;

UPDATE rabbitmq_clusters
  SET datadog_extra_dimensions = JSON_ARRAY()
  WHERE datadog_extra_dimensions IS NULL;

SET @portal_ddl = IF(
  EXISTS(SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE()
         AND TABLE_NAME = 'rabbitmq_clusters' AND COLUMN_NAME = 'datadog_extra_dimensions'
         AND IS_NULLABLE = 'YES'),
  'ALTER TABLE rabbitmq_clusters MODIFY COLUMN datadog_extra_dimensions JSON NOT NULL',
  'SELECT 1'
);
PREPARE portal_stmt FROM @portal_ddl;
EXECUTE portal_stmt;
DEALLOCATE PREPARE portal_stmt;
