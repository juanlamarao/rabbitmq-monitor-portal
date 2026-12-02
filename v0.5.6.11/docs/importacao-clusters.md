# Cadastro em massa de clusters RabbitMQ

Use [`scripts/import_rabbitmq_clusters.py`](../scripts/import_rabbitmq_clusters.py) com Python 3.10 ou superior. O script usa a API do Portal e vincula clusters às organizações Datadog já cadastradas. O Portal precisa alcançar os hosts RabbitMQ pela rede, pois o cadastro testa a conexão a partir do backend.

## Prepare o CSV

Exporte a planilha como CSV UTF-8. O separador padrão é ponto e vírgula. Se o Excel exportar com vírgula, passe `--delimiter ","`.

```csv
nome;org_datadog;ambiente;dns;tag_cluster;valor_tag_cluster;tag_fila;tag_vhost;dimensoes_extras;tipo_conexao;protocolo;porta;usuario_rabbitmq;senha_env;metrica_mensagens;metrica_consumidores
rabbit-pagamentos;Org Pagamentos;dev;rabbit-pagamentos.example.net;rabbitmq_cluster;pagamentos-dev;queue;vhost;;management_api;https;15672;portal_ro;RABBITMQ_IMPORT_SENHA;;
rabbit-canais;Org Canais;dev;rabbit-canais.example.net;;;rabbitmq_queue;rabbitmq_vhost;service=rabbit-canais|env=dev;prometheus_metrics;https;15692;;;;
```

| Coluna | O que preencher |
| --- | --- |
| `nome`, `org_datadog`, `ambiente`, `dns` | Nome único no Portal, nome exato ou ID da organização já cadastrada, ambiente `dev`/`uat`/`prod` e host RabbitMQ sem protocolo ou porta. |
| `tag_fila`, `tag_vhost` | Chaves das dimensões nas séries do Datadog, como `queue` e `vhost`. |
| `tag_cluster`, `valor_tag_cluster` | Chave e valor da dimensão de cluster. Se informar a chave e deixar o valor vazio, o Portal usa o nome do cadastro. Se a chave estiver vazia, informe pelo menos uma dimensão extra com valor fixo que isole o cluster dentro da organização. |
| `dimensoes_extras` | Filtros estáticos com formato `chave=valor\|chave=valor`. |
| `metrica_mensagens`, `metrica_consumidores` | Nomes das métricas, caso sejam diferentes dos padrões `rabbitmq.queue.messages` e `rabbitmq.queue.consumers`. Os nomes de métricas e as chaves de tags são campos distintos. |
| `tipo_conexao`, `protocolo`, `porta` | `management_api` ou `prometheus_metrics`. O padrão é Management API por HTTPS. A porta padrão é 15672 para Management API e 15692 para Prometheus. Indique o esquema e a porta reais do endpoint. |
| `usuario_rabbitmq`, `senha_env` | Usuário e nome da variável de ambiente com a senha. Obrigatórios para Management API. No Prometheus podem ficar vazios se o endpoint aceitar acesso sem autenticação. Para credenciais comuns, você pode passar `--rabbit-user` e `--rabbit-password-env`. |

O exemplo usa nomes fictícios. Se a sua planilha tem apenas nomes das dimensões, acrescente host, ambiente, protocolo/porta quando forem diferentes dos padrões e as referências às credenciais de descoberta. Cadastre as organizações Datadog na administração do Portal e confira as credenciais antes da importação.

## Execute na sua máquina

Na raiz da versão, simule a importação. O script consulta as organizações e os clusters existentes e lista o que seria cadastrado.

```powershell
python scripts/import_rabbitmq_clusters.py --portal https://portal.dev.example --csv .\clusters.csv
```

Por padrão, a senha de administrador local é solicitada sem eco. Se sua conta usa Entra ID, adicione `--entra-session` e informe o valor do cookie `rmp_session` da sua própria sessão no Portal. Use uma conta Admin ou Observability. O script mantém a sessão em memória e pede um novo valor caso você precise executar novamente. Trate o cookie como uma credencial.

Para aplicar, defina no terminal as variáveis de senha referenciadas no CSV e adicione `--apply`. O exemplo abaixo usa PowerShell 7 para receber uma senha sem gravá-la no histórico.

```powershell
$env:RABBITMQ_IMPORT_SENHA = Read-Host 'Senha RabbitMQ' -MaskInput
python scripts/import_rabbitmq_clusters.py --portal https://portal.dev.example --csv .\clusters.csv --apply
Remove-Item Env:RABBITMQ_IMPORT_SENHA
```

O cadastro é sequencial. Um cluster existente com o mesmo nome e organização é ignorado. Uma divergência de organização gera erro na prévia. Se houver falha durante o cadastro, verifique os itens do resumo e execute novamente para retomar. O script cadastra a configuração e testa a conexão pelo Portal. A descoberta e a criação de vínculos de templates são etapas posteriores no Portal.

A manutenção começa desabilitada pelo importador. Use `--maintenance` só no lote de preparação do chaveamento que deve iniciar silenciado no Datadog. Um cluster pode ser criado e ainda ficar com o downtime pendente. Nessa situação, confira o estado no formulário antes de sincronizar monitores. [Checklist de homologação](homologacao-v0.5.6.11.md)
