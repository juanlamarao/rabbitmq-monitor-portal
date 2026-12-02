# Operação do Portal

## Descobrir filas e criar monitores

1. Em **Clusters**, cadastre a conexão, selecione a origem de coleta e teste o acesso. Para o laboratório, use o RabbitMQ do Compose descrito no [README](../README.md).
2. Execute a descoberta e acompanhe o resultado em **Administração → Jobs**.
3. Em **Filas**, localize a fila, associe responsáveis e aplique templates. Para editar várias filas, revise a prévia de impacto antes de aplicar a ação.
4. Após cadastrar a organização Datadog e configurar o mapeamento do cluster, acompanhe a sincronização e a reconciliação nas respectivas telas administrativas. Confira o vhost, o nome da fila e as dimensões no escopo esperado.
5. A partir do alerta, abra a referência pública para consultar os dados operacionais da fila.

## Grupos de filas temporárias

Em **Clusters**, informe os regex na ordem em que devem ser avaliados. Cada expressão forma um grupo no cluster, incluindo todos os vhosts. Se uma fila corresponder a mais de uma regra, entra no primeiro grupo. Filas temporárias sem correspondência explícita continuam fora da sincronização individual.

Em **Filas**, abra a linha identificada pelo regex para ver os nomes e vhosts descobertos. Associe um template de métricas e edite os parâmetros e acionamentos como em uma fila comum. O monitor existente é atualizado quando uma descoberta altera a composição do grupo. O filtro usa pares de vhost e fila. Grupos vazios não alertam por ausência de dados. No modo Prometheus, a ausência de uma série continua insuficiente para declarar uma fila removida.

Se uma fila tinha um monitor individual antes de passar para o grupo, revise esse monitor no Datadog antes de ativar o consolidado. A descoberta preserva monitores remotos que já existiam.

## Consultar logs no laboratório

Na raiz da versão, use o mesmo projeto Compose usado na inicialização.

```sh
docker compose --env-file k8s/local/.env.local -f k8s/local/compose.yaml -p portal-v05611 logs --tail=100 rabbitmq-monitor-api rabbitmq-monitor-worker
docker compose --env-file k8s/local/.env.local -f k8s/local/compose.yaml -p portal-v05611 logs --tail=100 rabbitmq-monitor-sync-dispatcher rabbitmq-monitor-reconciler
```

## Diagnosticar no EKS

Use o contexto e o namespace do ambiente e verifique a sequência de dependências no [guia de deploy](../AZURE_DEVOPS_DEPLOY.md). Confira primeiro a saúde do frontend e da API. Se a API aguardar o banco, examine os logs do initContainer `wait-mysql-schema`. Para falhas de coleta, veja o job e os logs do worker. Para falhas Datadog, confira o status da fila de sincronização e a última execução de reconciliação.

Relatórios usam os dados que o Portal já persistiu no MySQL. A prévia usa 100 registros por padrão, o PDF exporta até 1.000 e o CSV exporta o conjunto que corresponde aos filtros.
