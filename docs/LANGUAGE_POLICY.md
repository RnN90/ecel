# PT-BR — Technical Documentation with English Technical Terminology

Política oficial de documentação do programa ECEL, aprovada pelo responsável técnico em 29/11/2026 e vigente até revisão expressa.

## Diretriz

Escreva em português brasileiro toda a prosa destinada à leitura humana: explicações, orientações, justificativas e conteúdo educacional. Preserve a terminologia técnica em inglês quando esse uso for consolidado ou tornar o texto mais natural e preciso.

Localizar não significa traduzir literalmente. Termos técnicos em inglês não caracterizam falha de localização, e traduções artificiais não devem ser criadas apenas para eliminá-los. Priorize naturalidade, precisão técnica, consistência terminológica e a linguagem usual em ambientes corporativos de engenharia de software, Cloud Computing, Platform Engineering, DevSecOps e Cyber Security.

## Terminologia preservada

Mantenha os nomes oficiais usados pelos fabricantes e por suas documentações. Conforme o contexto, preserve em inglês:

- nomes de serviços, recursos e componentes cloud, incluindo AWS e Azure;
- Design Patterns, Architecture Patterns e Engineering Patterns;
- conceitos de segurança, redes, desenvolvimento de software e infraestrutura;
- terminologia de Terraform, Kubernetes, GitHub, CI/CD e inteligência artificial;
- nomes de etapas, Quality Gates, workflows e jobs;
- identificadores técnicos, siglas e acrônimos.

Exemplos: Golden Path, Quality Gates, Pull Request, Bootstrap, Rollback, Deployment, Workflow, Pipeline, Runtime, Guardrails, Policy as Code, Infrastructure as Code, Event-Driven Architecture, Dead Letter Queue, Circuit Breaker, Retry, Timeout, Idempotency, Least Privilege, Trust Policy, Permission Boundary, Resource Tagging, State Locking, Remote Backend, Drift Detection, Shared Modules, Supply Chain Security, Secret Scanning, Observability, Logging, Tracing e Monitoring.

A lista é exemplificativa. Use cada termo de forma consistente no documento. Não renomeie serviços, APIs, comandos, parâmetros, arquivos ou identificadores. Preserve a fidelidade de logs, resultados brutos e citações e escreva as explicações sobre eles em PT-BR.

## Abrangência

A política se aplica aos quatro repositórios do programa, aos templates, aos módulos Terraform, aos LABs e à documentação interna de engenharia, incluindo READMEs, guias, ADRs, orientações de contribuição e material educacional. Repositórios derivados do Golden Path herdam esta política.

## Critério de aceite

O critério é a qualidade e a naturalidade do texto, com precisão técnica e consistência terminológica, e não a ausência de termos em inglês. Não use ferramentas, contagens ou Quality Gates para medir a proporção de palavras em inglês.

A preservação de terminologia não autoriza frases, parágrafos ou documentos inteiros em inglês. Licenças, logs brutos, evidências históricas, checksums, receipts, lockfiles e saídas geradas por ferramentas, como blocos do terraform-docs, são preservados como exceções; a prosa ao redor deles permanece em PT-BR.
