# API

O FastAPI publica a especificação em `/openapi.json` e a interface interativa em `/docs` no endereço da API. Pelo Nginx do Portal, use o prefixo `/api` nas rotas. As regras de sessão e autorização também se aplicam ao acesso pelo proxy.

| Área | Rotas principais |
| --- | --- |
| Saúde e dashboard | `GET /health`, `GET /dashboard/overview` |
| Sessão | `GET /auth/login`, `GET /auth/entra/callback`, `POST /auth/local/login`, `GET /auth/me`, `POST /auth/logout` |
| Grupos e diretório | `/access/groups`, `GET /access/diagnostics/me`, `GET /directory/people`, `GET /directory/cache-status`, `POST /directory/refresh-cache` |
| Clusters | `/clusters`, `POST /clusters/{cluster_id}/test-connection`, `POST /clusters/{cluster_id}/discover-queues` |
| Filas | `GET /components/queues/page`, `PUT /components/queues/{queue_id}/configuration`, `/components/queues/{queue_id}/templates` |
| Edição em massa | `POST /components/queues/bulk/preview`, `POST /components/queues/bulk/apply` |
| Templates | `/templates`, `GET /templates/{template_id}/usage`, `POST /templates/{template_id}/impact` |
| Datadog | `/admin/datadog-orgs`, `GET /datadog-sync-queue/summary`, `GET /datadog-sync-queue/status/{queue_id}`, `POST /datadog-reconcile/start`, `GET /datadog-reconcile/latest` |
| Webhooks | `GET /admin/webhooks/templates`, `POST /admin/webhooks/validate`, `POST /admin/webhooks/reconcile` |
| Operação | `/jobs`, `GET /audit-logs`, `GET /reports`, `GET /reports/{report_id}/export.csv`, `GET /reports/{report_id}/export.pdf` |
| Referência pública | `GET /public/queue-reference` |

O fluxo de edição em massa separa a prévia do envio da alteração. O salvamento em `/configuration` reúne os metadados e vínculos com templates em uma alteração. A descoberta por cluster e os disparos de reconciliação respondem com HTTP 202 e devolvem o controle antes de a execução assíncrona terminar.

A referência pública recebe `rabbitmq_cluster`, `vhost` e `queue` como parâmetros. Use codificação de URL, em especial para o vhost `/`. A interface correspondente fica em `/public/queue-reference` no endereço do Portal.

O papel Observabilidade permite gerir clusters. A edição de filas segue as permissões de editor do cluster ou de administrador. As rotas administrativas verificam a autorização no backend. Consulte os [roteadores da aplicação](../backend/app/api/routes/) para parâmetros, respostas e permissões específicas.
