# Engineering Standards

Padrões que se aplicam a todos os repositórios ECEL. Exceções exigem justificativa registrada e aprovação do responsável técnico.

## Estrutura dos repositórios

A estrutura de um repositório acompanha sua maturidade. Crie diretórios e arquivos quando houver conteúdo real; não crie placeholders para representar uma arquitetura futura.

| Etapa do LAB | Estrutura esperada |
| --- | --- |
| Architecture Design | README, `docs/ARCHITECTURE.md`, ADRs em `docs/decisions/` quando houver decisões, arquivos de colaboração e licença |
| Infrastructure Engineering | Quality Framework adotado do template, `terraform/` com root modules por ambiente |
| Application Engineering | `src/` e `tests/` com o código e os testes da aplicação |
| Lab Engineering | Documentação de desafios, assessment, FinOps e cleanup verificados |

Cada root module Terraform contém `versions.tf`, `providers.tf`, `main.tf`, `variables.tf`, `outputs.tf` e `README.md`.

## Fluxo de trabalho

- `main` protegida, sem force push ou exclusão, com histórico linear.
- Branches curtas `feat/`, `fix/`, `docs/` e `refactor/`, integradas por Pull Request e squash merge.
- Mensagens no padrão Conventional Commits (`feat`, `fix`, `docs`, `refactor`, `test`, `ci`, `chore`).
- Required checks são configurados somente depois que o check existir e tiver sido homologado.
- CODEOWNERS identifica o owner real do repositório, sem equipes fictícias.

## Terraform

- A CLI é fixada em `1.15.8` por `.terraform-version` e `required_version = "= 1.15.8"` nos root modules.
- Módulos reutilizáveis declaram faixas de compatibilidade de providers e nunca configuram providers, backends ou credenciais.
- Root modules restringem versões de providers e versionam `.terraform.lock.hcl` com checksums das plataformas-alvo.
- State é remoto, criptografado, com State Locking e acesso restrito, após aprovação do design de Remote Backend. State nunca é publicado.
- Interfaces, versionamento e consumo de módulos seguem os [padrões do catálogo de módulos](https://github.com/RnN90/ecel-modules/blob/main/docs/TERRAFORM_MODULE_STANDARDS.md).

## Python

- Versão fixada em `3.13.18` por `.python-version`, com `requires-python = ">=3.13.18,<3.14"` e `uv.lock` versionado.
- Dependências são sincronizadas com `--locked`, sem download implícito de interpretadores.
- Atualizações de dependências chegam por Pull Request explícito, com gates e evidências. O CI nunca atualiza locks silenciosamente.

## Quality Gates

O [Quality Framework](https://github.com/RnN90/ecel-template/blob/main/docs/FRAMEWORK.md) executa os gates com uma toolchain fixada e verificada:

| Domínio | Ferramentas |
| --- | --- |
| Terraform | `terraform fmt`, `terraform validate`, TFLint, Trivy, terraform-docs, `terraform test` |
| Policy as Code | OPA 1.23.0 |
| Secrets | Gitleaks |
| Python | Ruff, mypy, pytest, pip-audit, `uv lock --check` |

Cada repositório tem controles automatizados proporcionais à sua responsabilidade, sem replicar a mesma pipeline:

| Repositório | Pipeline |
| --- | --- |
| ecel | Documentation & Governance CI: documentação, catálogo, decisões, secrets e estrutura |
| ecel-template | Framework Quality CI: Quality Framework completo |
| ecel-modules | Terraform Module CI/CD: gates Terraform, policy, secrets e `terraform test` |
| Repositórios de LABs | Infrastructure & Application CI/CD (`ci.yml`, `deploy.yml`, `cleanup.yml`), Assessment e Cleanup, conforme a implementação real |

Findings HIGH e CRITICAL falham por padrão. Severidades menores permanecem visíveis. Ferramenta ausente, banco de advisories indisponível ou cobertura vazia bloqueiam o gate: nunca são tratados como sucesso.

## Security Standards

- **Dados:** somente dados sintéticos. Credenciais, state e plans com secrets nunca são versionados.
- **Supply Chain Security:** adquira apenas artefatos oficiais de versões específicas; verifique checksums, assinaturas ou attestations antes da execução. Checksums da mesma origem detectam corrupção, mas não comprovam proveniência independente. Nada de curl-pipe-shell, `latest`, download implícito de plugins ou upgrade automático em runtime. Attestations não provam que um artefato seja benigno, e a cobertura de componentes nativos e do host é parcial.
- **Isolamento:** código não confiável nunca recebe privilégios de Docker ou sudo do host.
- **CI:** permissões mínimas (`contents: read`), actions fixadas por commit SHA, runners efêmeros, sem `pull_request_target` e sem `secrets: inherit`. `id-token: write` só no nível de job dos workflows de deployment de LAB, em jobs com environment protegido. Workflows novos começam somente com `workflow_dispatch`; triggers automáticos (Pull Request e push) exigem homologação e autorização e só executam gates sem credenciais cloud.
- **Exceções:** toda exceção de risco tem finding ID, escopo, owner, prazo e aprovação explícita. Findings nunca são suprimidos e exit codes brutos são preservados.
- **Identidade cloud:** identidade dedicada por LAB, Least Privilege e sessões curtas. Credenciais de outros projetos nunca são reutilizadas.

## Pipeline-Driven Infrastructure Deployment

O provisionamento de LABs acontece somente por pipeline: plan, apply, destroy plan e destroy oficiais rodam no GitHub Actions, com Workload Identity Federation (OIDC), Quality Gates, Terraform Remote State exclusivo e aprovação humana. Execução local não é estratégia de provisionamento nem fallback silencioso quando a pipeline falha.

| Responsabilidade | Escopo |
| --- | --- |
| Engenharia local | Aplicação, Terraform, testes offline, fmt/validate, mock tests, validações de segurança e desenvolvimento dos workflows |
| CI/CD | Quality Gates, federação, plan oficial, aprovação, apply do saved plan revisado, aceite, destroy plan, aprovação do teardown, cleanup e reconciliação |
| Operações humanas | Bootstrap administrativo autorizado, aprovações, desafios hands-on, troubleshooting, alterações intencionais nos exercícios e recovery excepcional e controlado |

- **Identidades:** administrativa (bootstrap da federação), Plan Role, Deployment Role, identidade humana de exercício e execution roles com boundary. A pipeline nunca cria nem altera a própria identidade.
- **Saved plans:** o apply aplica somente o plan revisado, com integridade verificada. Plans e saídas completas nunca vão para logs ou artifacts públicos.
- **Drift intencional:** o que os exercícios alteram não é reconciliado automaticamente; o cleanup reporta resíduos para reconciliação humana.
- **Aprovação:** com um único aprovador, a aprovação registra decisão humana, mas não é segregação entre duas pessoas.

O Golden Path é comum a AWS e Azure. Cada provider implementa os mesmos controles com seus serviços nativos:

| Controle | AWS | Azure |
| --- | --- | --- |
| OIDC Federation | IAM OIDC Provider do GitHub, trust com `aud` e `sub` exatos | Federated Identity Credential (Microsoft Entra ID) com issuer, audience e subject exatos |
| Pipeline Identity | IAM Roles por responsabilidade (plan, deploy) e Permissions Boundary para workloads | User-Assigned Managed Identity ou Service Principal por responsabilidade, RBAC no menor escopo |
| Remote State e Locking | S3 com versioning e lock nativo (`use_lockfile`), key exclusiva por LAB | Storage Account com versioning e lease de blob (backend `azurerm`), container ou key exclusiva por LAB |
| Saved Plan Storage | Bucket privado compartilhado, gravação condicional e expiração curta | Container privado compartilhado, imutabilidade ou gravação condicional e expiração curta |
| Customer-managed Encryption | KMS CMK com uso restrito às identidades CI | Key Vault key (CMK) com acesso restrito às identidades CI |
| Human Approval | GitHub Environments com required reviewers | GitHub Environments com required reviewers |
| Quality Gates | Job sem credenciais cloud, antes de qualquer job autenticado | Idem |
| Cleanup e Assessment | Destroy plan revisado, reconciliação e auditoria de resíduos; assessment read-only | Idem |

A coluna Azure descreve equivalência de design; a implementação Azure correspondente ainda não existe.

## Lifecycle Standards

- Plan e Deployment da baseline são ações explícitas e aprovadas. O CI de validação nunca executa `apply` ou `destroy`.
- Ao iniciar um desafio, registre o estado da baseline. Mudanças manuais intencionais não são reconciliadas automaticamente.
- O assessment é read-only.
- Cleanup exige aprovação, conferência de identidade e conta, plan revisado e escopo restrito aos recursos rastreados.
- Após o cleanup, audite resíduos nos serviços e regiões pertinentes, incluindo filas e DLQs, logs, artifacts, versões, snapshots, chaves e assinaturas de notificações. Recursos desconhecidos não são excluídos automaticamente.
- Documente retenções intencionais e prazos de exclusão, como o período de exclusão de chaves KMS.

### Projetos ECEL Enterprise (Ephemeral Enterprise Architecture)

Projetos com perfil `project_type = "enterprise"` preservam os princípios de Deploy, Cleanup e reconciliação dos LABs ECEL sem alterar contratos ou workflows dos consumidores existentes (`AWS-001`, `AZURE-001`, `ecel-template` e `ecel-modules`) e sem criar um framework paralelo, adotando **Ephemeral Enterprise Architecture**:

- **Premissa operacional:** artefatos de engenharia, código-fonte, documentação e automação são permanentes e evolutivos; ambientes de execução são temporários, reproduzíveis e integralmente descomissionáveis (não projetar ambientes de aplicação permanentemente ativos como premissa).
- **Lifecycle obrigatório (9 etapas, executável repetidamente):** (1) Deploy automatizado, (2) Operational Readiness, (3) Utilização funcional do ambiente, (4) Hands-on e experimentação, (5) Architecture Validation, (6) Enterprise Acceptance, (7) Cleanup automatizado, (8) Reconciliação integral e (9) Reconstrução reproduzível.
- **Deploy funcional:** `terraform apply` bem-sucedido não é critério suficiente de conclusão. O Deploy entrega a arquitetura integralmente funcional no escopo da release (infraestrutura cloud, networking, identidades e autorizações, plataforma de execução, workloads, microsserviços, APIs, frontend, persistência, schemas e migrations, mensageria, integrações, dados sintéticos, segurança, observabilidade, testes de prontidão, smoke tests e testes funcionais ponta a ponta), sem exigir configurações manuais posteriores para funcionalidades obrigatórias. Bootstrap administrativo autorizado permanece separado da execução operacional.
- **Utilização e validação:** prever verificação por evidências objetivas de testes funcionais, APIs, integração, identidade e autorização, segurança, resiliência, Failure Injection controlada, recuperação, observabilidade, transações distribuídas, performance proporcional, consistência e Enterprise Acceptance.
- **Cleanup integral e reconciliação:** remover todos os recursos efêmeros da execução (dependências, recursos gerenciados por Kubernetes, Load Balancers, discos, IPs, bancos de dados, mensageria, redes dedicadas, identidades e role assignments temporários, observabilidade, recursos criados por serviços gerenciados, órfãos, falhas parciais, cancelamentos, timeouts, falhas de destruição e recursos em soft-delete). Preservar o state enquanto existirem recursos ativos da execução e nunca remover infraestrutura compartilhada ou de outros projetos. Após o Cleanup, reconciliar Terraform state, inventário cloud, Resource IDs, ownership, tags, identificador único da execução, recursos gerenciados indiretamente, autorizações temporárias e evidências de destruição, com critério de sucesso de **zero recursos efêmeros residuais não autorizados** (registrando eventuais exceções técnicas de retenção obrigatória).
- **Separação permanente vs. temporária:** diferenciar explicitamente artefatos permanentes de engenharia, bootstrap administrativo, backends de state autorizados, identidades operacionais autorizadas, infraestrutura efêmera, dados sintéticos e evidências de homologação. Qualquer recurso cloud persistente exige justificativa, autorização, inventário e contabilização explícitos, sem dependências persistentes pagas criadas silenciosamente.

## FinOps Standards

- Nome lógico: `ecel-<provider>-<lab>-<environment>-<component>`, adaptado aos limites de cada serviço.
- Tags obrigatórias em recursos cloud de LABs: `program=ECEL`, `lab_id`, `environment`, `owner`, `cost_center`, `data_classification=synthetic`; `managed_by` e `baseline_version` quando úteis. Projetos enterprise e plataformas substituem `lab_id` por `project_id` nas tags aplicáveis. Nos LABs (`project_type = "lab"`), aplica-se o lifecycle sob demanda (*On-Demand Infrastructure Lifecycle Management*): a infraestrutura fica provisionada até o owner solicitar o cleanup, sem janela de execução, expiração ou destruição automática. Sem dados sensíveis em nomes ou tags.
- Projetos ECEL Enterprise (`project_type = "enterprise"`) incorporam obrigatoriamente: custo por execução, custo por hora, duração máxima, TTL, ownership, expiração, cleanup de contingência, limites de capacidade, estimativa de custos antes do Deploy e reconciliação financeira posterior, priorizando ambientes efêmeros em vez de ambientes persistentemente ativos.
- Cada LAB ou projeto documenta custos esperados em repouso e em atividade, premissas regionais, retenções técnicas (logs, filas, soft delete e saved plans), orçamento, alertas, método de cleanup e auditoria de resíduos. Retenção técnica não é expiração operacional.
- Free Tier não é premissa. Alertas de orçamento não são spending caps e não interrompem automaticamente o faturamento.
- Limites de retenção, concorrência, retries e consumo de tokens de IA derivam de requisitos reais.

## Metadata de Projeto, Perfis e Compatibilidade

O schema normativo de metadata (`schema_version = 2`, mantido oficialmente no [ecel-template](https://github.com/RnN90/ecel-template)) suporta quatro perfis (`project_type`) de forma *fail-closed* e sem fallbacks permissivos:

| Perfil (`project_type`) | Finalidade | Base comum (`schema_version = 2`, `program`, `project_type`, `project_id`, `owner`, `data_classification = "synthetic"`) | Atributos de deployment / FinOps (`environment`, `cost_center`, `budget_usd > 0`, `region` ou `regions`) | `lab_id` |
| --- | --- | --- | --- | --- |
| `lab` | LABs educacionais (ex.: `AWS-001`, `AZURE-001`) | Obrigatório | Obrigatório | Obrigatório |
| `enterprise` | Projetos corporativos (ex.: `DCEP`, `ECEL — AI Gateway Enterprise Platform`) | Obrigatório | Obrigatório | Proibido |
| `platform` | Plataformas compartilhadas e fundações | Obrigatório | Obrigatório | Proibido |
| `module-catalog` | Catálogos independentes de módulos Terraform (`ecel-modules`) | Obrigatório | Não exigido | Proibido |

- **Separação de camadas:** (1) *metadata normativo do projeto* (`metadata.json` / `foundation.rego`); (2) *tags e labels de recursos cloud* (`tags` / `default_tags`); (3) *metadata de ambientes de deployment*; (4) *contratos de módulos Terraform* (módulos reutilizáveis nunca exigem `lab_id` ou `project_type`); e (5) *metadata de fixtures de teste*.
- **Compatibilidade legada:** consumidores existentes (`AWS-001` com `lab.rego` própria e `AZURE-001`) preservam seus contratos históricos por adoção **opt-in** de snapshots, sem migração compulsória nem inferência permissiva de `schema_version` ausente.

## Assessment

Cada desafio define objetivo, entradas sintéticas, baseline inicial, ações permitidas, verificações read-only, findings esperados e critérios de conclusão. A evidência registra conta, região, escopo e timestamp, com valores observados e esperados separados e dados sensíveis removidos.

A pontuação é a razão entre controles obrigatórios aprovados e controles obrigatórios totais; controles críticos de segurança são mandatórios. Verificação indisponível ou bloqueada é distinta de FAIL e de PASS.

## Documentação

- Prosa em PT-BR com terminologia técnica em inglês, conforme a [política de documentação](LANGUAGE_POLICY.md).
- O README de um LAB apresenta cenário, objetivos, arquitetura, pré-requisitos, custos, Deployment, desafios, assessment e cleanup, sempre proporcionais ao estágio real.
- ADRs registram contexto, alternativas, decisão, status e consequências. Propostas são identificadas como propostas.
- Comandos documentados precisam funcionar. Arquitetura planejada nunca é apresentada como implementada.

## Continuidade entre ferramentas de implementação

Toda ferramenta de implementação, humana ou automatizada, segue as mesmas decisões arquiteturais, Engineering Standards, Quality Gates, autorizações humanas, critérios de aceite e governança Git. Ao trocar a ferramenta de implementação, retomar o checkpoint e conferir as evidências, o staging e os processos pendentes antes de escrever. Instruções específicas de uma ferramenta remetem às fontes normativas compartilhadas.
