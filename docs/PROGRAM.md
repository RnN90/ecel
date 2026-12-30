# Programa ECEL

## Objetivos

O ECEL desenvolve competências de engenharia em nível corporativo por meio de LABs práticos. Cada LAB deve permitir que o participante:

- projete e justifique uma arquitetura cloud para um problema de negócio realista;
- provisione e evolua infraestrutura com Terraform, segurança e custos sob controle;
- investigue falhas, recupere o ambiente e registre evidências;
- demonstre as decisões tomadas por meio de um assessment objetivo.

## Modelo de um LAB

| Elemento | Descrição |
| --- | --- |
| Cenário | Contexto corporativo, problema de negócio e restrições, sempre com dados sintéticos |
| Baseline | Ambiente inicial provisionado por Terraform, reproduzível e com custo conhecido |
| Desafios Hands-on | Mudanças, incidentes e investigações executados pelo participante, inclusive no console |
| Assessment | Verificações read-only com resultado esperado, resultado observado e evidência |
| Cleanup | Remoção autorizada dos recursos rastreados e auditoria de resíduos e custos |

Os desafios de console fazem parte do aprendizado: o CI valida a baseline, mas nunca reverte automaticamente as mudanças do participante.

## Ciclo de evolução de um LAB

O ciclo oficial é Architecture Design → IaC → CI/CD → Deployment → Hands-on → Validation → Teardown → Technical Article. O programa organiza ciclos de cinco LABs compactos, tecnicamente distintos e complementares. Cada LAB tem repositório dedicado. Após o teardown verificado, o responsável revisa a publicação técnica correspondente em renanortega.com.br pelo fluxo Markdown existente do site pessoal.

A estrutura de engenharia do repositório cresce por etapa:

1. **Architecture Design:** cenário, objetivos, arquitetura conceitual e decisões (ADRs).
2. **Infrastructure Engineering:** baseline Terraform, adoção do Quality Framework e identidade cloud dedicada.
3. **Application Engineering:** código da aplicação, testes e contratos.
4. **Lab Engineering:** desafios, assessment, FinOps e cleanup verificados.

## Roadmap

1. Homologar a execução do Quality Framework em GitHub Actions, sem credenciais cloud. Concluído por execução manual no template e no catálogo de módulos.
2. Estabelecer a identidade AWS dedicada, a região, o orçamento e o lifecycle do primeiro LAB.
3. Implementar o AWS-001 em incrementos, consumindo módulos versionados do catálogo `ecel-modules` e mantendo composições específicas no próprio LAB.
4. Ampliar o catálogo para outros LABs AWS, Azure e multicloud a partir de objetivos concretos.

As etapas representam dependências de execução, não novas fases de fundação.

## Catálogo

| ID | LAB | Repositório | Nível | Estágio |
| --- | --- | --- | --- | --- |
| AWS-001 | Enterprise Serverless Logistics Platform | [ecel-aws-001-serverless-logistics](https://github.com/RnN90/ecel-aws-001-serverless-logistics) | L3 Advanced (proposto) | Infrastructure Engineering |

Uma nova entrada exige objetivo, consumidor, nível de complexidade, escopo e critérios de conclusão. Identificadores e repositórios não são criados apenas para preencher o catálogo.

## Portfólio ECEL Enterprise

Projetos corporativos (`project_type = "enterprise"`) seguem o princípio **Ephemeral Enterprise Architecture** definido nos [Engineering Standards](ENGINEERING_STANDARDS.md#projetos-ecel-enterprise-ephemeral-enterprise-architecture).

| Projeto | Escopo principal | Provedores | Estado |
| --- | --- | --- | --- |
| Digital Commerce Enterprise Platform (DCEP) | Primeiro projeto oficial ECEL Enterprise, concebido desde o início para Deploy funcional completo, utilização, validação e Cleanup integral com reconciliação | Azure | v1.0.0, encerrado em 30/12/2026 ([registro](#registro-dcep-v100)) |
| AI Gateway Enterprise Platform | Próximo projeto estratégico do portfólio: Control Plane, Data Plane, LLM Gateway, MCP Gateway, MCP, Agent Runtime, Knowledge Bases, RAG, Embeddings, LiteLLM, Kong, Token Exchange, On-Behalf-Of, OPA, AI Security e governança multicloud, com Deploy, Operational Readiness, validação, Cleanup e reconciliação coordenados | AWS e Azure (desde a concepção inicial) | Registrado; implementação não iniciada |

### Registro: DCEP v1.0.0

| Campo | Valor |
| --- | --- |
| Identificação | Digital Commerce Enterprise Platform (DCEP), `enterprise-001`, `project_type = "enterprise"` |
| Repositório | `RnN90/ecel-digital-commerce-enterprise-platform` (privado) |
| Release | `v1.0.0`, commit `1e0682a0f1375b6ae7eb2571fca41e101f5a9d67` |
| Arquitetura | Cloud-native em Azure: AKS privado, API Management, Cosmos DB, Event Grid e Service Bus |
| Ciclo de vida | Efêmero: Deploy, validação, Cleanup e reconciliação a cada execução; nenhum runtime ativo |
| Módulos consumidos | `ecel-modules` `v0.7.0`, commit `eb7ef968ee47007cc23da8a1647dc3256b9f88de`: `aks-cluster`, `apim-standard-v2`, `cosmos-sql-serverless`, `event-grid-servicebus` e `log-analytics-app-insights`. O consumo não altera a maturidade dos módulos |
| Enterprise Acceptance | Aprovado em 30/12/2026, em duas execuções completas com zero resíduos não autorizados, e aceite humano de 16 em 16 itens |
| Portabilidade | `PORTABILITY VALIDATED`, `CLEAN CLONE VALIDATED` e `CLOUD LIFECYCLE VALIDATED`. Não houve reprodução por outro operador |
| Fases | 01 a 06 encerradas |
| Risco residual | Um, aceito pelo proprietário só para esta versão e registrado nas decisões de arquitetura do repositório do projeto |
| Custo | Reconciliação financeira pendente da publicação dos valores pelo Azure |
| Dependência permanente | Shared PKI do programa, autorizada e mantida à parte |
| Hands-on | 24 laboratórios disponíveis no repositório do projeto |

## Cobertura preliminar de certificações

| Capacidade | LAB | Evidência planejada |
| --- | --- | --- |
| Arquitetura serverless e Event-Driven Architecture | AWS-001 | ADRs, contratos de eventos e cenários de processamento |
| Segurança e Least Privilege | AWS-001 | Trust Policies, análise de permissões e assessment read-only |
| Infrastructure as Code e lifecycle | AWS-001 | Baseline Terraform, plan revisado, Deployment e cleanup autorizados |
| Observability e recuperação | AWS-001 | Logging, Tracing, Monitoring, falhas controladas e recuperação |
| FinOps | AWS-001 | Estimativa regional, limites de uso, retenção e auditoria de resíduos |

As certificações-alvo ainda não foram definidas. Esta matriz relaciona capacidades a evidências planejadas; ela não reproduz o blueprint de um exame nem comprova cobertura. O mapeamento formal será feito com as fontes oficiais quando as certificações forem escolhidas.
