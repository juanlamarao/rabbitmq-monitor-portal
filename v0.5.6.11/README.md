# RabbitMQ Monitor Portal · v0.5.6.11

O portal mantém o inventário de filas RabbitMQ, associa responsáveis e templates a cada fila e sincroniza monitores e webhooks com o Datadog. A API aplica permissões por papel e cluster. O Entra ID autentica o usuário, o Microsoft Graph consulta os grupos e o LDAP/AD fornece o diretório de pessoas.

| Diretório | Conteúdo |
| --- | --- |
| `backend/` | API FastAPI, coleta RabbitMQ, jobs, dispatcher e reconciliador Datadog, testes e SQL do MySQL. As dependências Python ficam em `requirements.txt`. |
| `frontend/` | Interface React/TypeScript, build Vite e configuração Nginx para servir o portal e encaminhar `/api/`. |
| `img/` | Diagrama de arquitetura. |
| `k8s/` | Manifestos EKS por ambiente, exemplos de Library, sincronização dos YAMLs e ambiente Docker local de desenvolvimento. |

O MySQL mantém o inventário, as configurações de monitoramento, a fila de sincronização e a auditoria. O Redis mantém o cache de diretório e as filas de jobs RQ. O discovery usa a Management API ou métricas Prometheus. No modo de métricas, uma fila ausente das séries pode continuar existindo no RabbitMQ.

Para incluir a marca corporativa na tela de login, coloque o SVG autorizado em `frontend/public/branding/btg-logo.svg` antes de construir a imagem frontend.

## Mudanças da v0.5.6.11

O conteúdo desta pasta pode ocupar diretamente a raiz do repositório corporativo. O pipeline constrói as duas imagens pelos Dockerfiles da raiz. Os três ambientes usam o mesmo contrato de variáveis e o bootstrap MySQL segue o formato do DEV corporativo. A versão mantém o schema da v0.5.6.10. [Deploy no Azure DevOps](AZURE_DEVOPS_DEPLOY.md)

## Desenvolvimento local

Use Docker Compose e Python 3.12. Na raiz desta versão, configure o laboratório uma vez por checkout e guarde o arquivo de ambiente com seus volumes.

```sh
python -m pip install -r backend/requirements.txt
python k8s/local/setup-local-env.py
docker compose --env-file k8s/local/.env.local -f k8s/local/compose.yaml -p portal-v05611 up --build -d
```

Abra o portal em `http://localhost:3000`. O laboratório usa OpenLDAP e RabbitMQ de demonstração, administrador local e bases públicas para os mesmos Dockerfiles. O nome de projeto acima separa os volumes desta versão. Se outro laboratório ocupar as portas, pare-o antes de iniciar. Para parar esta versão preservando os dados, use o mesmo comando Compose com `stop` no lugar de `up --build -d`.

## Validação de mudanças

- Na raiz da versão, execute `python k8s/sync_manifests.py --check`.
- Em `backend/`, com as dependências instaladas, execute `python -m unittest discover -s tests`.
- Em `frontend/`, instale as dependências com `npm install` e execute `npm run typecheck` e `npm run build`.
- Em mudanças de empacotamento, construa as duas imagens. Em mudanças de permissões ou integrações, registre no PR o cenário validado e o que ainda depende do DEV corporativo.

O roadmap de produto prevê calendários e downtimes por escopo no Datadog para a linha 0.6.x e templates de monitores compostos para a linha 0.7.x.
