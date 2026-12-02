# Arquitetura

O MySQL é a fonte da verdade do Portal. O Redis atende sessões, diretório em cache e jobs RQ. Nginx serve a interface React e passa as chamadas de `/api/` para o FastAPI, removendo o prefixo no encaminhamento.

| Processo | Responsabilidade |
| --- | --- |
| API | Valida o acesso, lê e grava configurações, registra auditoria e enfileira trabalho. |
| Worker RQ | Executa tarefas como descoberta de filas, limpeza do inventário e jobs manuais. |
| Scheduler | Agenda tarefas periódicas, como descoberta e limpeza. O Deployment EKS vem com zero réplicas. |
| Dispatcher Datadog | Consome revisões de configuração persistidas na fila MySQL e grava o resultado da sincronização. |
| Reconciliador Datadog | Verifica a consistência dos monitores e processa também a reconciliação de webhooks. |
| CronJob de diretório | Atualiza o cache LDAP no EKS independentemente do scheduler. |

## Inventário RabbitMQ

O discovery pode ser acionado por cluster. O worker consulta a origem, atualiza o inventário MySQL e registra o resultado em Jobs. A Management API fornece atributos de fila e suporta a identificação de filas removidas. A coleta Prometheus agrega as séries dos endpoints configurados. Uma ausência de série nesse modo é insuficiente para declarar uma fila removida.

Filas removidas pela descoberta ficam marcadas no inventário até a limpeza pela política de retenção. O período padrão é de 60 dias.

## Templates e Datadog

A configuração efetiva resulta dos padrões do template e das substituições gravadas no vínculo com a fila. O salvamento da configuração da fila registra uma revisão na fila transacional do MySQL. O dispatcher aplica a configuração desejada no Datadog. Uma revisão mais nova pode deixar a fila pendente para outra passagem.

Os monitores são dedicados à combinação de fila e template na organização correspondente. O escopo usa vhost e fila, com dimensão de cluster e dimensões adicionais conforme o cadastro. A referência pública identifica a fila e fornece contexto para atendimento de alertas.

O reconciliador verifica divergências entre Portal e Datadog. A fila de sincronização tem precedência para alterações já pendentes. A administração dispõe de validação e reconciliação de webhooks por organização.

## Identidade e credenciais

O Entra ID autentica o usuário. O Microsoft Graph é a fonte padrão dos grupos, e o LDAP fornece a busca de pessoas. A API aplica as permissões por papel e cluster. O administrador local é configurável por ambiente.

Credenciais RabbitMQ e Datadog são criptografadas com Fernet. A mesma chave deve estar disponível em todos os processos do ambiente que leem ou gravam esses valores. [Deploy e configuração](../AZURE_DEVOPS_DEPLOY.md)
