# Histórico de versões

Entradas em ordem decrescente. As notas do projeto e os READMEs das versões anteriores fundamentam os registros históricos. As informações de migração descrevem a entrega correspondente. Para um upgrade atual, consulte o [guia de deploy](AZURE_DEVOPS_DEPLOY.md).

## v0.5.6.11

- Reorganizou a raiz para o padrão do BTG, com dois Dockerfiles, um `requirements.txt` e o laboratório Docker em `k8s/local/`.
- Unificou o contrato dos manifestos DEV/UAT/PROD. O Azure DevOps Library fornece `APP_ENV`, e o bootstrap do MySQL incorpora o SQL a partir de uma fonte versionada.
- Padronizou o registry corporativo e ajustou a instalação via pip e a inicialização do Uvicorn.
- Consolidou o README do Portal, as notas de versão e os guias em `docs/`.
- Restringiu a leitura privada aos clusters concedidos, acrescentou grupos leitores e o perfil global SRE OPS e preservou o link público de atendimento.
- Adicionou o fluxo de manutenção do Datadog por tag e a origem Zabbix por vínculo de template, com a regra de substituição do acionamento SRE OPS.
- Adicionou o upgrade automático do MySQL e o script 016 para o fluxo de chaveamento.
- Agrupou filas temporárias por regex, com um monitor editável por grupo e lista de membros por vhost. A migração 017 adiciona os campos do agrupamento. A tela de login usa `branding/logo.svg`.
- Adicionou a interface alternativa `modern`, baseada no Design System v0.2, com tema, navegação e login próprios. A imagem contém as duas interfaces e o contêiner usa `FRONTEND_VARIANT` para selecionar a variante em runtime, com `classic` como padrão.
- Adicionou o cadastro em massa de clusters via CSV e o checklist de homologação do Portal, do Datadog e do chaveamento.

## v0.5.6.10

- Adicionou dimensões extras Datadog por cluster e um controle para desativar a dimensão do cluster nas consultas. A referência pública passou a usar o mesmo escopo.
- Reforçou a validação do endereço de e-mail para VICCI e refinou as dicas dos acionamentos.
- Mudou URLs públicas e CORS dos manifestos para HTTPS. O bootstrap EKS passou a copiar o SQL inicial da imagem de backend.
- A migração 015 adicionou os campos de dimensões aos bancos existentes.

## v0.5.6.9

- Introduziu os acionamentos SRE OPS, CCBP e VICCI por fila, com configuração de templates, validação e reconciliação de webhooks por organização Datadog.
- A migração 014 adicionou o suporte desses acionamentos e webhooks no banco.

## v0.5.6.8

- Separou edição de filas e de clusters. Observabilidade ganhou gestão de clusters, e a edição de filas continuou vinculada ao escopo de editor ou ao papel administrativo.

## v0.5.6.7

- Passou a consultar grupos do Entra via Microsoft Graph, com cache, renovação de verificação durante a sessão e opção de compatibilidade via token.

## v0.5.6.6

- Adicionou coleta via Prometheus, regras de filas temporárias por regex e paginação de 20 filas. Refinou formulários responsivos e diagnóstico do RBAC do Entra.
- A migração 013 atualizou a configuração de coleta e os índices do inventário.

## v0.5.6.5

- Corrigiu o layout dos filtros da auditoria e da referência pública e simplificou textos de algumas páginas administrativas.
- Documentou formas de acessar o MySQL no EKS e incluiu recursos opcionais de acesso.

## v0.5.6.4

- Adicionou relatórios administrativos com prévia e exportação CSV/PDF. Corrigiu a largura do layout e os grids de telas afetadas.
- Documentou o upgrade de bancos corporativos vindos da v0.5.4.

## v0.5.6.3

- Adicionou filtros de auditoria no backend e refinou navegação, dashboard e formulários.
- Ajustou a compatibilidade dos builds com o proxy corporativo e organizou o SQL embutido no YAML.

## v0.5.6.2

- Introduziu variáveis do Portal nos templates, refinou a referência pública e acrescentou o reconciliador Datadog com acompanhamento de execuções.
- As migrações 011 e 012 adicionaram os dados da reconciliação e das variáveis.

## v0.5.6.1

- Tornou atômico o salvamento da configuração e dos templates da fila com a publicação de uma revisão para sincronização. Ajustou a referência pública e corrigiu tela branca na edição.
- A migração 010 corrigiu ocorrências conhecidas de caracteres corrompidos em templates.

## v0.5.6

- Introduziu a fila transacional MySQL e o dispatcher de monitores Datadog, com sincronização orientada a mudanças. A migração 009 criou a fila.
- Aproximou o laboratório Docker Desktop e o EKS com os mesmos nomes de serviços da aplicação e imagens da pipeline.

## v0.5.5

- Introduziu autenticação Entra ID, RBAC por grupos e clusters, login administrativo local e integração com AD corporativo. A migração 007 criou a estrutura de acesso.
- As revisões Visual v1/v1.1 atualizaram login, navegação e aparência. A migração 008 adicionou configurações visuais.
- A revisão minorFix padronizou tokens do Azure DevOps Library e os manifestos DEV/UAT/PROD.

## v0.5.4

- Evoluiu de monitores agrupados para monitores dedicados por fila e template, com o mapeamento de dimensões e métricas Datadog no cadastro de clusters. A migração 006 atualizou a persistência dos monitores.

## v0.5.2

- Passou a criar e atualizar monitores agrupados reais pela API do Datadog a partir do plano salvo, com histórico da sincronização.

## v0.5.1

- Passou a persistir o estado desejado em `generated_monitors` para comparar a configuração planejada com a já aplicada.

## v0.5.0

- Adicionou o planejador Datadog em modo de prévia e a página pública de referência da fila.

## v0.4.1

- Ajustou o autocomplete LDAP/Redis na edição em massa.

## v0.4.0

- Adicionou edição em massa de filas e templates com prévia de impacto e auditoria.

## v0.3.0

- Introduziu a gestão de templates na interface, com herança e ajustes por fila.

## v0.2.1

- Adicionou a limpeza física de filas que permaneceram removidas pelo período de retenção, com padrão de 60 dias.

## v0.2.0

- Adicionou descoberta recorrente via scheduler e worker e a tela de histórico de jobs.

## Fase inicial

O roadmap histórico registra a v0.1.6 como MVP da Fase 1 e a v0.1.7 como revisão planejada de documentação e ajustes visuais. Também lista a v0.5.3 como etapa planejada de sincronização incremental. As notas consultadas detalham a sincronização nas entregas v0.5.2, v0.5.4 e v0.5.6.
