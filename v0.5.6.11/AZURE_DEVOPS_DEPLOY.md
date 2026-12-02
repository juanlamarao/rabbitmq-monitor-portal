# Deploy da v0.5.6.11 no EKS pelo Azure DevOps

Use o **conteúdo da versão** como raiz do checkout corporativo. Configure o contexto de build como `.` e respeite a grafia dos nomes no agente Linux.

| Saída do pipeline | Dockerfile | Uso |
| --- | --- | --- |
| `ImageName1` | `Dockerfile_frontend` | Nginx, interface e proxy da API |
| `ImageName2` | `Dockerfile_backend` | API, worker, scheduler, dispatcher, reconciliador, CronJob e verificação do schema |

O Dockerfile do frontend inclui as duas interfaces na mesma imagem. O contêiner escolhe a variante pela variável `FRONTEND_VARIANT` do Deployment e usa `classic` por padrão. [Seleção da interface](docs/frontend-variants.md)

## Imagens e variáveis de ambiente

Construa as duas imagens e publique-as em `registry.pactual.net/<imagem>` com tag imutável ou digest. Substitua cada marcador pelo endereço completo uma única vez. As imagens base usam o mesmo registry por padrão. Os argumentos `PYTHON_IMAGE`, `NODE_IMAGE` e `NGINX_IMAGE` permitem indicar o caminho completo do espelho aprovado pelo BTG. O laboratório local usa esses argumentos para obter as bases públicas.

O build Python instala `backend/requirements.txt` com o índice explícito `-i https://pypi.org/simple`. O argumento de build `PIP_TRUSTED_HOST` inclui `pypi.org`, `pypi.python.org` e `files.pythonhosted.org`. Esse ajuste flexibiliza a verificação TLS nesses hosts. Quando a CA corporativa estiver instalada no agente/imagem, valide o build com esse argumento vazio e com `NPM_STRICT_SSL=true`.

| Estágio | Manifesto | Variable Group de referência | Valor de `RBTMQ_PORTAL_ENVIRONMENT` |
| --- | --- | --- | --- |
| DEV | `k8s/kubernetes.dev.yaml` | [Exemplo DEV](k8s/library/azure-devops-library-dev.env.example) | `development` |
| UAT | `k8s/kubernetes.uat.yaml` | [Exemplo UAT](k8s/library/azure-devops-library-uat.env.example) | `uat` |
| PROD | `k8s/kubernetes.prod.yaml` | [Exemplo PROD](k8s/library/azure-devops-library-prod.env.example) | `production` |

Cada exemplo lista os nomes de Library usados pelo manifesto. Configure namespace, classe de Ingress, hostname público, redirect URI do Entra, LDAP/TLS e imagens MySQL/Redis para o ambiente real. O hostname de PROD pode não ter sufixo. A URI de callback deve corresponder à registrada no Entra. Preserve a chave Fernet de cada banco para continuar lendo as credenciais gravadas.

## Sequência do pipeline

1. Na raiz da versão, execute `python k8s/sync_manifests.py --check`, a suíte Python, o typecheck e o build do frontend. Construa as imagens da tabela e promova o mesmo par validado de DEV para UAT e PROD.
2. Substitua `__RBTMQ_PORTAL_*__`, `ImageName1` e `ImageName2` em uma cópia temporária do manifesto do estágio. Marque as credenciais e o hash do administrador como secretos na Library. Use substituição que preserve strings YAML, inclusive quando o valor contém aspas ou barras. Faça o job falhar se restar algum marcador ou houver imagem fora do registry esperado. O manifesto resolvido deve ficar restrito ao agente, sem impressão nos logs nem publicação como artefato.
3. Confira o contexto EKS e o namespace do estágio. Valide a cópia resolvida com `kubectl apply --dry-run=server -f <manifesto-resolvido>`. Na etapa de deploy aprovada, aplique esse mesmo arquivo. O Ingress pressupõe terminação HTTPS na infraestrutura corporativa.
4. Acompanhe os StatefulSets MySQL/Redis e os Deployments da API, frontend, worker, dispatcher e reconciliador. O scheduler vem com zero réplicas. O CronJob de diretório tem agendamento independente. Verifique `/healthz` no frontend e `/api/health` pelo Ingress. No DEV, valide login Entra, escopo de edição por cluster, consulta LDAP e reconciliação de uma fila autorizada antes da promoção.

## Bootstrap e upgrade do MySQL

Para volumes novos, o initContainer `prepare-schema` usa a imagem MySQL da Library e grava o SQL completo no volume de inicialização. O entrypoint do MySQL o executa quando cria o diretório de dados. Para editar o schema, altere `backend/mysql/init/001_schema.sql`. Para editar recursos comuns, altere `k8s/kubernetes.dev.yaml`. Em ambos os casos, execute `python k8s/sync_manifests.py` e revise o diff dos três arquivos. As Libraries fornecem os valores de deploy de cada ambiente, e a seleção do frontend fica no manifesto do estágio.

O initContainer `wait-mysql-schema` verifica e aplica automaticamente as migrações 015 a 017 em bancos com a base da v0.5.6.9 ou posterior. Um lock MySQL serializa o upgrade entre pods. Faça backup antes de atualizar um ambiente. A conta usada no upgrade precisa de permissões de `ALTER`, `INDEX`, `REFERENCES`, `SELECT` e `UPDATE` nas tabelas envolvidas. Com uma conta limitada ao runtime, execute os [scripts para DBeaver](docs/zabbix-cutover.md#upgrade-manual-com-dbeaver) antes do rollout. Bancos anteriores à v0.5.6.9 precisam primeiro das migrações históricas correspondentes.

Para reverter a aplicação com o schema da v0.5.6.10, use o manifesto e o par de imagens da entrega anterior no mesmo ambiente, preservando os PVCs, as credenciais e a chave Fernet.
