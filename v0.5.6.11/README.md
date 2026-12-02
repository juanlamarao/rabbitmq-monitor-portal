# RabbitMQ Monitor Portal

O RabbitMQ Monitor Portal reúne inventário, responsabilidade operacional e monitoramento de filas RabbitMQ. As equipes podem descobrir filas, registrar quem responde por elas e aplicar padrões de monitoramento no Datadog com configurações específicas por fila.

## Funcionalidades

| Área | O que o Portal oferece |
| --- | --- |
| Inventário | Dashboard, cadastro e teste de conexão de clusters, descoberta pela Management API ou por métricas Prometheus, filtros, paginação e classificação de filas temporárias. |
| Operação de filas | Cadastro de responsáveis e grupos SRE, edição em massa com prévia de impacto e página pública de referência que pode ser aberta a partir de um alerta. |
| Templates | Criação, edição, consulta de uso e prévia de impacto. As filas herdam a configuração do template e podem sobrescrever campos específicos. |
| Datadog | Gestão de organizações, monitores dedicados por fila/template, dimensões configuráveis por cluster, fila de sincronização e reconciliação. A administração também configura e acompanha os webhooks SRE OPS, CCBP e VICCI. |
| Acesso | Login Entra ID, consulta de grupos via Microsoft Graph, regras de edição por cluster, papel de Observabilidade e administrador local configurável. LDAP/AD fornece a busca de pessoas. |
| Administração | Histórico de jobs, filtros de auditoria, relatórios com exportação CSV/PDF e configuração da aparência do Portal. |

## Estrutura e arquitetura

![Arquitetura no Amazon EKS por ambiente, do Ingress à API, com armazenamento, processamento e integrações externas](img/architecture.png)

| Diretório | Conteúdo |
| --- | --- |
| `backend/` | API FastAPI, coleta RabbitMQ, jobs, dispatcher e reconciliador Datadog, testes e SQL do MySQL. As dependências Python ficam em `requirements.txt`. |
| `frontend/` | Interface React/TypeScript, build Vite e configuração Nginx para servir o portal e encaminhar `/api/`. |
| `img/` | Diagrama de arquitetura. |
| `k8s/` | Manifestos EKS por ambiente, exemplos de Library, sincronização dos YAMLs e ambiente Docker local de desenvolvimento. |
| `docs/` | Referência de arquitetura, API, banco e operação. |

O frontend React/TypeScript é servido pelo Nginx, que encaminha `/api/` ao FastAPI. O MySQL mantém inventário, configuração, fila de sincronização e auditoria. O Redis mantém sessões, cache de diretório e filas de jobs RQ. Workers executam a coleta, e processos dedicados aplicam e reconciliam o estado dos monitores. [Arquitetura](docs/architecture.md)

Para incluir a marca corporativa na tela de login, coloque o SVG autorizado em `frontend/public/branding/logo.svg` antes de construir a imagem frontend.

## Desenvolvimento local

Use Docker Compose e Python 3.12. Na raiz desta versão, configure o laboratório uma vez por checkout e guarde o arquivo de ambiente com seus volumes.

```sh
python -m pip install -r backend/requirements.txt
python k8s/local/setup-local-env.py
docker compose --env-file k8s/local/.env.local -f k8s/local/compose.yaml -p portal-v05611 up --build -d
```

Abra o portal em `http://localhost:3000`. O laboratório usa OpenLDAP e RabbitMQ de demonstração, administrador local e bases públicas para os mesmos Dockerfiles. O nome de projeto acima separa os volumes desta versão. Se outro laboratório ocupar as portas, pare-o antes de iniciar. Para parar esta versão preservando os dados, use o mesmo comando Compose com `stop` no lugar de `up --build -d`.

Para começar a usar o inventário, cadastre um cluster com o host `rabbitmq`, a porta `15672` e as credenciais RabbitMQ criadas no arquivo de ambiente local. Teste a conexão, execute a descoberta e abra a lista de filas. [Guia de operação](docs/operations.md)

## Interfaces do Portal

`FRONTEND_VARIANT=classic` seleciona a interface padrão e `FRONTEND_VARIANT=modern` seleciona a interface baseada no Design System v0.2 com identidade do BTG. As duas usam as mesmas funcionalidades, rotas, autenticação, permissões e APIs. A mesma imagem serve qualquer variante conforme a configuração do contêiner. No desenvolvimento direto, o Vite também lê a variável ao iniciar. [Seleção da interface](docs/frontend-variants.md)

## Deploy corporativo

O conteúdo do pacote pode ocupar diretamente a raiz do repositório do BTG. O Azure DevOps constrói as imagens de frontend e backend, resolve as variáveis do ambiente e aplica o manifesto correspondente no EKS. O guia de deploy detalha as Libraries, o bootstrap do MySQL e as verificações para promover entre DEV, UAT e PROD. [Deploy no Azure DevOps](AZURE_DEVOPS_DEPLOY.md)

## Validação de mudanças

- Na raiz da versão, execute `python k8s/sync_manifests.py --check`.
- Em `backend/`, com as dependências instaladas, execute `python -m unittest discover -s tests`.
- Em `frontend/`, instale as dependências com `npm install` e execute `npm run typecheck` e `npm run build`.
- Em mudanças de empacotamento, construa as duas imagens. Em mudanças de permissões ou integrações, registre no PR o cenário validado e o que ainda depende do DEV corporativo.

## Roadmap

| Linha | Entrega planejada |
| --- | --- |
| `v0.6.x` | Calendários de manutenção, planejamento de downtimes por escopo, aplicação via API Datadog e vínculo aos monitores gerados. |
| `v0.7.x` | Templates compostos, planejamento, criação dos monitores base e dos monitores compostos. |
| `v1.0.0` | Marco histórico de versão produtiva controlada, com critérios de aceite ainda por detalhar. |

## Referências

- [Histórico de versões](CHANGELOG.md)
- [API e permissões](docs/api.md)
- [Banco de dados e evolução do schema](docs/database.md)
- [Chaveamento do Zabbix para o Datadog e scripts SQL](docs/zabbix-cutover.md)
- [Checklist de homologação](docs/homologacao-v0.5.6.11.md)
- [Cadastro em massa de clusters RabbitMQ](docs/importacao-clusters.md)
