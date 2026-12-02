# Banco de dados

O Portal usa MySQL 8.4. O [schema inicial](../backend/mysql/init/001_schema.sql) contém as 21 tabelas da aplicação e seus dados iniciais. A v0.5.6.11 usa o schema da v0.5.6.10.

| Dados | Tabelas |
| --- | --- |
| Inventário e classificação | `rabbitmq_clusters`, `rabbitmq_queues`, `cluster_temporary_queue_regexes` |
| Responsáveis | `sre_groups`, `sre_group_members` |
| Templates e vínculos | `monitor_templates`, `queue_monitor_templates` |
| Monitoramento Datadog | `datadog_orgs`, `generated_monitors`, `datadog_sync_queue` |
| Reconciliação e webhooks | `datadog_reconcile_runs`, `datadog_reconcile_clusters`, `datadog_reconcile_control`, `datadog_webhook_templates`, `datadog_webhook_org_states` |
| Acesso e interface | `portal_users`, `entra_access_groups`, `entra_group_clusters`, `portal_ui_settings` |
| Operação | `job_history`, `audit_logs` |

Os vínculos de templates guardam os ajustes por fila. Campos sem substituição continuam herdando os padrões atuais do template. `generated_monitors` guarda o estado desejado e os dados da aplicação externa. `datadog_sync_queue` controla revisões, tentativas e estado da sincronização por fila.

## Instalação e migrações

No Compose, o schema é montado no diretório de inicialização do MySQL. No EKS, o initContainer grava uma cópia do SQL que está embutido no manifesto. O entrypoint carrega esse SQL quando o diretório de dados está vazio. Para alterar a fonte, edite o SQL em `backend/mysql/init/`, execute `python k8s/sync_manifests.py` e revise o diff dos três manifestos.

Para um banco existente, confira a versão do schema e faça backup antes do upgrade. O SQL de bootstrap contém `CREATE TABLE IF NOT EXISTS` e é insuficiente para acrescentar colunas em tabelas já criadas. O guia de deploy descreve como identificar a necessidade da [migração 015](../backend/mysql/upgrade/015_v0_5_6_10_cluster_extra_dimensions.sql). Bancos anteriores à v0.5.6.9 precisam das migrações correspondentes à versão de origem, disponíveis nos pacotes históricos. [Procedimento de upgrade](../AZURE_DEVOPS_DEPLOY.md)
