# Contribuir com a governança do ECEL

Este repositório mantém visão, padrões, decisões globais, roadmap e catálogo. Aplicações, infraestrutura e desafios pertencem aos repositórios dos LABs; módulos pertencem ao catálogo de módulos.

## Fluxo

1. Abra uma Issue descrevendo o requisito concreto, o consumidor e o critério de aceite.
2. Trabalhe em uma branch curta (`feat/`, `fix/`, `docs/` ou `refactor/`).
3. Abra um Pull Request preenchendo o template: motivação, validação, segurança, custos e Rollback.
4. A integração em `main` é feita por squash merge, com mensagem no padrão Conventional Commits.

## Validação

Antes de abrir um Pull Request, execute localmente os mesmos comandos usados pela pipeline **Documentation & Governance CI** (`.github/workflows/governance-ci.yml`). São necessários apenas Python 3.11 ou superior e Git:

```sh
python3 -m unittest discover -s tests                 # testes do validador
python3 scripts/governance_checks.py                  # gates G01–G08, sem acesso à rede
python3 scripts/governance_checks.py --external-links # links externos (acessa a rede)
```

| Gate | Verifica |
| --- | --- |
| G01 Markdown | Hierarquia de headings, code fences, tabelas, espaços finais e quebra de linha final |
| G02 Links internos | Arquivos e anchors referenciados, inclusive URLs absolutas deste repositório |
| G03 Mermaid | Sintaxe estrutural de `flowchart`; outros tipos de diagrama ficam BLOCKED para inspeção manual |
| G04 Metadados | CODEOWNERS com o owner real e estrutura dos Issue Forms |
| G05 Catálogo de LABs | IDs únicos, mesmo repositório no README e no programa, estágio do ciclo documentado, nenhum LAB declarado implementado antes do estágio final e nenhuma referência a LAB fora do catálogo |
| G06 Governança | Documentos obrigatórios, decisões citadas registradas na arquitetura, ausência de cópias de padrões de outros repositórios e controles de CI dos Engineering Standards |
| G07 Secrets | **DEFERRED**: o scanner completo está suspenso até haver versão corrigida ou alternativa aprovada. O gate executa um controle compensatório de alta confiança (chaves privadas e tokens AWS, GitHub, Slack, Google e Azure, além de supressões inline), que reprova quando encontra algo, mas não equivale a um scanner completo. GitHub Secret Scanning e Push Protection permanecem ativos |
| G08 Estrutura | Ausência de Terraform state, credenciais, caches, ambientes virtuais, evidências privadas e implementações que pertencem aos LABs ou ao catálogo de módulos |

Links externos são verificados em um comando separado, executado pela pipeline somente em execuções confiáveis, nunca em Pull Requests. Só são aceitos destinos `https` na porta 443 que resolvem para endereços públicos, e cada redirecionamento é validado de novo. HTTP 404 ou 410 e destinos proibidos reprovam. Falhas de rede, rate limit, erros 5xx e os limites de quantidade e de tempo aparecem como UNVERIFIED, sem serem confundidos com links quebrados.

Exit codes: 0 (nenhum gate executado falhou ou bloqueou), 1 FAIL, 3 BLOCKED (verificação indisponível). DEFERRED não é PASS: o relatório informa separadamente que a conformidade integral está PARCIAL enquanto algum gate estiver adiado. Cada falha informa arquivo, linha e motivo. Symlinks não são seguidos, e arquivos maiores que 1 MiB não são lidos.

Limitações: os gates comprovam estrutura e consistência, não a qualidade técnica do conteúdo. A validação Mermaid é estrutural (não usa o parser oficial) e a de Issue Forms não é um parser YAML completo. Em um Pull Request, o próprio validador pode ser alterado: mudanças em `scripts/`, `tests/` e `.github/` exigem revisão do owner. Mudanças em padrões continuam exigindo revisão humana e devem indicar o impacto sobre o template, o catálogo de módulos e os LABs existentes.

A pipeline executa hoje somente por disparo manual. Os triggers de Pull Request e de push para `main` serão ativados após a homologação.

## Padrões

Siga os [Engineering Standards](https://github.com/RnN90/ecel/blob/main/docs/ENGINEERING_STANDARDS.md) e a [política de documentação](https://github.com/RnN90/ecel/blob/main/docs/LANGUAGE_POLICY.md): prosa em PT-BR com terminologia técnica em inglês. Nunca versione credenciais, Terraform state, dados reais ou evidências privadas.
