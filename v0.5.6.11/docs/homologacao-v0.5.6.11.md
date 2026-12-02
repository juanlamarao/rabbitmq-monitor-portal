# Checklist de homologação da v0.5.6.11

Registre ambiente, commit, responsáveis, horário e evidências. Comece em DEV com uma organização Datadog de teste e um lote pequeno de clusters. Use os resultados para decidir a promoção e o tamanho do próximo lote.

## Novidades da versão

- [ ] **Imagem única.** A pipeline publica uma imagem de frontend em `ImageName1`. Com a mesma tag, faça rollout com `FRONTEND_VARIANT=classic` e `modern`. Confira logo, navegação, links diretos e retorno a `classic`. No moderno, confira os temas sistema, claro e escuro e a persistência da escolha.
- [ ] **Banco existente.** Faça backup e confira que o initContainer aplica as migrações pendentes 015 a 017. Reinicie os pods e confirme que a segunda execução preserva clusters, vínculos, monitores, permissões e credenciais. Em laboratório separado, confira também o bootstrap com volume vazio e a aplicação manual pelo DBeaver. [Procedimento de upgrade](zabbix-cutover.md#upgrade-manual-com-dbeaver)
- [ ] **Acesso por cluster.** Usuário sem concessão vê inventário vazio. Leitor vê apenas clusters concedidos. Editor altera apenas filas do seu escopo. Teste URL direta, paginação, dashboard e auditoria. Confirme que `Portal.SREOps` vê todos os clusters, com edição dependente de outra concessão. Abra a referência pública da fila pelo alerta sem sessão.
- [ ] **Manutenção.** Um cluster já cadastrado continua com o estado anterior após atualizar. Cadastre um novo cluster de teste com manutenção solicitada. Confira confirmação remota, tag específica e bloqueio da publicação quando a manutenção ficar pendente. Encerre e reabra pelo Portal e confira que a manutenção por ID corresponde ao cluster escolhido.
- [ ] **SRE OPS para migração.** Marque um vínculo de template como importado. Confirme o acionamento SRE OPS com o controle geral da fila desabilitado e com metadados incompletos. Tente desabilitar o acionamento sem um monitor substituto e com um substituto de outra fila. Ambos devem ser bloqueados. Habilite e sincronize um vínculo personalizado na mesma fila e organização para confirmar a liberação.
- [ ] **Filas temporárias.** Cadastre um regex que corresponda a filas em dois vhosts e uma segunda regra sobreposta. Confirme uma linha por regra e que a primeira regra fica com as filas que correspondem a ambas. Abra a lista de membros, edite o template e confirme que um segundo template é recusado. Rode a descoberta com mudança de membros e confira a atualização no mesmo monitor.
- [ ] **Importação em massa.** Simule um CSV, confira associação com organizações e aplique um lote pequeno. Execute novamente para confirmar que os clusters existentes são ignorados. Teste organização divergente, senha ausente, host inacessível e cluster sem dimensão própria. [Importador e formato do CSV](importacao-clusters.md)

## Regressão das funções existentes

- [ ] Login Entra, retorno do SSO, logout, expiração de sessão e administrador local quando habilitado. Verifique atualização de grupos via Microsoft Graph e busca de pessoas pelo LDAP/AD.
- [ ] Criação e edição manual de cluster, teste de conexão e descoberta via Management API ou Prometheus. Na Management API, confirme a marcação de filas removidas. No Prometheus, confira a preservação de filas sem séries.
- [ ] Dashboard, filtros e paginação de filas, gravação de metadados, herança de templates e overrides. Confirme a edição em massa com prévia e o histórico de auditoria.
- [ ] Administração de grupos SRE, organizações Datadog, webhooks, fila de sincronização e reconciliação. Confira Jobs, reexecução e logs.
- [ ] Relatórios CSV e PDF, referência pública com vhost `/` e link para a organização Datadog. Confira desktop e celular.

## Datadog e chaveamento

- [ ] **Organização e query.** Confira que o monitor foi criado na organização correta. Compare as séries e os escopos do Datadog por cluster, fila e vhost. Em um cluster sem dimensão própria, prove que os filtros estáticos excluem séries de outros clusters.
- [ ] **Paridade com Zabbix.** Compare amostras de janelas, thresholds, tipo de agregação e acionamentos com o inventário de origem. Registre diferenças de configuração e valide alertas e recuperações em um piloto. O extrator do Zabbix e a importação de thresholds/macros ficam em uma etapa posterior.
- [ ] **Identidade.** Confirme que editar um template ou alterar membros de um grupo mantém o mesmo ID remoto. Verifique `managed_by:rabbitmq-monitor-portal`, `portal_binding_id` e a tag de manutenção esperada.
- [ ] **Isolamento do downtime.** Na prévia do Datadog, confira que só os monitores com a tag exata do cluster são atingidos. Inclua na amostra um monitor preexistente da organização sem essa tag e um monitor comum do Portal que já tenha recebido a tag. Encerre o downtime pelo Portal e confirme a retomada do alerta do piloto.
- [ ] **Webhooks.** Valide e reconcilie SRE OPS, CCBP e VICCI nas organizações do piloto. Confira menções `@webhook-<nome>`, os campos recebidos e as tags de e-mail do VICCI. Teste onde o marcador de acionamento está na mensagem, separando alerta e recuperação.
- [ ] **SRE OPS com dados incompletos.** Use um monitor de teste marcado como importado e com Jornada, Serviço, Owner e Descrição vazios. Confira se a menção aparece no Datadog, se a entrega chega ao destino e se o SRE OPS abre e encaminha o chamado corretamente. Se o receptor exigir algum campo, registre o mínimo aceito e combine com o time o fallback ou o preenchimento antes do chaveamento. A regra do Portal para acionamento normal da fila continua exigindo os campos.
- [ ] **Falhas e recuperação.** Simule credencial insuficiente ou configuração de webhook inválida no piloto. Verifique o erro na fila, o comportamento da reconciliação e o resultado de corrigir e repetir.

## Volume e decisão de promoção

- [ ] Registre quantidade de clusters, filas, grupos temporários, monitores e organizações antes e depois de cada lote.
- [ ] Meça tempo de cadastro e de descoberta, latência do dashboard e da lista paginada, uso de CPU/memória, conexões MySQL, profundidade e tempo de espera das filas de jobs e de sincronização.
- [ ] Observe erros HTTP, limites de API Datadog, reconciliação, tempo de atualização das filas e estabilidade do Portal durante a carga.
- [ ] Escale o lote por organização apenas depois de o piloto ficar estável. Registre incidentes, resultados, desvios e a aprovação dos responsáveis pelo Portal, Datadog e SRE OPS antes de cada promoção ou chaveamento.
