# Arquitetura do programa

## Topologia dos repositórios (ARCH-REPO)

Decisão aprovada: quatro repositórios públicos, cada um com uma responsabilidade e um ciclo de evolução próprios.

| Responsabilidade | Fonte oficial | Forma de consumo |
| --- | --- | --- |
| Governança, padrões, roadmap, catálogo e política de documentação | ecel | Referência a documentos deste repositório |
| Golden Path e Quality Framework | ecel-template | Snapshot revisado copiado para o repositório consumidor, com inventário de hashes |
| Módulos Terraform e seus contratos | ecel-modules | Release aprovado consumido por commit SHA imutável |
| Cenário, infraestrutura, aplicação e desafios do AWS-001 | ecel-aws-001-serverless-logistics | Implementação própria do LAB |

Evidências operacionais, aprovações e relatórios de execução permanecem em um workspace privado de engenharia e não são dependências dos repositórios públicos.

## Single Source of Truth

Cada documento normativo tem um único owner. Os demais repositórios fazem referência a ele, sem manter cópias concorrentes. Assim, por exemplo, a política de documentação existe somente aqui, e os padrões de módulos existem somente no catálogo de módulos.

### Distribuição controlada do Quality Framework

O Quality Framework (scripts, manifestos de versões, lockfiles e configuração de ferramentas) é copiado para cada repositório que possui código a validar. A cópia é deliberada: permite executar os gates de forma independente, sem buscar código remoto em tempo de execução e sem referências flutuantes. Cada cópia registra sua origem em `template-inventory.json` e é atualizada somente a partir de um snapshot revisado do template.

Hoje, o framework está presente no template, que é seu owner, e no catálogo de módulos, que valida contratos Terraform. O AWS-001 incorpora um snapshot para validar o código da aplicação e o root Terraform no checkpoint local. A governança também não recebe o framework: valida sua documentação com um validador próprio e mínimo (`scripts/governance_checks.py`), descrito em [CONTRIBUTING.md](../CONTRIBUTING.md#validação).

LICENSE, NOTICE e arquivos de colaboração em `.github/` também se repetem nos quatro repositórios, por serem requisitos de cada projeto independente.

## Decisões globais

| Referência | Decisão | Consequência |
| --- | --- | --- |
| ADR-001 | Foundations First | Reutilizar a fundação existente, sem expansão indefinida antes dos LABs |
| ADR-003 | Baseline Terraform e desafios de console | O CI valida a baseline e não reverte mudanças intencionais do participante |
| ARCH-REPO | Topologia desacoplada e evolução de *Incremental Shared Modules* para **Module-First Engineering** (19/12/2026) | Catálogo independente de módulos Terraform com roadmap, maturidade e lifecycle próprios, orientado por capacidades tecnológicas sem exigir LAB consumidor prévio; composições específicas permanecem nos consumidores |
| ADR-011 | Comandos de Quality Gates compartilhados | Uma única implementação distribuída de forma verificável, sem frameworks concorrentes |
| ADR-015 | SemVer por repositório para o catálogo de módulos (aceita em 05/12/2026) | Release somente de commit da `main` aprovado pelos Quality Gates do catálogo; consumidores (incluindo LABs) consomem pelo SHA completo do commit do release |

Decisões específicas de um LAB são registradas no próprio repositório do LAB. Este documento não amplia autorizações de CI ou cloud.
