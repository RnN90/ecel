# Changelog

## Unreleased

- `docs/PROGRAM.md`: registrados a release `v1.0.0` e o encerramento formal do **Digital Commerce Enterprise Platform (DCEP)** em 30/12/2026.
- `docs/ENGINEERING_STANDARDS.md` e `docs/PROGRAM.md`: incorporada a diretriz obrigatória **Ephemeral Enterprise Architecture** para projetos `project_type = "enterprise"` (lifecycle em 9 etapas, Deploy funcional, validação, Cleanup integral, reconciliação, separação permanente vs. temporária e FinOps com TTL/custo por execução/reconciliação financeira), preservando integralmente os contratos e workflows dos LABs existentes, além do registro de portfólio do **Digital Commerce Enterprise Platform (DCEP)** e do **AI Gateway Enterprise Platform** (AWS + Azure, implementação não iniciada).
- `docs/ENGINEERING_STANDARDS.md`: formalizado o modelo genérico de metadata (`schema_version = 2`) com os perfis `lab`, `enterprise`, `platform` e `module-catalog`, `lab_id` condicional ao perfil `lab`, separação de camadas e adoção opt-in para consumidores legados (Plan 02.2).
- Formalizadas até `2027-03-19` (UTC), com revisões intermediárias em `2027-01-19` e `2027-02-19` (sem renovação automática), as aceitações temporárias de risco `ECEL-FND-013`, `DECISION-06` e `AVD-AZU-0010`; `G07` atualizado com validação temporal UTC e testes de expiração.
- Evolução estratégica de `ARCH-REPO` para **Module-First Engineering**: o catálogo `ecel-modules` passa a evoluir de forma independente de LABs consumidores prévios, preservando a `ADR-015` (SemVer por repositório e consumo por SHA imutável) e o princípio *Just-in-Time Engineering* para novos LABs e composições específicas.
- ADR-015 aceita em 05/12/2026: SemVer por repositório no catálogo de módulos, release somente de commit aprovado pelos Quality Gates do catálogo e consumo pelo SHA completo.

### Documentation & Governance CI

- Validador `scripts/governance_checks.py` (somente biblioteca padrão do Python) com os gates G01–G08 e verificação separada de links externos, com proteção contra acesso a endereços internos, executável localmente e pela pipeline.
- G07 Secret Scanning DEFERRED: o scanner completo está suspenso por vulnerabilidades no binário disponível; um controle compensatório de alta confiança continua ativo.
- Workflow `governance-ci.yml` somente por `workflow_dispatch`, com `contents: read`, checkout fixado por SHA e sem secrets, OIDC, cache ou artifacts.
- Testes positivos e negativos do validador em `tests/`.
- Engineering Standards: pipelines proporcionais por repositório e workflows iniciados por `workflow_dispatch`; estado da homologação do Quality Framework atualizado.

### Revisão final de engenharia

- Governança passa a conter somente documentação: o Quality Framework, a fixture sintética, `metadata.json`, `policy/` e os demais arquivos do template foram removidos, pois este repositório não tem código a validar.
- README, programa, arquitetura e Engineering Standards reestruturados; Security, Lifecycle e FinOps Standards organizados em seções próprias.

### Histórico anterior

- Bootstrap inicial e política de documentação preservados no histórico.
- Localização integral da prosa e preservação da terminologia técnica.
- Consolidação de padrões globais, roadmap e catálogo, com referências às fontes oficiais.
- Framework, pins, locks, licenças e fixtures técnicas preservados. Sem release, Deployment ou ativação de Workflow.
