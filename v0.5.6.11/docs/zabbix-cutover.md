# Chaveamento de RabbitMQ do Zabbix para o Datadog

## Preparação

1. Associe o perfil de leitura global à App Role Entra `Portal.SREOps`. Em **Permissões de Acesso**, conceda os clusters de cada grupo e marque a edição apenas para grupos que devem editar filas. Associações de editores já existentes mantêm essa permissão. O link público da fila permanece disponível para atendimento de alertas.
2. Cadastre as organizações Datadog e configure o webhook SRE OPS em **Administração → Webhooks**. Reconcilie a configuração na organização antes de sincronizar monitores migrados.
3. Cadastre o cluster com **Iniciar em manutenção no Datadog** selecionado. O Portal sugere uma tag dedicada `portal_cutover:id-<ambiente>-<id>`. Para personalizar, use `portal_cutover:<identificador>` antes da sincronização. A chave segue separada das dimensões das métricas. O Portal confirma a manutenção antes de publicar os monitores do cluster.
4. Durante o cadastro das configurações das filas, marque os vínculos importados do Zabbix. O SRE OPS é habilitado nesses monitores mesmo quando a configuração geral da fila está desabilitada. Para removê-lo de um vínculo migrado, habilite e sincronize um monitor personalizado na mesma fila e organização. A configuração da fila continua aplicável aos monitores comuns.

Se Jornada, Serviço, Owner ou Descrição ainda estiverem em preenchimento, o vínculo importado consegue gerar a menção do SRE OPS com o webhook configurado. Valide o payload no receptor com dados incompletos antes da promoção. Para o acionamento normal configurado na fila, o Portal exige esses quatro campos.

## Chaveamento

Confira no Datadog se a manutenção está ativa, se a tag corresponde aos monitores esperados e se o webhook consta na mensagem. No horário combinado, encerre a manutenção pelo formulário do cluster. O Portal cancela a manutenção pelo ID. Para voltar a silenciar o cluster, use **Habilitar manutenção**, que agenda um novo downtime sem término. A chave da organização precisa da permissão Datadog de gerenciamento de downtimes. [API de downtimes do Datadog](https://docs.datadoghq.com/api/latest/downtimes/)

Para trocar a tag de um cluster existente, encerre a manutenção, salve a nova tag e aguarde a sincronização dos monitores. O Portal verifica a tag da última configuração aplicada antes de reabrir a manutenção. Se uma tentativa automática de criar a manutenção falhar em um cluster novo, o formulário mostra o estado pendente. Após corrigir o motivo da falha, use **Habilitar manutenção** para tentar novamente.

## Upgrade manual com DBeaver

Selecione a conexão MySQL do Portal. Confirme o schema antes do upgrade com `SELECT DATABASE();`. Use uma conta com permissão de migração e execute os arquivos inteiros no modo **Executar script SQL**, na mesma sessão, antes de iniciar o rollout. Cada script suporta reexecução.

1. [015 — dimensões de cluster](../backend/mysql/upgrade/015_v0_5_6_10_cluster_extra_dimensions.sql)
2. [016 — acesso e chaveamento](../backend/mysql/upgrade/016_cluster_access_and_cutover.sql)
3. [017 — grupos de filas temporárias](../backend/mysql/upgrade/017_temporary_queue_groups.sql)

```sql
SELECT TABLE_NAME, COLUMN_NAME, COLUMN_TYPE
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = DATABASE()
  AND COLUMN_NAME IN (
    'datadog_use_cluster_dimension', 'datadog_extra_dimensions',
    'can_edit', 'imported_from_zabbix', 'migration_sre_ops_disabled',
    'datadog_maintenance_tag', 'datadog_downtime_id', 'datadog_maintenance_requested',
    'temporary_regex', 'temporary_group_id'
  )
ORDER BY TABLE_NAME, COLUMN_NAME;
```

O extrator de monitores ativos, macros de acionamento e thresholds do Zabbix é uma etapa posterior a este fluxo.
