# Política de segurança

## Como relatar

Relate vulnerabilidades de forma privada pelo [GitHub private vulnerability reporting](https://github.com/RnN90/ecel/security/advisories/new) deste repositório. Não publique detalhes, credenciais ou evidências sensíveis em Issues ou Pull Requests.

## Escopo

Documentação de governança. O repositório não contém código executável, infraestrutura ou credenciais.

## Princípios

- Somente dados sintéticos.
- Credenciais, Terraform state e plans com secrets nunca são versionados.
- Findings e exit codes brutos permanecem visíveis; exceções exigem aprovação explícita, escopo e prazo em UTC, sem renovação automática.
- A baseline **1.0.0 candidate** não constitui suporte de produção.

## Aceitações temporárias de risco vigentes (até 19/03/2027 UTC)

| Referência | Escopo | Validade (UTC) | Revisões intermediárias | Responsável |
| --- | --- | --- | --- | --- |
| `ECEL-FND-013` | Gate `G07`/`secrets` (`DEFERRED`; Gitleaks `8.24.3`/`8.30.1` bloqueados; controles: GitHub Secret Scanning, Push Protection, revisão humana e regexes `G07`; `detect-secrets` candidato complementar futuro; TruffleHog avaliável sob critérios de licença e uso) | `2027-03-19` | `2027-01-19`, `2027-02-19` | Owner ECEL (`RnN90`) |
| `DECISION-06` | Toolchain Go (`opa 1.23.0`, `terraform-docs 0.25.1`, `tflint 0.66.0`, `trivy 0.77.0`) restrita aos 9 CVEs analisados em 19/12/2026 | `2027-03-19` | `2027-01-19`, `2027-02-19` | Owner ECEL (`RnN90`) |
| `AVD-AZU-0010` | `modules/azure/function-app-flex` (`network_rules` sem bypass `AzureServices`, sob `ADR-003`) | `2027-03-19` | `2027-01-19`, `2027-02-19` | Owner ECEL (`RnN90`) |

Revisões são antecipadas imediatamente diante de novas versões elegíveis, correções upstream, novos CVEs relevantes ou alteração do contexto operacional.

Consulte os [Security Standards do ECEL](https://github.com/RnN90/ecel/blob/main/docs/ENGINEERING_STANDARDS.md#security-standards).
