-- Execute o script inteiro na mesma sessão MySQL do Portal.
SET @portal_ddl = IF(
  EXISTS(SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE()
         AND TABLE_NAME = 'rabbitmq_queues' AND COLUMN_NAME = 'temporary_regex'),
  'SELECT 1', 'ALTER TABLE rabbitmq_queues ADD COLUMN temporary_regex VARCHAR(500) NULL'
);
PREPARE portal_stmt FROM @portal_ddl;
EXECUTE portal_stmt;
DEALLOCATE PREPARE portal_stmt;

SET @portal_ddl = IF(
  EXISTS(SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE()
         AND TABLE_NAME = 'rabbitmq_queues' AND COLUMN_NAME = 'temporary_group_id'),
  'SELECT 1', 'ALTER TABLE rabbitmq_queues ADD COLUMN temporary_group_id BIGINT UNSIGNED NULL'
);
PREPARE portal_stmt FROM @portal_ddl;
EXECUTE portal_stmt;
DEALLOCATE PREPARE portal_stmt;

SET @portal_ddl = IF(
  EXISTS(SELECT 1 FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA = DATABASE()
         AND TABLE_NAME = 'rabbitmq_queues' AND COLUMN_NAME = 'temporary_group_id'
         AND REFERENCED_TABLE_NAME = 'rabbitmq_queues'),
  'SELECT 1', 'ALTER TABLE rabbitmq_queues ADD CONSTRAINT fk_queue_temporary_group FOREIGN KEY (temporary_group_id) REFERENCES rabbitmq_queues(id) ON DELETE SET NULL'
);
PREPARE portal_stmt FROM @portal_ddl;
EXECUTE portal_stmt;
DEALLOCATE PREPARE portal_stmt;
