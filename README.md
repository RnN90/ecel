# Enterprise Cloud Engineering Labs (ECEL)

Programa de LABs corporativos para praticar arquitetura de soluções, Cloud Engineering, Platform Engineering e DevSecOps em AWS, Azure e multicloud.

![Licença: Apache 2.0](https://img.shields.io/badge/licen%C3%A7a-Apache%202.0-blue) ![Baseline: 1.0.0 candidate](https://img.shields.io/badge/baseline-1.0.0%20candidate-orange)

## Visão geral

Cada LAB do ECEL reproduz um cenário corporativo realista com dados sintéticos. O participante parte de uma baseline provisionada por Infrastructure as Code, executa desafios Hands-on, investiga falhas e é avaliado por critérios objetivos e verificáveis. O foco não é seguir um tutorial, mas tomar e justificar decisões de arquitetura, segurança, custos, Observability e recuperação.

Este repositório é a porta de entrada do programa e a fonte oficial de sua governança: visão, padrões de engenharia, decisões globais, roadmap e catálogo de LABs.

### Princípios

- **Foundations First, Not Foundations Forever:** a fundação existe para habilitar os LABs, não para crescer indefinidamente.
- **Just-in-Time Engineering:** novos LABs e composições específicas surgem quando há um objetivo ou consumidor concreto, sem expandir a fundação especulativamente (não impõe a implementação prévia de um LAB como condição para módulos do catálogo `ecel-modules`).
- **Module-First Engineering:** o catálogo `ecel-modules` evolui de forma independente com módulos Terraform de padrão enterprise, orientados por capacidades tecnológicas, necessidades arquiteturais e benefícios concretos de reúso, segurança, governança e manutenção.
- **Secure by Design:** dados sintéticos, Least Privilege, versões fixadas e findings sempre visíveis.

## Ecossistema ECEL

```mermaid
flowchart LR
    GOV["ecel<br/>Governança e catálogo"]
    TPL["ecel-template<br/>Golden Path e Quality Framework"]
    MOD["ecel-modules<br/>Catálogo Module-First"]
    LAB["ecel-aws-001-serverless-logistics<br/>LAB AWS-001"]
    GOV -- padrões --> TPL
    GOV -- padrões --> MOD
    GOV -- catálogo --> LAB
    TPL -- scaffolding --> LAB
    MOD -- módulos versionados --> LAB
```

| Repositório | Responsabilidade |
| --- | --- |
| **ecel** (este repositório) | Governança, padrões de engenharia, roadmap e catálogo |
| [ecel-template](https://github.com/RnN90/ecel-template) | Golden Path para criar repositórios e Quality Framework |
| [ecel-modules](https://github.com/RnN90/ecel-modules) | Catálogo independente de módulos Terraform de padrão enterprise (Module-First) |
| [ecel-aws-001-serverless-logistics](https://github.com/RnN90/ecel-aws-001-serverless-logistics) | AWS-001: Enterprise Serverless Logistics Platform |
| [ecel-azure-001-serverless-logistics](https://github.com/RnN90/ecel-azure-001-serverless-logistics) | AZURE-001: Enterprise Serverless Logistics Platform |

## Catálogo de LABs

| ID | LAB | Nível | Estado |
| --- | --- | --- | --- |
| [AWS-001](https://github.com/RnN90/ecel-aws-001-serverless-logistics) | Enterprise Serverless Logistics Platform | L3 Advanced (proposto) | Design inicial; implementação não iniciada |

Novos LABs entram no catálogo somente com objetivo, consumidor e escopo definidos. O [roadmap e a cobertura preliminar de certificações](docs/PROGRAM.md) mostram as próximas etapas.

## Documentação

| Documento | Conteúdo |
| --- | --- |
| [Programa](docs/PROGRAM.md) | Objetivos, modelo dos LABs, roadmap, catálogo e cobertura de certificações |
| [Arquitetura](docs/ARCHITECTURE.md) | Topologia dos repositórios, fontes oficiais e decisões globais |
| [Engineering Standards](docs/ENGINEERING_STANDARDS.md) | Padrões de repositório, Terraform, segurança, lifecycle, FinOps e assessment |
| [Política de documentação](docs/LANGUAGE_POLICY.md) | PT-BR — Technical Documentation with English Technical Terminology |

## Como participar

- **Explorar um LAB:** comece pelo catálogo acima; cada LAB descreve seu cenário, pré-requisitos e estado.
- **Criar um LAB:** use o [Golden Path](https://github.com/RnN90/ecel-template).
- **Propor um módulo reutilizável:** siga o [catálogo de módulos](https://github.com/RnN90/ecel-modules).
- **Evoluir os padrões:** abra uma Issue ou um Pull Request neste repositório, conforme [CONTRIBUTING.md](CONTRIBUTING.md).

## Estado atual

A fundação de engenharia está na baseline **1.0.0 candidate**: o Quality Framework foi homologado em GitHub Actions, por execução manual, no template e no catálogo de módulos; a identidade AWS dedicada ainda não foi estabelecida. Nenhuma infraestrutura cloud foi provisionada pelo programa. O AWS-001 está na fase de design.

## Segurança e licença

Relate vulnerabilidades de forma privada, conforme [SECURITY.md](SECURITY.md). Licenciado sob [Apache License 2.0](LICENSE); consulte também [NOTICE](NOTICE).
