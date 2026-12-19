#!/usr/bin/env python3
"""Documentation & Governance CI do ECEL.

Valida Markdown, links, Mermaid, metadados, catálogo de LABs, decisões, secrets e estrutura do
repositório de governança. Usa somente a biblioteca padrão do Python e não acessa a rede, exceto
na verificação opcional de links externos (--external-links).

Exit codes: 0 PASS, 1 FAIL, 3 BLOCKED. NOT APPLICABLE, DEFERRED e UNVERIFIED nunca contam como PASS:
o exit 0 indica que nenhum gate executado falhou ou bloqueou; a conformidade integral só existe
quando nenhum gate está DEFERRED, e o relatório declara isso separadamente.
"""
import argparse
from datetime import date, datetime, UTC
import ipaddress
import json
import os
from pathlib import Path, PurePosixPath
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import unquote, urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
OWNER = "RnN90"
REPOSITORY = "ecel"
SELF_URL = re.compile(rf"^https://github\.com/{OWNER}/{REPOSITORY}/(?:blob|tree)/main/([^#?]*)(?:#(.*))?$")

MAX_TEXT_BYTES = 1 << 20  # Arquivos maiores não são lidos (G08 os reprova).
MAX_MERMAID_LINE = 500
EXTERNAL = {"max_links": 100, "budget_seconds": 120, "timeout_seconds": 10, "max_redirects": 3}

# G07: o scanner Gitleaks está suspenso (ECEL-FND-013: vulnerabilidades CRITICAL e HIGH no binário
# 8.24.3 e na candidata 8.30.1). O gate fica DEFERRED dentro do prazo aprovado e executa controle compensatório
# de alta confiança, que NÃO equivale ao Gitleaks: não cobre entropia, histórico Git nem o conjunto completo de regras.
SECRETS_DEFERRED = ("Gitleaks suspenso (ECEL-FND-013); scanner completo adiado até versão corrigida ou alternativa "
                    "aprovada. Ativos: GitHub Secret Scanning, Push Protection e o controle compensatório deste gate")
SECRETS_EXCEPTION = {
    "finding": "ECEL-FND-013",
    "approved_on": "2026-12-19",
    "valid_until": "2027-03-19",
    "reason": SECRETS_DEFERRED,
}
CLOUD_CREDENTIALS = (
    "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN", "AWS_PROFILE", "AWS_ROLE_ARN",
    "AWS_WEB_IDENTITY_TOKEN_FILE", "AZURE_CLIENT_ID", "AZURE_CLIENT_SECRET", "AZURE_FEDERATED_TOKEN_FILE",
    "ARM_CLIENT_ID", "ARM_CLIENT_SECRET", "ARM_USE_OIDC", "ACTIONS_ID_TOKEN_REQUEST_TOKEN",
)
SECRET_PATTERNS = {
    "private-key": r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----",
    "aws-access-key-id": r"\b(?:AKIA|ASIA|ABIA|ACCA)[A-Z2-7]{16}\b",
    "github-token": r"\b(?:gh[pousr]_[A-Za-z0-9]{36,255}|github_pat_[A-Za-z0-9_]{80,255})\b",
    "slack-token": r"\bxox[abposr]-[A-Za-z0-9-]{10,250}\b",
    "google-api-key": r"\bAIza[0-9A-Za-z_-]{35}\b",
    "azure-storage-account-key": r"AccountKey=[A-Za-z0-9+/]{86}==",
}
SUPPRESSION_MARKER = "gitleaks" + ":allow"  # literal dividido para não marcar este próprio arquivo

# Documentos obrigatórios da governança (owner único, conforme docs/ARCHITECTURE.md).
REQUIRED = ["README.md", "CONTRIBUTING.md", "SECURITY.md", "CHANGELOG.md", "LICENSE", "NOTICE",
            ".github/CODEOWNERS", ".github/pull_request_template.md", "docs/ARCHITECTURE.md",
            "docs/ENGINEERING_STANDARDS.md", "docs/LANGUAGE_POLICY.md", "docs/PROGRAM.md"]
# Documentos normativos cujo owner é outro repositório: cópias aqui violam o Single Source of Truth.
FOREIGN_NORMATIVE = ["docs/TERRAFORM_MODULE_STANDARDS.md", "docs/FRAMEWORK.md", "docs/USAGE.md",
                     "docs/TOOLCHAIN_SECURITY.md"]
# Lista de bloqueio (não allowlist): somente violações concretas da responsabilidade do repositório.
FORBIDDEN_PARTS = {
    ".terraform": "diretório de providers Terraform", "terraform": "implementação Terraform (pertence aos LABs)",
    "modules": "módulos Terraform (pertencem ao catálogo de módulos)", "src": "código de aplicação (pertence aos LABs)",
    "__pycache__": "cache Python", ".pytest_cache": "cache Python", ".mypy_cache": "cache Python",
    ".ruff_cache": "cache Python", "node_modules": "dependências Node", ".venv": "ambiente virtual",
    "venv": "ambiente virtual", ".tox": "ambiente virtual", "local": "estado local", "validation": "evidências de execução",
    ".handoff": "material privado de engenharia", ".aws": "configuração de credenciais", ".azure": "configuração de credenciais",
}
FORBIDDEN_NAMES = [
    (r".*\.tfstate(\..*)?", "Terraform state"), (r".*\.tfplan", "Terraform plan"),
    (r".*\.(tf|tf\.json|tfvars|tfvars\.json)|\.terraform\.lock\.hcl|.*\.tftest\.hcl",
     "implementação Terraform (pertence aos LABs)"),
    (r"\.env(\.(?!example$).*)?", "arquivo de ambiente com possíveis credenciais"),
    (r".*\.(pem|key|p12|pfx|kdbx)|id_(rsa|dsa|ecdsa|ed25519)(\.pub)?|credentials(\.json)?", "credencial ou chave"),
    (r".*\.pyc", "bytecode Python"), (r"\.gitleaks\.toml|\.gitleaksignore", "supressão de findings de secrets"),
]


def readable(root, relative):
    """Arquivo regular, não symlink e dentro do limite: symlinks de PRs nunca são seguidos."""
    path = root / relative
    return not path.is_symlink() and path.is_file() and path.stat().st_size <= MAX_TEXT_BYTES


def read(root, relative):
    if not readable(root, relative):
        raise ValueError(f"{relative}: symlink, ausente ou maior que {MAX_TEXT_BYTES} bytes")
    return (root / relative).read_bytes().decode("utf-8", errors="replace")


class Document:
    """Markdown já segmentado: linhas fora de code fences, headings, slugs, links e blocos Mermaid."""

    FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
    HEADING = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*#*[ \t]*$")
    LINK = re.compile(r"!?\[(?:[^\]\\]|\\.)*\]\(\s*<?([^)\s>]*)>?(?:\s+\"[^\"]*\")?\s*\)")
    REFERENCE = re.compile(r"^ {0,3}\[[^\]]+\]:\s*<?(\S+?)>?(?:\s+\".*\")?\s*$")

    def __init__(self, path, relative):
        self.relative = relative
        self.headings, self.links, self.mermaid, self.problems = [], [], [], []
        raw = path.read_bytes()
        try:
            self.text = raw.decode("utf-8")
        except UnicodeDecodeError:
            self.text = raw.decode("utf-8", errors="replace")
            self.problems.append(f"{relative}: conteúdo não é UTF-8 válido")
        self.lines = self.text.split("\n")
        self.prose = []  # (número da linha, texto) fora de code fences
        fence, info, block, start = None, "", [], 0
        for number, line in enumerate(self.lines, 1):
            match = self.FENCE.match(line)
            if fence:
                if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence) and not match.group(2).strip():
                    if info == "mermaid":
                        self.mermaid.append((start, block))
                    fence = None
                else:
                    block.append(line)
                continue
            if match:
                fence, info, block, start = match.group(1), match.group(2).strip().split(" ")[0].lower(), [], number
                if fence[0] == "`" and "`" in match.group(2):
                    self.problems.append(f"{relative}:{number}: info string de fence com crase")
                continue
            self.prose.append((number, line))
            heading = self.HEADING.match(line)
            if heading:
                self.headings.append((number, len(heading.group(1)), (heading.group(2) or "").strip()))
            code_free = re.sub(r"`+[^`]*`+", "", line)
            self.links += [(number, target) for target in self.LINK.findall(code_free)]
            reference = self.REFERENCE.match(code_free)
            if reference:
                self.links.append((number, reference.group(1)))
        if fence:
            self.problems.append(f"{relative}:{start}: code fence não fechado")
        self.slugs = set()
        seen = {}
        for _, _, text in self.headings:
            base = slug(text)
            count = seen.get(base, 0)
            seen[base] = count + 1
            self.slugs.add(base if count == 0 else f"{base}-{count}")


def slug(text):
    """Anchor gerado pelo GitHub: texto renderizado em minúsculas, sem pontuação, espaços viram hífens."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text).replace("`", "")
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"[^\w\- ]", "", text.lower()).replace(" ", "-")


def publishable(root):
    """Arquivos versionáveis: rastreados ou não ignorados pelo Git (local/ e caches ficam fora)."""
    listed = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                            capture_output=True, check=True, timeout=60).stdout.decode()
    return sorted(p for p in set(filter(None, listed.split("\0"))) if (root / p).is_symlink() or (root / p).is_file())


def documents(root, files):
    return {p: Document(root / p, p) for p in files if p.endswith(".md") and readable(root, p)}


def split_row(line):
    cells, current, code, escaped = [], "", False, False
    for char in line.strip().strip("|") if line.strip() not in {"|", "||"} else "":
        if escaped:
            current, escaped = current + char, False
        elif char == "\\":
            current, escaped = current + char, True
        elif char == "`":
            current, code = current + char, not code
        elif char == "|" and not code:
            cells.append(current.strip())
            current = ""
        else:
            current += char
    return cells + [current.strip()]


def tables(document):
    """Tabelas GFM fora de code fences: lista de (linha inicial, cabeçalho, linhas de dados)."""
    found, rows, start = [], [], 0
    for number, line in document.prose + [(0, "")]:
        if line.lstrip().startswith("|"):
            if not rows:
                start = number
            rows.append((number, line))
            continue
        if rows:
            found.append((start, rows))
            rows = []
    return found


def gate_markdown(root, files, docs):
    problems = []
    separator = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
    for name, doc in docs.items():
        problems += doc.problems
        if not doc.text.endswith("\n") or doc.text.endswith("\n\n"):
            problems.append(f"{name}: o arquivo deve terminar com exatamente uma quebra de linha")
        for number, line in doc.prose:
            if re.match(r"^ {0,3}#{1,6}[^#\s]", line):
                problems.append(f"{name}:{number}: heading sem espaço após '#'")
            trailing = len(line) - len(line.rstrip(" \t"))
            if trailing and not (line.endswith("  ") and trailing == 2 and line.strip()):
                problems.append(f"{name}:{number}: espaços finais")
            if re.search(r"\]\(\s*\)", re.sub(r"`+[^`]*`+", "", line)):
                problems.append(f"{name}:{number}: link com destino vazio")
        levels = [(n, level, text) for n, level, text in doc.headings]
        template = name.startswith(".github/")
        if levels and not template and levels[0][1] != 1:
            problems.append(f"{name}:{levels[0][0]}: o primeiro heading deve ser H1")
        if sum(1 for _, level, _ in levels if level == 1) > 1:
            problems.append(f"{name}: mais de um H1")
        for (_, previous, _), (number, level, _) in zip(levels, levels[1:], strict=False):
            if level > previous + 1:
                problems.append(f"{name}:{number}: heading salta de H{previous} para H{level}")
        for number, _, text in levels:
            if not text:
                problems.append(f"{name}:{number}: heading vazio")
        for start, rows in tables(doc):
            if len(rows) < 2 or not separator.match(rows[1][1]):
                problems.append(f"{name}:{start}: tabela sem linha separadora válida")
                continue
            width = len(split_row(rows[0][1]))
            for number, line in rows:
                if len(split_row(line)) != width:
                    problems.append(f"{name}:{number}: tabela com {len(split_row(line))} colunas; cabeçalho tem {width}")
    return result(problems, applicable=bool(docs), na="Sem documentos Markdown")


def resolve(name, target, docs, files):
    """Valida uma referência interna; devolve a mensagem de erro ou None."""
    path, _, anchor = target.partition("#")
    if not path:
        return None if slug_ok(docs.get(name), anchor) else f"anchor inexistente '#{anchor}'"
    relative = os.path.normpath(str(PurePosixPath(name).parent / path)).replace(os.sep, "/")
    if relative.startswith("..") or os.path.isabs(path):
        return f"referência sai do repositório: {target}"
    exists = relative in files or any(f.startswith(relative.rstrip("/") + "/") for f in files)
    if not exists:
        return f"arquivo inexistente: {target}"
    if anchor and relative.endswith(".md") and not slug_ok(docs.get(relative), anchor):
        return f"anchor inexistente em {relative}: #{anchor}"
    return None


def slug_ok(doc, anchor):
    return doc is not None and unquote(anchor).lower() in doc.slugs


def gate_internal_links(root, files, docs):
    problems, checked = [], 0
    for name, doc in docs.items():
        for number, target in doc.links:
            self_link = SELF_URL.match(target)
            if self_link:  # URL absoluta deste repositório: validada como referência interna determinística
                target = "/" + self_link.group(1) + ("#" + self_link.group(2) if self_link.group(2) else "")
            elif re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
                continue
            if target.startswith("/"):  # Relativo à raiz: resolvido a partir de um arquivo da raiz.
                error = resolve("README.md", target[1:], docs, files) if target[1:] else None
            else:
                error = resolve(name, target, docs, files)
            checked += 1
            if error:
                problems.append(f"{name}:{number}: {error}")
    return result(problems, applicable=bool(docs), na="Sem documentos Markdown", checked=checked)


def external_targets(docs):
    targets = {}
    for name, doc in docs.items():
        for number, target in doc.links:
            if re.match(r"^[a-z][a-z0-9+.-]*://", target, re.I) and not SELF_URL.match(target):
                targets.setdefault(target.split("#")[0], f"{name}:{number}")
    return targets


def destination_error(url, resolver=socket.getaddrinfo):
    """Impede SSRF: somente https na porta 443 para hosts cujos endereços resolvidos são todos globais."""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return "URL inválida"
    if parts.scheme != "https" or not parts.hostname or port not in (None, 443) or parts.username or parts.password:
        return "somente https://host[:443], sem credenciais na URL"
    try:
        addresses = {info[4][0] for info in resolver(parts.hostname, 443, proto=socket.IPPROTO_TCP)}
    except (socket.gaierror, UnicodeError) as error:
        raise OSError(f"DNS: {error}") from error
    if not addresses or not all(ipaddress.ip_address(a.split("%")[0]).is_global for a in addresses):
        return "destino resolve para endereço não público (loopback, privado, link-local ou metadata)"
    return None


class RedirectDenied(urllib.error.URLError):
    pass


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    """Revalida cada redirecionamento contra a mesma política e limita a cadeia."""
    max_redirections = EXTERNAL["max_redirects"]

    def redirect_request(self, request, fp, code, msg, headers, newurl):
        target = urljoin(request.full_url, newurl)
        error = destination_error(target)
        if error:
            raise RedirectDenied(f"redirecionamento bloqueado para {target}: {error}")
        return super().redirect_request(request, fp, code, msg, headers, target)


OPENER = urllib.request.build_opener(SafeRedirect)


def probe(url, timeout=EXTERNAL["timeout_seconds"]):
    """Classifica um link externo: OK, BROKEN (404/410), DENIED (destino proibido) ou UNVERIFIED.

    O corpo da resposta nunca é lido. Resolução e conexão são etapas separadas (DNS rebinding é
    risco residual); por isso a verificação externa roda somente em execuções confiáveis.
    """
    try:
        denied = destination_error(url)
    except OSError as error:
        return "UNVERIFIED", str(error)
    if denied:
        return "DENIED", denied
    headers = {"User-Agent": "ecel-governance-ci"}
    for method in ("HEAD", "GET"):
        try:
            with OPENER.open(urllib.request.Request(url, method=method, headers=headers), timeout=timeout):
                return "OK", None
        except RedirectDenied as error:
            return "DENIED", str(error.reason)
        except urllib.error.HTTPError as error:
            if error.code in (404, 410):
                return "BROKEN", f"HTTP {error.code}"
            if method == "HEAD" and error.code in (403, 405, 501):
                continue
            return "UNVERIFIED", f"HTTP {error.code}"
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            return "UNVERIFIED", str(getattr(error, "reason", error))
    return "UNVERIFIED", "sem resposta conclusiva"


def gate_external_links(docs, prober=probe, clock=time.monotonic):
    targets = external_targets(docs)
    if not targets:
        return {"status": "NOT APPLICABLE", "reason": "Sem links externos"}
    broken, unverified, deadline = [], [], clock() + EXTERNAL["budget_seconds"]
    for index, (url, where) in enumerate(sorted(targets.items())):
        if index >= EXTERNAL["max_links"] or clock() > deadline:
            unverified.append(f"{where}: {url} (limite de links ou de tempo atingido)")
            continue
        status, detail = prober(url)
        if status in ("BROKEN", "DENIED"):
            broken.append(f"{where}: {url} ({detail})")
        elif status == "UNVERIFIED":
            unverified.append(f"{where}: {url} ({detail})")
    # Falhas transitórias não são confundidas com links quebrados: ficam visíveis como UNVERIFIED.
    status = "FAIL" if broken else "UNVERIFIED" if unverified else "PASS"
    return {"status": status, "links": len(targets), "problems": broken, "unverified": unverified}


MERMAID_TYPES = {"sequenceDiagram", "classDiagram", "stateDiagram", "stateDiagram-v2", "erDiagram", "gantt", "pie",
                 "journey", "gitGraph", "mindmap", "timeline", "quadrantChart", "requirementDiagram", "C4Context",
                 "sankey-beta", "xychart-beta", "block-beta", "packet-beta", "architecture-beta", "kanban", "radar-beta"}
NODE = re.compile(r"[A-Za-z0-9_]+")
CLOSERS = {"[": "]", "(": ")", "{": "}", ">": "]"}
# Conexões com rótulo vêm antes das simples: "-." é prefixo de "-. rótulo .->".
EDGE = re.compile(r"\s*(?:--\s+.+?\s+--[->]|==\s+.+?\s+==>|-\.\s+.+?\s+\.->|<?(?:-{2,}[->ox]|-{3,}|={2,}[=>]|-\.+-?>?|~{3,}))"
                  r"(?:\|[^|]*\|)?\s*")
STATEMENT_SKIP = re.compile(r"^\s*(%%.*|end|subgraph\b.*|direction\s+(TB|TD|BT|RL|LR)"
                            r"|(classDef|class|style|linkStyle|click)\s+.*)$")


def parse_node(line, position):
    match = NODE.match(line, position)
    if not match:
        return None
    position = match.end()
    if position < len(line) and line[position] in CLOSERS:
        stack, quote = [], False
        while position < len(line):
            char = line[position]
            if char == '"':
                quote = not quote
            elif not quote and char in "[({" or (not stack and char == ">"):
                stack.append(CLOSERS[char])
            elif not quote and stack and char == stack[-1]:
                stack.pop()
                if not stack:
                    return position + 1
            position += 1
        return None
    return position


def flowchart_errors(lines):
    errors = []
    for offset, line in lines:
        statement = line.strip().rstrip(";")
        if len(statement) > MAX_MERMAID_LINE:  # Limita o custo do parser com entradas não confiáveis.
            errors.append((offset, f"linha com mais de {MAX_MERMAID_LINE} caracteres"))
            continue
        if not statement or STATEMENT_SKIP.match(statement):
            continue
        position, expect_node = 0, True
        while position < len(statement):
            if expect_node:
                end = parse_node(statement, position)
                if end is None:
                    errors.append((offset, f"nó inválido ou forma não fechada: {statement}"))
                    break
                position, expect_node = end, False
                continue
            ampersand = re.compile(r"\s*&\s*").match(statement, position)
            edge = EDGE.match(statement, position)
            if ampersand and ampersand.end() > position:
                position, expect_node = ampersand.end(), True
            elif edge and edge.end() > position:
                position, expect_node = edge.end(), True
            else:
                errors.append((offset, f"conexão inválida: {statement[position:]}"))
                break
        else:
            if expect_node:
                errors.append((offset, f"conexão sem nó de destino: {statement}"))
    return errors


def gate_mermaid(root, files, docs):
    problems, blocked, diagrams = [], [], 0
    for name, doc in docs.items():
        for start, block in doc.mermaid:
            diagrams += 1
            lines = [(start + i + 1, line) for i, line in enumerate(block) if line.strip() and not line.strip().startswith("%%")]
            if not lines:
                problems.append(f"{name}:{start}: diagrama Mermaid vazio")
                continue
            header = lines[0][1].split()
            if header[0] in ("flowchart", "graph"):
                if len(header) > 2 or (len(header) == 2 and header[1] not in {"TB", "TD", "BT", "RL", "LR"}):
                    problems.append(f"{name}:{lines[0][0]}: direção de flowchart inválida")
                problems += [f"{name}:{n}: {message}" for n, message in flowchart_errors(lines[1:])]
            elif header[0] in MERMAID_TYPES:
                blocked.append(f"{name}:{start}: tipo '{header[0]}' sem validador sintático; exige inspeção manual")
            else:
                problems.append(f"{name}:{start}: tipo de diagrama Mermaid desconhecido '{header[0]}'")
    if not diagrams:
        return {"status": "NOT APPLICABLE", "reason": "Sem diagramas Mermaid"}
    item = result(problems, checked=diagrams)
    if blocked and item["status"] == "PASS":
        item.update(status="BLOCKED", reason="; ".join(blocked))
    item["scope"] = "Sintaxe estrutural de flowchart; não substitui a inspeção visual"
    return item


def gate_metadata(root, files, docs):
    problems, checked = [], 0
    if ".github/CODEOWNERS" in files:
        checked += 1
        for number, line in enumerate(read(root, ".github/CODEOWNERS").splitlines(), 1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            pattern, *owners = line.split()
            if not owners:
                problems.append(f".github/CODEOWNERS:{number}: padrão '{pattern}' sem owner")
            for owner in owners:
                if owner != "@" + OWNER:
                    problems.append(f".github/CODEOWNERS:{number}: owner '{owner}' não é o owner real (@{OWNER})")
    allowed = {"markdown", "textarea", "input", "dropdown", "checkboxes"}
    for form in [f for f in files if re.match(r"\.github/ISSUE_TEMPLATE/[^/]+\.ya?ml$", f) and not f.endswith("config.yml")]:
        checked += 1
        text = read(root, form)
        if "\t" in text:
            problems.append(f"{form}: tabulação não é permitida em YAML")
        for key in ("name", "description", "body"):
            if not re.search(rf"^{key}:", text, re.M):
                problems.append(f"{form}: campo obrigatório '{key}' ausente")
        items = re.split(r"^  - ", text.split("\nbody:", 1)[-1], flags=re.M)[1:]
        if not items:
            problems.append(f"{form}: 'body' sem elementos")
        ids = []
        for item in items:
            kind = re.match(r"type:\s*(\S+)", item)
            if not kind or kind.group(1) not in allowed:
                problems.append(f"{form}: elemento com 'type' ausente ou inválido")
                continue
            if kind.group(1) != "markdown" and not re.search(r"^\s+label:\s*\S", item, re.M):
                problems.append(f"{form}: elemento '{kind.group(1)}' sem 'label'")
            ids += re.findall(r"^\s+id:\s*(\S+)", item, re.M)
        for duplicate in sorted({i for i in ids if ids.count(i) > 1}):
            problems.append(f"{form}: id duplicado '{duplicate}'")
    return result(problems, applicable=bool(checked), na="Sem CODEOWNERS ou Issue Forms", checked=checked)


def catalog(doc):
    """Primeira tabela cujo cabeçalho começa com 'ID': {id: {coluna: valor}}, preservando duplicidades."""
    for _, rows in tables(doc) if doc else []:
        header = split_row(rows[0][1])
        if header and header[0] == "ID":
            return [(number, dict(zip(header, split_row(line), strict=False))) for number, line in rows[2:]]
    return None


def link_parts(cell):
    match = re.match(r"^\[([^\]]+)\]\(([^)]+)\)$", cell.strip())
    return (match.group(1), match.group(2)) if match else (cell.strip(), None)


def gate_catalog(root, files, docs):
    readme, program = catalog(docs.get("README.md")), catalog(docs.get("docs/PROGRAM.md"))
    if readme is None and program is None:
        return {"status": "NOT APPLICABLE", "reason": "Sem catálogo de LABs"}
    problems = []
    if readme is None or program is None:
        return result(["o catálogo deve existir no README e em docs/PROGRAM.md"])
    # Estágios válidos derivados do ciclo documentado em docs/PROGRAM.md.
    stages = re.findall(r"^\d+\.\s+\*\*([^*:]+):\*\*", docs["docs/PROGRAM.md"].text, re.M)
    if not stages:
        problems.append("docs/PROGRAM.md: ciclo de evolução de um LAB não encontrado")
    sources, states = {}, {}  # sources[lab][arquivo] = (repositório, estágio); states[lab] = estado no README
    for source, rows in (("README.md", readme), ("docs/PROGRAM.md", program)):
        seen = set()
        for number, row in rows:
            lab, url = link_parts(row.get("ID", ""))
            url = url or link_parts(row.get("Repositório", ""))[1]
            if not re.fullmatch(r"[A-Z]{2,5}-\d{3}", lab):
                problems.append(f"{source}:{number}: identificador de LAB inválido '{lab}'")
                continue
            if lab in seen:
                problems.append(f"{source}:{number}: identificador de LAB duplicado '{lab}'")
            seen.add(lab)
            if not url or not re.fullmatch(rf"https://github\.com/{OWNER}/[A-Za-z0-9._-]+", url):
                problems.append(f"{source}:{number}: {lab} sem referência válida a repositório")
            if source == "docs/PROGRAM.md" and stages and row.get("Estágio") not in stages:
                problems.append(f"{source}:{number}: estágio '{row.get('Estágio')}' fora do ciclo documentado {stages}")
            if source == "README.md":
                states[lab] = row.get("Estado", "")
            sources.setdefault(lab, {})[source] = (url, row.get("Estágio"))
    for lab, found in sources.items():
        if set(found) != {"README.md", "docs/PROGRAM.md"}:
            problems.append(f"{lab}: presente somente em {sorted(found)}")
            continue
        if found["README.md"][0] != found["docs/PROGRAM.md"][0]:
            problems.append(f"{lab}: repositório divergente entre README.md e docs/PROGRAM.md")
        stage = found["docs/PROGRAM.md"][1]
        claim = re.search(r"\b(implementad[oa]|concluíd[oa]|em produção|disponível)\b", states.get(lab, ""), re.I)
        if claim and stages and stage != stages[-1]:
            problems.append(f"README.md: {lab} declarado '{claim.group(1)}' no estágio '{stage}'")
    # Somente IDs válidos (já restritos a [A-Z]) formam o padrão de referências; re.escape por defesa.
    prefixes = sorted({re.escape(lab.split("-")[0]) for lab in sources})
    if prefixes:
        reference = re.compile(rf"\b(?:{'|'.join(prefixes)})-\d{{3}}\b")
        for name, doc in docs.items():
            for number, line in doc.prose:
                for lab in reference.findall(line):
                    if lab not in sources:
                        problems.append(f"{name}:{number}: referência a LAB fora do catálogo '{lab}'")
    return result(problems, checked=len(sources))


DECISION = re.compile(r"\b(?:ADR-\d{3}|ARCH-[A-Z]+)\b")


def gate_governance(root, files, docs):
    problems = [f"documento obrigatório ausente: {p}" for p in REQUIRED if p not in files]
    problems += [f"{p}: documento normativo de outro repositório (Single Source of Truth)"
                 for p in FOREIGN_NORMATIVE if p in files]
    registry = {}
    for _, rows in tables(docs["docs/ARCHITECTURE.md"]) if "docs/ARCHITECTURE.md" in docs else []:
        if split_row(rows[0][1])[0] != "Referência":
            continue
        for number, line in rows[2:]:
            cell = split_row(line)[0]
            match = re.fullmatch(r"(ADR-\d{3}|ARCH-[A-Z]+)( \(proposta\))?", cell)
            if not match:
                problems.append(f"docs/ARCHITECTURE.md:{number}: referência de decisão inválida '{cell}'")
                continue
            if match.group(1) in registry:
                problems.append(f"docs/ARCHITECTURE.md:{number}: decisão duplicada '{match.group(1)}'")
            registry[match.group(1)] = number
    if not registry:
        problems.append("docs/ARCHITECTURE.md: registro de decisões globais ausente")
    for name, doc in docs.items():
        for number, line in doc.prose:
            for decision in DECISION.findall(line):
                if registry and decision not in registry:
                    problems.append(f"{name}:{number}: decisão '{decision}' não registrada em docs/ARCHITECTURE.md")
    # Controles de CI dos Engineering Standards (Security Standards — CI).
    for workflow in [f for f in files if re.match(r"\.github/workflows/[^/]+\.ya?ml$", f)]:
        text = read(root, workflow)
        code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
        if not re.search(r"^permissions:\s*\n\s+contents:\s*read\s*$", code, re.M) or re.search(r":\s*write\b", code):
            problems.append(f"{workflow}: permissões devem ser somente 'contents: read'")
        for forbidden in ("pull_request_target", "id-token", "secrets: inherit", "${{ secrets."):
            if forbidden in code:
                problems.append(f"{workflow}: uso proibido de '{forbidden}'")
        for uses in re.findall(r"uses:\s*(\S+)", code):
            if not uses.startswith("./") and not re.search(r"@[0-9a-f]{40}$", uses):
                problems.append(f"{workflow}: action não fixada por commit SHA: {uses}")
        if "persist-credentials: false" not in code and "actions/checkout" in code:
            problems.append(f"{workflow}: checkout deve usar persist-credentials: false")
    return result(problems, checked=len(registry))


def gate_structure(root, files, docs):
    problems = []
    for path in files:
        if (root / path).is_symlink():
            problems.append(f"{path}: symlink não é permitido")
            continue
        if (root / path).stat().st_size > MAX_TEXT_BYTES:
            problems.append(f"{path}: arquivo maior que {MAX_TEXT_BYTES} bytes")
        parts = PurePosixPath(path).parts
        for part in parts[:-1]:
            if part in FORBIDDEN_PARTS:
                problems.append(f"{path}: {FORBIDDEN_PARTS[part]}")
                break
        else:
            for pattern, reason in FORBIDDEN_NAMES:
                if re.fullmatch(pattern, parts[-1]):
                    problems.append(f"{path}: {reason}")
                    break
    return result(problems, checked=len(files))


def secrets_deferred(environment=None, exception=None, today=None):
    """Valida registro e validade temporal em UTC da exceção ECEL-FND-013; ausente, inválida, expirada (> valid_until UTC) ou com credencial cloud bloqueia."""
    if not isinstance(exception, dict):
        raise ValueError("Registro de exceção G07 ausente ou inválido")
    for field in ("finding", "approved_on", "valid_until", "reason"):
        if not isinstance(exception.get(field), str) or not exception[field].strip():
            raise ValueError(f"Campo obrigatório ausente ou inválido na exceção G07: {field}")
    try:
        approved = date.fromisoformat(exception["approved_on"])
        valid_until = date.fromisoformat(exception["valid_until"])
    except ValueError as error:
        raise ValueError(f"Data inválida no registro da exceção G07: {error}") from error
    if approved > valid_until:
        raise ValueError("Registro da exceção G07 com approved_on posterior a valid_until")
    current = today or datetime.now(UTC).date()
    if current > valid_until:
        raise ValueError(f"Exceção {exception['finding']} expirou em {exception['valid_until']}; "
                         "renovação automática é proibida")
    env = os.environ if environment is None else environment
    if any(env.get(name) for name in CLOUD_CREDENTIALS):
        raise ValueError("Exceção ECEL-FND-013 cobre apenas execuções sem credenciais cloud")
    return {"status": "DEFERRED", "reason": exception["reason"], "finding": exception["finding"],
            "valid_until": exception["valid_until"]}


def gate_secrets(root, files, docs):
    """Controle compensatório (sem binário externo); o scanner completo permanece DEFERRED dentro da validade."""
    problems, scanned = [], 0
    for path in files:
        if not readable(root, path):
            continue  # Symlinks e arquivos grandes são reprovados pelo G08.
        scanned += 1
        for number, line in enumerate(read(root, path).splitlines(), 1):
            if SUPPRESSION_MARKER in line:
                problems.append(f"{path}:{number}: supressão inline '{SUPPRESSION_MARKER}' proibida")
            for rule, pattern in SECRET_PATTERNS.items():
                if re.search(pattern, line):
                    problems.append(f"{path}:{number}: {rule} (valor omitido)")
    if problems:  # Falhas reais nunca ficam escondidas pelo DEFERRED.
        return {"status": "FAIL", "problems": problems, "checked": scanned, "scope": "controle compensatório"}
    deferred = secrets_deferred(os.environ, SECRETS_EXCEPTION)
    return {**deferred, "checked": scanned,
            "compensating": {"status": "PASS", "rules": sorted(SECRET_PATTERNS) + ["inline-suppression"]}}


def result(problems, applicable=True, na="", **extra):
    if not applicable:
        return {"status": "NOT APPLICABLE", "reason": na}
    return {"status": "FAIL" if problems else "PASS", "problems": problems, **extra}


GATES = [
    ("G01", "Markdown Validation", gate_markdown),
    ("G02", "Internal Link Validation", gate_internal_links),
    ("G03", "Mermaid Validation", gate_mermaid),
    ("G04", "Metadata Validation", gate_metadata),
    ("G05", "LAB Catalog Validation", gate_catalog),
    ("G06", "Governance Validation", gate_governance),
    ("G07", "Secret Scanning", gate_secrets),
    ("G08", "Repository Structure Validation", gate_structure),
]


def validate(root):
    try:
        files = publishable(root)
        docs = documents(root, files)
    except (OSError, subprocess.SubprocessError, UnicodeDecodeError) as error:
        return [{"id": "G00", "gate": "Repository input", "status": "BLOCKED", "reason": str(error)}]
    results = []
    for gate_id, title, gate in GATES:
        try:
            item = gate(root, files, docs)
        except (OSError, ValueError, KeyError, subprocess.SubprocessError, json.JSONDecodeError) as error:
            item = {"status": "BLOCKED", "reason": str(error)}
        results.append({"id": gate_id, "gate": title, **item})
    return results


def validate_external(root, prober=probe):
    """Verificação separada e com rede: somente para execuções confiáveis (nunca em Pull Requests)."""
    docs = documents(root, publishable(root))
    return [{"id": "G02-EXT", "gate": "External Link Check", **gate_external_links(docs, prober)}]


def exit_code(results):
    statuses = {r["status"] for r in results}
    return 1 if "FAIL" in statuses else 3 if "BLOCKED" in statuses else 0


def report(results, stream=sys.stdout):
    for item in results:
        print(f"{item['id']:8} {item['status']:15} {item['gate']}", file=stream)
        for problem in item.get("problems", []):
            print(f"           ✗ {problem}", file=stream)
        for warning in item.get("unverified", []):
            print(f"           ? {warning}", file=stream)
        if item.get("reason"):
            print(f"           · {item['reason']}", file=stream)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as output:
            output.write("## Documentation & Governance CI\n\n| Gate | Status | Detalhes |\n| --- | --- | --- |\n")
            for item in results:
                details = len(item.get("problems", [])) or item.get("reason", "")
                output.write(f"| {item['id']} {item['gate']} | {item['status']} | {details} |\n")
            if any(r["id"] == "G07" for r in results):
                output.write(f"\n{conformance(results)}\n")


def conformance(results):
    deferred = [r["id"] for r in results if r["status"] == "DEFERRED"]
    if deferred:
        return f"Conformidade integral: PARCIAL ({', '.join(deferred)} DEFERRED; ver ECEL-FND-013)"
    return "Conformidade integral: sem gates adiados"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=ROOT, help="Raiz do repositório (padrão: este repositório)")
    parser.add_argument("--external-links", action="store_true",
                        help="Executa somente a verificação de links externos (rede; somente em execuções confiáveis)")
    parser.add_argument("--json", type=Path, help="Grava os resultados em JSON")
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        results = validate_external(root) if args.external_links else validate(root)
    except (OSError, subprocess.SubprocessError) as error:
        results = [{"id": "G00", "gate": "Repository input", "status": "BLOCKED", "reason": str(error)}]
    report(results)
    if not args.external_links:  # A conformidade integral só faz sentido para o conjunto G01–G08.
        print(conformance(results))
    if args.json:
        args.json.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")
    code = exit_code(results)
    print(f"Resultado dos gates executados: {({0: 'PASS', 1: 'FAIL', 3: 'BLOCKED'})[code]}")
    return code


if __name__ == "__main__":
    sys.exit(main())
