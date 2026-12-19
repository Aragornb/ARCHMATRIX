#!/usr/bin/env python3
"""
Automated ARCHMATRIX Catalog Organizer (Architect + Neo + Keymaster).

Discovers user Skills and Agents (from explicit folders, Multi-IDE directories,
or loose orphan directories inside plugins/ and agents/), audits them with Neo
secret checks, classifies them into thematic context & task-correlation sections
(objectives, areas of expertise, or general disciplines), materializes compliant
manifest.json / _section.json / SECTION_CONTEXT.md files, and rebuilds
_registry.json indexes.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from validate_matrix import FORBIDDEN_FILENAMES, FORBIDDEN_SUFFIXES, SECRET_PATTERN  # noqa: E402

DEFAULT_ROOT = SCRIPT_DIR.parent
IGNORED_DIR_NAMES = {
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "archmatrix-governance",
    "matrix-governance",
}
SCRIPT_SUFFIXES = {".py", ".sh", ".ps1", ".js", ".ts", ".rb"}
STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "your", "into", "when",
    "use", "used", "using", "are", "was", "were", "will", "can", "all", "any",
    "para", "com", "que", "uma", "uns", "umas", "por", "dos", "das", "nos",
    "nas", "como", "mais", "sem", "sob", "sobre", "entre", "antes", "depois",
    "sua", "seu", "suas", "seus", "skill", "agent", "agente", "task", "tasks",
    "tarefa", "tarefas", "helper", "tool", "tools", "file", "files", "data",
}


@dataclass(frozen=True)
class SectionRule:
    section_id: str
    domain_controller: str
    title: str
    process_family: str
    thematic_scope: str
    correlated_knowledge_topics: tuple[str, ...]
    keywords: tuple[str, ...]
    is_custom: bool = False


VALID_CONTROLLERS = (
    "niobe",
    "cypher",
    "merovingian",
    "brown",
    "jones",
    "jackson",
    "johnson",
    "thompson",
)

DEFAULT_TAXONOMY: tuple[SectionRule, ...] = (
    # --- Niobe (Data, Analytics, BI, Governance & Documentation) ---
    SectionRule(
        section_id="data-analytics-and-bi",
        domain_controller="niobe",
        title="Dados, Analytics e Business Intelligence",
        process_family="data-analytics-and-bi",
        thematic_scope="Skills e agentes para engenharia analítica, SQL, BigQuery, BI, métricas, qualidade de datasets e pipelines de dados.",
        correlated_knowledge_topics=("analytics", "sql", "bigquery", "metrics", "etl", "data-quality"),
        keywords=(
            "data", "analytics", "sql", "bigquery", "bi", "metrics", "etl", "dataset",
            "statistics", "dashboard", "data-quality", "warehouse", "pandas", "bigframes",
            "dataform", "dbt", "looker", "lakehouse", "spark", "autocleaning", "dados",
            "csv", "tsv", "excel", "xlsx", "spreadsheet", "planilha", "forecast",
            "forecasting", "time-series", "previsao", "analyst", "profiling", "cleaning",
            "deduplication", "vendas",
        ),
    ),
    SectionRule(
        section_id="documentation-governance-and-compliance",
        domain_controller="niobe",
        title="Documentação Técnica, Governança e Conformidade",
        process_family="documentation-governance-and-compliance",
        thematic_scope="Skills e agentes voltados a especificação técnica, normas, auditoria documental, políticas e compliance.",
        correlated_knowledge_topics=("documentation", "governance", "compliance", "standards", "audit", "policy"),
        keywords=(
            "documentation", "governance", "compliance", "policy", "audit",
            "technical-writing", "standards", "legal", "contract", "report",
            "specification", "dartdoc", "readme", "changelog", "normas", "documentacao",
            "markdown", "docs", "manual", "guide", "writer", "api-docs",
        ),
    ),
    # --- Jackson (General Sciences & Scientific Development) ---
    SectionRule(
        section_id="scientific-research-and-literature",
        domain_controller="jackson",
        title="Pesquisa Científica e Ciências Gerais",
        process_family="scientific-research-and-literature",
        thematic_scope="Skills e agentes para ciências gerais (física, química, biologia), método científico, busca bibliográfica, curadoria de artigos e citações.",
        correlated_knowledge_topics=("science", "research", "literature", "citations", "curation", "academic"),
        keywords=(
            "scientific", "science", "ciencias", "physics", "fisica", "research",
            "literature", "paper", "papers", "arxiv", "pubmed", "biorxiv",
            "europepmc", "openalex", "citation", "citations", "academic", "study",
            "curation", "dataset-curator", "preprint", "bibliografia", "cientifica",
            "experiment", "hypothesis", "laboratory",
        ),
    ),
    SectionRule(
        section_id="bioinformatics-chemistry-and-life-sciences",
        domain_controller="jackson",
        title="Bioinformática, Química e Ciências da Vida",
        process_family="bioinformatics-chemistry-and-life-sciences",
        thematic_scope="Skills e agentes especializados em química computacional, genômica, biologia estrutural, proteínas e farmacologia.",
        correlated_knowledge_topics=("cheminformatics", "genomics", "proteins", "molecular", "biology", "pharma"),
        keywords=(
            "chemistry", "cheminformatics", "rdkit", "pubchem", "chembl", "genomics",
            "protein", "proteins", "uniprot", "pdb", "clinvar", "ensembl", "gtex",
            "biology", "medical", "fda", "pharma", "alphafold", "molecule", "variant",
            "cofolding", "docking", "jaspar", "encode", "dbsnp", "openfda", "opentargets",
        ),
    ),
    # --- Thompson (3D, CAD, BIM, Engineering, Architecture, Urbanism & Interiors) ---
    SectionRule(
        section_id="engineering-architecture-and-bim",
        domain_controller="thompson",
        title="3D, CAD, BIM, Engenharias, Arquitetura, Urbanismo e Interiores",
        process_family="engineering-architecture-and-bim",
        thematic_scope="Skills e agentes para modelagem 3D, CAD, Metodologia BIM, projetos de engenharia (civil, mecânica, segurança, elétrica, hidráulica), arquitetura, urbanismo e design de interiores.",
        correlated_knowledge_topics=("3d", "cad", "bim", "engineering", "architecture", "interiors"),
        keywords=(
            "3d", "cad", "bim", "sketchup", "revit", "autocad", "ifc", "engineering",
            "architecture", "arquitetura", "urbanismo", "urbanism", "interior-design",
            "design-de-interiores", "structural", "civil", "mecanica", "mechanical",
            "eletrica", "electrical", "hidraulica", "hydraulic", "seguranca-do-trabalho",
            "prevencao-incendio", "takeoff", "abnt", "nbr", "norma", "blueprint",
            "parametric", "ruby-api", "wall", "slab", "schedule",
        ),
    ),
    # --- Brown (Advertising, Marketing, Journalism & Propaganda) ---
    SectionRule(
        section_id="marketing-advertising-and-journalism",
        domain_controller="brown",
        title="Publicidade, Marketing, Jornalismo e Propaganda",
        process_family="marketing-advertising-and-journalism",
        thematic_scope="Skills e agentes para publicidade, marketing digital, SEO/SEM, jornalismo, assessoria de imprensa, copywriting e propaganda.",
        correlated_knowledge_topics=("marketing", "advertising", "journalism", "propaganda", "copywriting", "seo"),
        keywords=(
            "marketing", "publicidade", "propaganda", "jornalismo", "advertising",
            "journalism", "copywriting", "seo", "sem", "ads", "campaign", "campanha",
            "press-release", "editorial", "social-media", "comunicacao", "midia-paga",
            "branding-campanha", "headline", "reportagem",
        ),
    ),
    # --- Jones (Finance, Economics & Accounting) ---
    SectionRule(
        section_id="finance-economics-and-accounting",
        domain_controller="jones",
        title="Finanças, Economia e Contabilidade",
        process_family="finance-economics-and-accounting",
        thematic_scope="Skills e agentes para análise financeira, economia, contabilidade, demonstrativos (DRE/balanço), valuation, orçamento e tributação.",
        correlated_knowledge_topics=("finance", "economics", "accounting", "valuation", "budget", "tax"),
        keywords=(
            "finance", "financeiro", "financas", "economics", "economia", "accounting",
            "contabilidade", "dre", "balanco", "valuation", "fluxo-de-caixa", "budget",
            "orcamento", "fiscal", "tributario", "invoice", "investment", "investimento",
            "cashflow", "tax", "balance-sheet",
        ),
    ),
    # --- Johnson (Process Management & KPIs) ---
    SectionRule(
        section_id="process-management-and-kpis",
        domain_controller="johnson",
        title="Gestão de Processos e Acompanhamento de Indicadores",
        process_family="process-management-and-kpis",
        thematic_scope="Skills e agentes para gestão de processos (BPM/BPMN, Lean, Six Sigma), operações e acompanhamento de indicadores (KPIs, OKRs, SLAs).",
        correlated_knowledge_topics=("bpm", "processes", "kpis", "okrs", "sla", "operations"),
        keywords=(
            "bpm", "bpmn", "process-management", "gestao-de-processos", "processos",
            "kpi", "kpis", "okr", "okrs", "sla", "lean", "six-sigma", "operations",
            "operacoes", "indicadores", "metas", "productivity", "produtividade",
            "project-management", "crm", "workflow-ops", "calendar", "email",
        ),
    ),
    # --- Cypher (Software, Web/Mobile, AI/LLM, Cloud/Infra, QA, Security) ---
    SectionRule(
        section_id="software-engineering-and-architecture",
        domain_controller="cypher",
        title="Engenharia e Arquitetura de Software",
        process_family="software-engineering-and-architecture",
        thematic_scope="Skills e agentes para design de sistemas, backend, APIs, refatoração, SDKs e código limpo.",
        correlated_knowledge_topics=("software", "architecture", "api", "backend", "refactoring", "clean-code"),
        keywords=(
            "software", "code", "refactor", "refactoring", "architecture", "backend",
            "api", "python", "typescript", "javascript", "ruby", "dart", "rust",
            "golang", "clean-code", "sdk", "library", "ffigen", "cli", "package",
            "code-review", "review", "lint", "linter", "typing",
        ),
    ),
    SectionRule(
        section_id="frontend-web-and-mobile-apps",
        domain_controller="cypher",
        title="Aplicações Web Frontend e Mobile",
        process_family="frontend-web-and-mobile-apps",
        thematic_scope="Skills e agentes para React, Next.js, Flutter, iOS/Android, responsividade, performance web e acessibilidade técnica.",
        correlated_knowledge_topics=("frontend", "web", "mobile", "flutter", "react", "accessibility"),
        keywords=(
            "frontend", "web", "react", "nextjs", "vue", "css", "html", "flutter",
            "ios", "xcode", "android", "mobile", "responsive", "accessibility", "a11y",
            "browser", "devtools", "lcp", "cwv", "core-web-vitals", "widget", "routing",
        ),
    ),
    SectionRule(
        section_id="ai-agents-and-llm-engineering",
        domain_controller="cypher",
        title="Agentes de IA, MCP e Engenharia de LLMs",
        process_family="ai-agents-and-llm-engineering",
        thematic_scope="Skills e agentes para orquestração agêntica, servidores MCP, AI SDKs, workflows duráveis, prompts e automação com LLMs.",
        correlated_knowledge_topics=("agents", "llm", "mcp", "ai-sdk", "workflows", "orchestration"),
        keywords=(
            "agent", "agents", "llm", "ai-sdk", "mcp", "prompt", "workflow", "workflows",
            "multi-agent", "swarm", "rag", "embedding", "model", "gemini", "claude",
            "openai", "automation", "orchestration", "chatbot", "subagent", "evals",
        ),
    ),
    SectionRule(
        section_id="cloud-devops-and-infrastructure",
        domain_controller="cypher",
        title="Cloud, DevOps, Bancos de Dados e Infraestrutura",
        process_family="cloud-devops-and-infrastructure",
        thematic_scope="Skills e agentes para deploy, CI/CD, containers, cloud (Vercel/Firebase/GCP/AWS), bancos de dados e SRE.",
        correlated_knowledge_topics=("cloud", "devops", "deploy", "ci-cd", "databases", "infrastructure"),
        keywords=(
            "cloud", "devops", "deploy", "deployment", "ci", "cd", "docker",
            "kubernetes", "vercel", "firebase", "gcp", "aws", "sre", "observability",
            "database", "mongodb", "postgres", "firestore", "storage", "cache",
            "queue", "domain", "dns", "cdn", "sandbox", "env-vars", "infra",
        ),
    ),
    SectionRule(
        section_id="testing-qa-and-debugging",
        domain_controller="cypher",
        title="Testes Automatizados, QA e Depuração",
        process_family="testing-qa-and-debugging",
        thematic_scope="Skills e agentes para testes unitários, integração, E2E, cobertura, mocks, RCA e depuração de erros.",
        correlated_knowledge_topics=("testing", "qa", "debugging", "coverage", "e2e", "rca"),
        keywords=(
            "test", "tests", "testing", "qa", "sdet", "unit-test", "integration-test",
            "e2e", "coverage", "mock", "mockito", "debug", "debugging", "bug", "rca",
            "troubleshoot", "troubleshooting", "memory-leak", "profiler", "verification",
        ),
    ),
    SectionRule(
        section_id="security-and-code-audit",
        domain_controller="cypher",
        title="Segurança, Regras de Acesso e Auditoria",
        process_family="security-and-code-audit",
        thematic_scope="Skills e agentes para revisão de segurança OWASP, autenticação, firewall, regras de acesso, auditoria e contenção.",
        correlated_knowledge_topics=("security", "owasp", "auth", "firewall", "audit", "guardrails"),
        keywords=(
            "security", "owasp", "vulnerability", "auth", "oauth", "firewall", "waf",
            "secret", "secrets", "pentest", "sandbox", "encryption", "rules",
            "skill-inspector", "guardrail", "guardrails", "quarantine", "rbac", "seguranca",
        ),
    ),
    # --- Merovingian (Design, UI/UX Craft, Presentations & Media) ---
    SectionRule(
        section_id="ui-ux-and-visual-design",
        domain_controller="merovingian",
        title="Design Visual, UI/UX Craft e Identidade",
        process_family="ui-ux-and-visual-design",
        thematic_scope="Skills e agentes para direção visual, UI/UX craft, tipografia, brand kits, Figma, Canva e design systems.",
        correlated_knowledge_topics=("design", "ui-ux", "typography", "branding", "visual-craft", "figma"),
        keywords=(
            "design", "ui", "ux", "visual", "typography", "layout", "brand", "color",
            "figma", "canva", "aesthetics", "graphic", "icon", "illustration",
            "creative-direction", "palette", "wireframe", "ui-ux",
        ),
    ),
    SectionRule(
        section_id="presentations-content-and-media",
        domain_controller="merovingian",
        title="Apresentações, Narrativa e Mídia Criativa",
        process_family="presentations-content-and-media",
        thematic_scope="Skills e agentes para criação de decks, Google Slides, storytelling, imagem, vídeo e áudio.",
        correlated_knowledge_topics=("presentations", "storytelling", "media", "video", "slides", "creative"),
        keywords=(
            "slides", "gslides", "presentation", "presentations", "deck", "storytelling",
            "image-generation", "video", "audio", "music", "media", "creative",
            "podcast", "apresentacao",
        ),
    ),
)


@dataclass
class CandidateEntity:
    entity_type: str  # "plugin" | "agent"
    source_path: Path
    doc_path: Path
    source_label: str
    alias: str
    raw_doc: str
    frontmatter: dict[str, Any]
    body: str
    is_orphan_in_repo: bool = False
    original_folder: Path | None = None


@dataclass
class SectionMeta:
    section_id: str
    title: str
    entity_type: str
    domain_controller: str
    process_family: str
    thematic_scope: str
    correlated_knowledge_topics: list[str] = field(default_factory=list)


def to_kebab_case(raw: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", raw.strip().lower()).strip("-")
    cleaned = re.sub(r"-{2,}", "-", cleaned)
    return cleaned or "unnamed-entity"


def tokenize_text(raw: str) -> list[str]:
    tokens: list[str] = []
    for tok in re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", raw.lower()):
        tokens.append(tok)
        if "-" in tok:
            for part in tok.split("-"):
                if len(part) >= 2:
                    tokens.append(part)
    return tokens


def parse_scalar(value: str) -> Any:
    val = value.strip()
    if not val:
        return ""
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        return val[1:-1]
    if val.startswith("[") and val.endswith("]"):
        inner = val[1:-1].strip()
        if not inner:
            return []
        return [parse_scalar(part) for part in inner.split(",") if part.strip()]
    low = val.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    return val


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text

    end_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, text

    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :]).lstrip("\n")
    data: dict[str, Any] = {}
    current_key: str | None = None
    multiline_mode: str | None = None
    buffer: list[str] = []

    def flush_buffer() -> None:
        nonlocal current_key, multiline_mode, buffer
        if current_key is not None and multiline_mode is not None:
            joined = " ".join(part.strip() for part in buffer if part.strip())
            data[current_key] = joined
        multiline_mode = None
        buffer = []

    for raw_line in fm_lines:
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            if multiline_mode is not None:
                buffer.append("")
            continue

        if multiline_mode is not None and (raw_line.startswith(" ") or raw_line.startswith("\t")):
            buffer.append(raw_line.strip())
            continue

        if multiline_mode is not None:
            flush_buffer()

        list_match = re.match(r"^\s+-\s+(.+)$", raw_line)
        if list_match and current_key is not None:
            existing = data.get(current_key)
            if not isinstance(existing, list):
                existing = []
                data[current_key] = existing
            existing.append(parse_scalar(list_match.group(1)))
            continue

        kv_match = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", raw_line)
        if kv_match:
            key = kv_match.group(1).strip().lower()
            val = kv_match.group(2).strip()
            current_key = key
            if val in (">", "|", ">-", "|-"):
                multiline_mode = val
                buffer = []
            elif val == "":
                data[key] = []
            else:
                data[key] = parse_scalar(val)

    if multiline_mode is not None:
        flush_buffer()

    return data, body


def scan_candidate_for_secrets(cand: CandidateEntity) -> str | None:
    files_to_check: list[Path] = []
    if cand.source_path.is_file():
        files_to_check.append(cand.source_path)
    elif cand.source_path.is_dir():
        for p in cand.source_path.rglob("*"):
            if p.is_symlink() or not p.is_file():
                continue
            if any(part in IGNORED_DIR_NAMES for part in p.parts):
                continue
            files_to_check.append(p)

    for fp in files_to_check:
        name = fp.name
        if (
            name in FORBIDDEN_FILENAMES
            or (name.startswith(".env.") and name != ".env.example")
            or fp.suffix.lower() in FORBIDDEN_SUFFIXES
        ):
            return f"forbidden_file:{name}"
        try:
            content = fp.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        match = SECRET_PATTERN.search(content)
        if match:
            return f"secret_pattern:{match.group(0)[:8]}..."
    return None



def _validate_path_safe(path: Path, allowed_root: Path) -> bool:
    """Return True if *path* resolves within *allowed_root*."""
    resolved = Path(os.path.realpath(path))
    try:
        resolved.relative_to(allowed_root)
        return True
    except ValueError:
        return False


def load_custom_rules(rules_path: Path | None, allowed_root: Path) -> tuple[SectionRule, ...]:
    if rules_path is None:
        return ()
    # Resolve against cwd so relative CLI paths work, then check containment.
    resolved = Path(os.path.realpath(rules_path))
    if not _validate_path_safe(resolved, allowed_root):
        raise ValueError(
            f"Path traversal blocked: {rules_path} is outside the allowed root {allowed_root}"
        )
    raw = json.loads(resolved.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError(f"Custom rules file must contain a JSON list: {rules_path}")
    custom: list[SectionRule] = []
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        sid = to_kebab_case(str(entry.get("section_id") or ""))
        ctrl = str(entry.get("domain_controller") or "cypher").lower()
        if ctrl not in VALID_CONTROLLERS:
            ctrl = "cypher"
        kws = tuple(str(k).lower() for k in entry.get("keywords", []) if str(k).strip())
        topics = tuple(to_kebab_case(str(t)) for t in entry.get("correlated_knowledge_topics", []) if str(t).strip())
        custom.append(
            SectionRule(
                section_id=sid,
                domain_controller=ctrl,
                title=str(entry.get("title") or sid.replace("-", " ").title()),
                process_family=to_kebab_case(str(entry.get("process_family") or sid)),
                thematic_scope=str(entry.get("thematic_scope") or f"Seção customizada para {sid}."),
                correlated_knowledge_topics=topics or (sid,),
                keywords=kws or (sid,),
                is_custom=True,
            )
        )
    return tuple(custom)


def load_existing_sections(
    group_dir: Path,
    entity_type: str,
    include_examples: bool,
) -> dict[str, SectionMeta]:
    sections: dict[str, SectionMeta] = {}
    if not group_dir.is_dir():
        return sections
    for d in sorted(group_dir.iterdir()):
        if not d.is_dir() or d.is_symlink():
            continue
        if not include_examples and d.name.startswith("example-"):
            continue
        sec_file = d / "_section.json"
        if not sec_file.is_file():
            continue
        try:
            data = json.loads(sec_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        sid = str(data.get("section_id") or d.name)
        ctrl = str(data.get("domain_controller") or "cypher")
        if ctrl not in VALID_CONTROLLERS:
            ctrl = "cypher"
        sections[sid] = SectionMeta(
            section_id=sid,
            title=str(data.get("title") or sid.replace("-", " ").title()),
            entity_type=entity_type,
            domain_controller=ctrl,
            process_family=str(data.get("process_family") or sid),
            thematic_scope=str(data.get("thematic_scope") or ""),
            correlated_knowledge_topics=[
                str(t) for t in data.get("correlated_knowledge_topics", []) if str(t).strip()
            ],
        )
    return sections


def extract_candidate_signals(cand: CandidateEntity) -> tuple[set[str], set[str], list[str]]:
    fm = cand.frontmatter
    high_parts = [
        cand.alias.replace("-", " "),
        str(fm.get("name") or ""),
        str(fm.get("category") or ""),
        " ".join(str(t) for t in (fm.get("tags") if isinstance(fm.get("tags"), list) else [fm.get("tags") or ""])),
    ]
    med_parts = [
        str(fm.get("description") or ""),
        cand.body[:1500],
    ]
    high_tokens = set(tokenize_text(" ".join(high_parts)))
    med_tokens = set(tokenize_text(" ".join(med_parts)))
    ordered_topics = [
        tok
        for tok in tokenize_text(" ".join(high_parts + [str(fm.get("description") or "")]))
        if len(tok) >= 3 and tok not in STOPWORDS
    ]
    return high_tokens, med_tokens, ordered_topics


def score_keywords(
    keywords: tuple[str, ...] | list[str],
    high_tokens: set[str],
    med_tokens: set[str],
    raw_text_lower: str,
) -> float:
    score = 0.0
    for kw in keywords:
        kl = kw.lower().strip()
        if not kl:
            continue
        if kl in high_tokens:
            score += 3.0
        elif kl in med_tokens:
            score += 1.5
        elif "-" in kl and kl in raw_text_lower:
            score += 2.0
    return score


def infer_controller_fallback(high_tokens: set[str], med_tokens: set[str]) -> str:
    all_toks = high_tokens | med_tokens
    scores = {
        "thompson": len(all_toks & {"3d", "cad", "bim", "sketchup", "revit", "autocad", "civil", "mecanica", "eletrica", "hidraulica", "arquitetura", "urbanismo"}),
        "brown": len(all_toks & {"marketing", "publicidade", "propaganda", "jornalismo", "advertising", "journalism", "seo", "copywriting", "campanha"}),
        "jones": len(all_toks & {"finance", "financeiro", "financas", "economia", "economics", "accounting", "contabilidade", "dre", "balanco", "valuation", "orcamento"}),
        "jackson": len(all_toks & {"science", "scientific", "ciencia", "ciencias", "physics", "fisica", "chemistry", "biology", "research", "paper", "arxiv", "pubmed"}),
        "johnson": len(all_toks & {"bpm", "bpmn", "kpi", "kpis", "okr", "okrs", "sla", "lean", "processos", "indicadores"}),
        "niobe": len(all_toks & {"data", "sql", "analytics", "audit", "abnt", "report", "metric", "metrics", "dados", "bigquery"}),
        "merovingian": len(all_toks & {"design", "ui", "ux", "visual", "brand", "typography", "color", "slides", "video", "audio", "creative", "storytelling", "layout", "figma", "canva"}),
    }
    best_ctrl, best_score = max(scores.items(), key=lambda kv: kv[1])
    return best_ctrl if best_score > 0 else "cypher"


def classify_candidate(
    cand: CandidateEntity,
    existing_sections: dict[str, SectionMeta],
    custom_rules: tuple[SectionRule, ...],
) -> SectionMeta:
    high_tokens, med_tokens, ordered_topics = extract_candidate_signals(cand)
    raw_text_lower = f"{cand.alias} {cand.frontmatter.get('description', '')} {cand.body[:1500]}".lower()

    # 1. Custom user rules take highest priority
    if custom_rules:
        best_custom: tuple[float, SectionRule] | None = None
        for rule in custom_rules:
            sc = score_keywords(rule.keywords, high_tokens, med_tokens, raw_text_lower)
            if best_custom is None or sc > best_custom[0]:
                best_custom = (sc, rule)
        if best_custom and best_custom[0] >= 2.0:
            r = best_custom[1]
            return SectionMeta(
                section_id=r.section_id,
                title=r.title,
                entity_type=cand.entity_type,
                domain_controller=r.domain_controller,
                process_family=r.process_family,
                thematic_scope=r.thematic_scope,
                correlated_knowledge_topics=list(r.correlated_knowledge_topics),
            )

    # 2. Reuse existing non-example section if strong thematic overlap
    best_existing: tuple[float, SectionMeta] | None = None
    for sec in existing_sections.values():
        sec_kws = list(
            set(tokenize_text(f"{sec.section_id} {sec.title} {sec.process_family} {sec.thematic_scope}"))
            - STOPWORDS
        ) + [t.lower() for t in sec.correlated_knowledge_topics]
        sc = score_keywords(sec_kws, high_tokens, med_tokens, raw_text_lower)
        if best_existing is None or sc > best_existing[0]:
            best_existing = (sc, sec)
    if best_existing and best_existing[0] >= 3.0:
        return best_existing[1]

    # 3. Match built-in multi-discipline taxonomy
    best_rule: tuple[float, SectionRule] | None = None
    for rule in DEFAULT_TAXONOMY:
        sc = score_keywords(rule.keywords, high_tokens, med_tokens, raw_text_lower)
        if best_rule is None or sc > best_rule[0]:
            best_rule = (sc, rule)
    if best_rule and best_rule[0] >= 2.0:
        r = best_rule[1]
        return SectionMeta(
            section_id=r.section_id,
            title=r.title,
            entity_type=cand.entity_type,
            domain_controller=r.domain_controller,
            process_family=r.process_family,
            thematic_scope=r.thematic_scope,
            correlated_knowledge_topics=list(r.correlated_knowledge_topics),
        )

    # 4. Dynamic fallback section (never leaves orphan entities)
    ctrl = infer_controller_fallback(high_tokens, med_tokens)
    raw_cat = str(cand.frontmatter.get("category") or "").strip()
    if raw_cat:
        slug = to_kebab_case(raw_cat)
    elif ordered_topics:
        slug = to_kebab_case(f"general-{ordered_topics[0]}")
    else:
        slug = "general-operations"

    if slug in existing_sections:
        return existing_sections[slug]

    topics = list(dict.fromkeys(ordered_topics[:5])) or [slug]
    return SectionMeta(
        section_id=slug,
        title=slug.replace("-", " ").title(),
        entity_type=cand.entity_type,
        domain_controller=ctrl,
        process_family=slug,
        thematic_scope=f"Seção dinâmica gerada por correlação temática para entidades de {slug.replace('-', ' ')}.",
        correlated_knowledge_topics=topics,
    )


def infer_tools_and_clearance(cand: CandidateEntity) -> tuple[list[str], str]:
    fm_tools = cand.frontmatter.get("allowed_tools") or cand.frontmatter.get("tools")
    allowed: list[str] = []
    if isinstance(fm_tools, list):
        allowed = [str(t).strip() for t in fm_tools if str(t).strip()]
    elif isinstance(fm_tools, str) and fm_tools.strip():
        allowed = [t.strip() for t in fm_tools.split(",") if t.strip()]

    if not allowed:
        text_low = cand.raw_doc.lower()
        allowed = ["read_file"]
        if any(w in text_low for w in ("write_file", "edit_file", "write", "create file", "edit")):
            allowed.extend(["write_file", "edit_file"])
        has_scripts = cand.source_path.is_dir() and any(
            p.suffix.lower() in SCRIPT_SUFFIXES for p in cand.source_path.rglob("*") if p.is_file()
        )
        if has_scripts or any(w in text_low for w in ("run_command", "bash", "powershell", "cli", "curl", "execute")):
            allowed.append("run_command")

    # Deduplicate preserving order
    allowed = list(dict.fromkeys(allowed))
    low_tools = {t.lower() for t in allowed}
    if any(t in low_tools for t in ("run_command", "bash", "shell", "execute", "mcp")) or any(
        t.startswith("mcp") for t in low_tools
    ):
        clearance = "level-3"
    elif any(t in low_tools for t in ("write_file", "edit_file", "write_to_file", "replace_file_content")):
        clearance = "level-2"
    else:
        clearance = "level-1"
    return allowed, clearance


def extract_triggers(cand: CandidateEntity) -> list[str]:
    fm = cand.frontmatter
    raw_pieces = [
        cand.alias.replace("-", " "),
        str(fm.get("category") or ""),
        " ".join(str(t) for t in (fm.get("tags") if isinstance(fm.get("tags"), list) else [fm.get("tags") or ""])),
        str(fm.get("description") or ""),
    ]
    tokens: list[str] = []
    for tok in tokenize_text(" ".join(raw_pieces)):
        if len(tok) < 2 or tok in STOPWORDS:
            continue
        if tok not in tokens:
            tokens.append(tok)
        if len(tokens) >= 8:
            break
    if not tokens:
        tokens = [cand.alias]
    return tokens


def estimate_token_profile(raw_doc: str) -> dict[str, Any]:
    tokens = max(50, len(raw_doc) // 4)
    if tokens < 400:
        tier = "low"
    elif tokens < 1200:
        tier = "medium"
    else:
        tier = "high"
    return {
        "base_prompt_tokens": tokens,
        "avg_execution_cost": tier,
    }


def discover_default_sources(root: Path) -> list[Path]:
    home = Path.home()
    candidates = [
        home / ".gemini" / "config" / "plugins",
        home / ".gemini" / "antigravity" / "skills",
        home / ".gemini" / "antigravity" / "agents",
        home / ".claude" / "skills",
        home / ".claude" / "agents",
        home / ".cursor" / "skills",
        home / ".cursor" / "agents",
        home / ".codex" / "skills",
        home / ".codex" / "agents",
        home / ".codeium" / "windsurf" / "skills",
        root / "inbox",
    ]
    return [p for p in candidates if p.exists() and p.is_dir() and not p.is_symlink()]


def scan_source_directory(source_dir: Path, source_label: str) -> list[CandidateEntity]:
    found: list[CandidateEntity] = []
    if not source_dir.exists() or not source_dir.is_dir() or source_dir.is_symlink():
        return found

    visited_dirs: set[Path] = set()

    for dirpath in sorted(source_dir.rglob("*")):
        if dirpath.is_symlink() or not dirpath.is_dir():
            continue
        if any(part in IGNORED_DIR_NAMES for part in dirpath.parts):
            continue

        skill_md = dirpath / "SKILL.md"
        agent_md = dirpath / "AGENT.md"

        if skill_md.is_file() and not skill_md.is_symlink():
            raw = skill_md.read_text(encoding="utf-8", errors="replace")
            fm, body = parse_frontmatter(raw)
            alias = to_kebab_case(str(fm.get("name") or dirpath.name))
            found.append(
                CandidateEntity(
                    entity_type="plugin",
                    source_path=dirpath,
                    doc_path=skill_md,
                    source_label=source_label,
                    alias=alias,
                    raw_doc=raw,
                    frontmatter=fm,
                    body=body,
                )
            )
            visited_dirs.add(dirpath)
        elif agent_md.is_file() and not agent_md.is_symlink():
            raw = agent_md.read_text(encoding="utf-8", errors="replace")
            fm, body = parse_frontmatter(raw)
            alias = to_kebab_case(str(fm.get("name") or dirpath.name))
            found.append(
                CandidateEntity(
                    entity_type="agent",
                    source_path=dirpath,
                    doc_path=agent_md,
                    source_label=source_label,
                    alias=alias,
                    raw_doc=raw,
                    frontmatter=fm,
                    body=body,
                )
            )
            visited_dirs.add(dirpath)

    # Also support standalone *.md agents inside an "agents" directory
    for md_file in sorted(source_dir.rglob("*.md")):
        if md_file.is_symlink() or not md_file.is_file():
            continue
        if any(part in IGNORED_DIR_NAMES for part in md_file.parts):
            continue
        if md_file.name in ("README.md", "SECTION_CONTEXT.md", "SKILL.md", "AGENT.md"):
            continue
        if md_file.parent in visited_dirs:
            continue
        if md_file.parent.name.lower() == "agents" or source_dir.name.lower() == "agents":
            raw = md_file.read_text(encoding="utf-8", errors="replace")
            fm, body = parse_frontmatter(raw)
            alias = to_kebab_case(str(fm.get("name") or md_file.stem))
            found.append(
                CandidateEntity(
                    entity_type="agent",
                    source_path=md_file,
                    doc_path=md_file,
                    source_label=source_label,
                    alias=alias,
                    raw_doc=raw,
                    frontmatter=fm,
                    body=body,
                )
            )

    return found


def scan_orphan_entities_in_repo(root: Path) -> list[CandidateEntity]:
    orphans: list[CandidateEntity] = []
    for folder, etype, doc_name in (
        ("plugins", "plugin", "SKILL.md"),
        ("agents", "agent", "AGENT.md"),
    ):
        base = root / folder
        if not base.is_dir():
            continue
        for child in sorted(base.iterdir()):
            if child.is_symlink() or not child.is_dir():
                continue
            if (child / "_section.json").is_file():
                continue
            doc_file = child / doc_name
            if not doc_file.is_file():
                # Look one level inside if nested
                matches = [p for p in child.rglob(doc_name) if p.is_file() and not p.is_symlink()]
                if not matches:
                    continue
                doc_file = matches[0]
            raw = doc_file.read_text(encoding="utf-8", errors="replace")
            fm, body = parse_frontmatter(raw)
            alias = to_kebab_case(str(fm.get("name") or child.name))
            orphans.append(
                CandidateEntity(
                    entity_type=etype,
                    source_path=doc_file.parent,
                    doc_path=doc_file,
                    source_label="local-orphan",
                    alias=alias,
                    raw_doc=raw,
                    frontmatter=fm,
                    body=body,
                    is_orphan_in_repo=True,
                    original_folder=child,
                )
            )
    return orphans


def collect_existing_state(group_dir: Path, entity_type: str) -> tuple[set[str], int]:
    aliases: set[str] = set()
    max_num = 0
    prefix = "skill-" if entity_type == "plugin" else "agent-"
    if not group_dir.is_dir():
        return aliases, max_num

    for sec_dir in sorted(group_dir.iterdir()):
        if not sec_dir.is_dir() or not (sec_dir / "_section.json").is_file():
            continue
        for ent_dir in sorted(sec_dir.iterdir()):
            if not ent_dir.is_dir() or not ent_dir.name.startswith(prefix):
                continue
            m = re.match(rf"^{re.escape(prefix)}(\d+)$", ent_dir.name)
            if m:
                max_num = max(max_num, int(m.group(1)))
            mf = ent_dir / "manifest.json"
            if mf.is_file():
                try:
                    data = json.loads(mf.read_text(encoding="utf-8"))
                    alias = str(data.get("alias") or "").strip().lower()
                    if alias:
                        aliases.add(alias)
                except (OSError, json.JSONDecodeError):
                    pass
    return aliases, max_num


def materialize_entity(
    cand: CandidateEntity,
    section: SectionMeta,
    entity_id: str,
    group_dir: Path,
) -> Path:
    doc_name = "SKILL.md" if cand.entity_type == "plugin" else "AGENT.md"
    ent_dir = group_dir / section.section_id / entity_id
    knowledge_dir = ent_dir / "knowledge"
    scripts_dir = ent_dir / "scripts"
    ent_dir.mkdir(parents=True, exist_ok=True)
    knowledge_dir.mkdir(parents=True, exist_ok=True)
    scripts_dir.mkdir(parents=True, exist_ok=True)

    # 1. Preserve original SKILL.md / AGENT.md verbatim
    (ent_dir / doc_name).write_text(cand.raw_doc, encoding="utf-8")

    # 2. Copy helper scripts and reference materials if source is a directory
    copied_scripts = 0
    if cand.source_path.is_dir():
        for item in sorted(cand.source_path.rglob("*")):
            if item.is_symlink() or not item.is_file():
                continue
            if any(part in IGNORED_DIR_NAMES for part in item.parts):
                continue
            if item == cand.doc_path or item.name == "manifest.json":
                continue
            rel = item.relative_to(cand.source_path)
            if item.suffix.lower() in SCRIPT_SUFFIXES:
                dest = scripts_dir / item.name
                dest.write_bytes(item.read_bytes())
                copied_scripts += 1
            else:
                # Preserve relative path under knowledge/ (avoid double knowledge/knowledge/)
                if rel.parts and rel.parts[0].lower() == "knowledge":
                    rel_sub = Path(*rel.parts[1:]) if len(rel.parts) > 1 else Path(item.name)
                else:
                    rel_sub = rel
                dest = knowledge_dir / rel_sub
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(item.read_bytes())

    if copied_scripts == 0 and not any(scripts_dir.iterdir()):
        (scripts_dir / ".gitkeep").write_text("", encoding="utf-8")

    lessons_path = knowledge_dir / "lessons-learned.md"
    if not lessons_path.is_file():
        lessons_path.write_text(
            f"# Lessons Learned — `{entity_id}` (`{cand.alias}`)\n\n"
            "Arquivo de overlay evolutivo mantido pela própria entidade sob supervisão do `Morpheus` (Nível 2) e feedback do `Bugs` (Nível 3).\n\n"
            "<!-- Adicione novas entradas abaixo seguindo docs/MORPHEUS_EVOLUTION_PROTOCOL.md -->\n",
            encoding="utf-8",
        )

    # 3. Write compliant manifest.json
    allowed_tools, clearance = infer_tools_and_clearance(cand)
    manifest = {
        "id": entity_id,
        "alias": cand.alias,
        "type": cand.entity_type,
        "source_plugin": cand.source_label,
        "section": section.section_id,
        "domain_controller": section.domain_controller,
        "status": "active",
        "version": str(cand.frontmatter.get("version") or "1.0.0"),
        "last_validated_commit": "HEAD",
        "security_clearance": clearance,
        "token_profile": estimate_token_profile(cand.raw_doc),
        "triggers": extract_triggers(cand),
        "allowed_tools": allowed_tools,
        "evolution": {
            "learning_enabled": True,
            "enforced_by": "morpheus",
            "feedback_controller": "bugs",
            "protocol_version": "1.0.0",
            "lessons_file": "knowledge/lessons-learned.md",
            "upstream_sync_mode": "direct-and-overlay",
            "last_evolved_at": None,
            "lessons_count": 0,
        },
    }
    (ent_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return ent_dir


def render_section_context(sec_data: dict[str, Any], entities: list[dict[str, Any]]) -> str:
    etype_label = "Plugins (Skills)" if sec_data["entity_type"] == "plugin" else "Agentes"
    topics_str = ", ".join(f"`{t}`" for t in sec_data["correlated_knowledge_topics"]) or "`general`"
    corr_str = ", ".join(f"`{s}`" for s in sec_data["correlated_sections"]) or "Nenhuma"
    rows = "\n".join(
        f"| `{e['id']}` | `{e['alias']}` | `{e.get('source_plugin', 'local')}` | "
        f"`{e['token_profile']['avg_execution_cost']}` ({e['token_profile']['base_prompt_tokens']}) |"
        for e in entities
    )
    return (
        f"# SEÇÃO: `{sec_data['section_id']}` — {sec_data['title']}\n\n"
        f"## Metadados da Seção\n"
        f"- **Tipo:** {etype_label}\n"
        f"- **Controlador de Nível 3:** `{sec_data['domain_controller']}`\n"
        f"- **Família de Processos:** `{sec_data['process_family']}`\n"
        f"- **Total de Entidades:** {sec_data['entity_count']}\n\n"
        f"## Escopo Temático e Contexto Correlacionado\n"
        f"{sec_data['thematic_scope']}\n\n"
        f"### Tópicos de Conhecimento Correlacionados\n"
        f"{topics_str}\n\n"
        f"### Seções Correlacionadas (Handoff via `Tank`)\n"
        f"{corr_str}\n\n"
        f"## Entidades Catalogadas nesta Seção\n\n"
        f"| ID | Alias | Origem | Custo Estimado |\n"
        f"| :--- | :--- | :--- | :--- |\n"
        f"{rows}\n\n"
        f"## Diretrizes de Coerência (`Architect` & `Trinity`)\n"
        f"- Toda nova entidade alocada em `{sec_data['section_id']}` deve atuar sob o controlador "
        f"`{sec_data['domain_controller']}` e compartilhar o contexto temático acima.\n"
    )


def rebuild_group_metadata_and_registry(
    root: Path,
    entity_type: str,
    pending_section_metas: dict[str, SectionMeta],
) -> None:
    folder = "plugins" if entity_type == "plugin" else "agents"
    prefix = "skill-" if entity_type == "plugin" else "agent-"
    list_key = "plugins" if entity_type == "plugin" else "agents"
    count_key = "total_plugins" if entity_type == "plugin" else "total_agents"
    group_dir = root / folder
    group_dir.mkdir(parents=True, exist_ok=True)

    section_records: dict[str, tuple[dict[str, Any], list[dict[str, Any]]]] = {}
    for sec_dir in sorted(group_dir.iterdir()):
        if not sec_dir.is_dir() or sec_dir.is_symlink():
            continue
        ent_dirs = sorted(
            d for d in sec_dir.iterdir()
            if d.is_dir() and d.name.startswith(prefix) and (d / "manifest.json").is_file()
        )
        if not ent_dirs:
            continue

        manifests = [json.loads((d / "manifest.json").read_text(encoding="utf-8")) for d in ent_dirs]
        existing_sec: dict[str, Any] = {}
        if (sec_dir / "_section.json").is_file():
            existing_sec = json.loads((sec_dir / "_section.json").read_text(encoding="utf-8"))

        meta = pending_section_metas.get(sec_dir.name)
        ctrl = manifests[0]["domain_controller"]
        topics = (
            list(existing_sec.get("correlated_knowledge_topics") or [])
            or (meta.correlated_knowledge_topics if meta else [])
            or [sec_dir.name]
        )
        sec_data = {
            "section_id": sec_dir.name,
            "title": existing_sec.get("title") or (meta.title if meta else sec_dir.name.replace("-", " ").title()),
            "entity_type": entity_type,
            "domain_controller": ctrl,
            "process_family": existing_sec.get("process_family") or (meta.process_family if meta else sec_dir.name),
            "thematic_scope": existing_sec.get("thematic_scope") or (
                meta.thematic_scope if meta else f"Seção temática para {sec_dir.name}."
            ),
            "correlated_knowledge_topics": topics,
            "correlated_sections": list(existing_sec.get("correlated_sections") or []),
            "entity_count": len(manifests),
            "entity_ids": [m["id"] for m in manifests],
        }
        section_records[sec_dir.name] = (sec_data, manifests)

    # Compute correlated_sections across sections dynamically (preserve explicit ones if valid)
    all_sec_ids = set(section_records.keys())
    for sid, (sec_data, _) in section_records.items():
        my_topics = set(sec_data["correlated_knowledge_topics"])
        computed: list[str] = []
        for other_sid, (other_data, _) in section_records.items():
            if other_sid == sid:
                continue
            if my_topics & set(other_data["correlated_knowledge_topics"]):
                computed.append(other_sid)
        if not computed:
            computed = [
                other_sid
                for other_sid, (other_data, _) in section_records.items()
                if other_sid != sid and other_data["domain_controller"] == sec_data["domain_controller"]
            ]
        valid_existing = [s for s in sec_data["correlated_sections"] if s in all_sec_ids and s != sid]
        sec_data["correlated_sections"] = list(dict.fromkeys(valid_existing + computed))[:4]

        sec_dir = group_dir / sid
        (sec_dir / "_section.json").write_text(
            json.dumps(sec_data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        (sec_dir / "SECTION_CONTEXT.md").write_text(
            render_section_context(sec_data, section_records[sid][1]),
            encoding="utf-8",
        )

    domain_summary = {ctrl: 0 for ctrl in VALID_CONTROLLERS}
    reg_sections: list[dict[str, Any]] = []
    reg_entities: list[dict[str, Any]] = []

    for sid in sorted(section_records.keys()):
        sec_data, manifests = section_records[sid]
        reg_sections.append(
            {
                "section_id": sid,
                "title": sec_data["title"],
                "domain_controller": sec_data["domain_controller"],
                "process_family": sec_data["process_family"],
                "entity_count": sec_data["entity_count"],
                "path": f"{folder}/{sid}",
            }
        )
        for m in manifests:
            ctrl = m["domain_controller"]
            if ctrl in domain_summary:
                domain_summary[ctrl] += 1
            reg_entities.append(
                {
                    "id": m["id"],
                    "alias": m["alias"],
                    "source_plugin": m.get("source_plugin", "local-import"),
                    "section": sid,
                    "domain_controller": ctrl,
                    "status": m["status"],
                    "version": m["version"],
                    "token_profile": m["token_profile"],
                    "triggers": m["triggers"],
                    "path": f"{folder}/{sid}/{m['id']}",
                }
            )

    reg_entities.sort(key=lambda e: e["id"])
    registry = {
        "schema_version": "1.1.0",
        "last_updated_by": "architect",
        "total_sections": len(reg_sections),
        count_key: len(reg_entities),
        "domain_summary": domain_summary,
        "sections": reg_sections,
        list_key: reg_entities,
    }
    (group_dir / "_registry.json").write_text(
        json.dumps(registry, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def organize(
    root: Path,
    sources: list[Path] | None = None,
    discover: bool = False,
    reorganize_existing: bool = False,
    replace_examples: bool = False,
    rules_path: Path | None = None,
    keep_example_matching: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    root = root.resolve()
    custom_rules = load_custom_rules(rules_path, root)

    scan_dirs: list[tuple[Path, str]] = []
    if sources:
        for src in sources:
            resolved = src.resolve()
            scan_dirs.append((resolved, resolved.name or "custom-source"))
    if discover:
        for d in discover_default_sources(root):
            scan_dirs.append((d, d.name or "discovered"))

    candidates: list[CandidateEntity] = []
    seen_doc_paths: set[Path] = set()
    for sdir, label in scan_dirs:
        for cand in scan_source_directory(sdir, label):
            resolved_doc = cand.doc_path.resolve()
            if resolved_doc not in seen_doc_paths:
                seen_doc_paths.add(resolved_doc)
                candidates.append(cand)

    if reorganize_existing:
        for cand in scan_orphan_entities_in_repo(root):
            resolved_doc = cand.doc_path.resolve()
            if resolved_doc not in seen_doc_paths:
                seen_doc_paths.add(resolved_doc)
                candidates.append(cand)

    report: dict[str, Any] = {
        "root": str(root),
        "dry_run": dry_run,
        "allocated": [],
        "skipped_existing": [],
        "blocked_by_neo": [],
        "removed_examples": [],
    }

    for etype, folder, prefix in (
        ("plugin", "plugins", "skill-"),
        ("agent", "agents", "agent-"),
    ):
        group_dir = root / folder
        group_cands = [c for c in candidates if c.entity_type == etype]
        existing_sections = load_existing_sections(group_dir, etype, include_examples=keep_example_matching)
        existing_aliases, max_num = collect_existing_state(group_dir, etype)
        pending_section_metas: dict[str, SectionMeta] = dict(existing_sections)

        for cand in group_cands:
            secret_reason = scan_candidate_for_secrets(cand)
            if secret_reason:
                report["blocked_by_neo"].append(
                    {
                        "type": etype,
                        "alias": cand.alias,
                        "source": str(cand.source_path),
                        "reason": secret_reason,
                    }
                )
                continue

            if cand.alias.lower() in existing_aliases:
                report["skipped_existing"].append(
                    {
                        "type": etype,
                        "alias": cand.alias,
                        "source": str(cand.source_path),
                    }
                )
                continue

            sec_meta = classify_candidate(cand, pending_section_metas, custom_rules)
            pending_section_metas[sec_meta.section_id] = sec_meta
            max_num += 1
            new_id = f"{prefix}{max_num:03d}"
            existing_aliases.add(cand.alias.lower())

            if not dry_run:
                materialize_entity(cand, sec_meta, new_id, group_dir)
                if cand.is_orphan_in_repo and cand.original_folder and cand.original_folder.exists():
                    shutil.rmtree(cand.original_folder)

            report["allocated"].append(
                {
                    "type": etype,
                    "id": new_id,
                    "alias": cand.alias,
                    "section": sec_meta.section_id,
                    "domain_controller": sec_meta.domain_controller,
                    "source": str(cand.source_path),
                    "reorganized_orphan": cand.is_orphan_in_repo,
                }
            )

        if not dry_run:
            removed_here = False
            if replace_examples and group_dir.is_dir():
                has_real_entities = any(
                    d.is_dir()
                    and not d.name.startswith("example-")
                    and any(
                        sub.is_dir() and sub.name.startswith(prefix) and (sub / "manifest.json").is_file()
                        for sub in d.iterdir()
                    )
                    for d in group_dir.iterdir()
                )
                if has_real_entities:
                    for ex_dir in sorted(group_dir.iterdir()):
                        if ex_dir.is_dir() and ex_dir.name.startswith("example-"):
                            shutil.rmtree(ex_dir)
                            report["removed_examples"].append(f"{folder}/{ex_dir.name}")
                            removed_here = True

            if group_cands or removed_here:
                rebuild_group_metadata_and_registry(root, etype, pending_section_metas)

    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Automatically organize user Skills and Agents into ARCHMATRIX thematic sections."
    )
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="Target ARCHMATRIX repository root.")
    parser.add_argument("--source", type=Path, action="append", default=[], help="Source directory to scan (repeatable).")
    parser.add_argument("--discover", action="store_true", help="Auto-discover skills/agents from common IDE directories.")
    parser.add_argument(
        "--reorganize-existing",
        action="store_true",
        help="Move loose/orphan folders inside plugins/ and agents/ into thematic sections.",
    )
    parser.add_argument(
        "--replace-examples",
        action="store_true",
        help="Remove starter example-* sections once at least one real entity is cataloged.",
    )
    parser.add_argument("--rules", type=Path, default=None, help="Optional JSON file with custom section classification rules.")
    parser.add_argument("--keep-example-matching", action="store_true", help="Allow matching into starter example-* sections.")
    parser.add_argument("--dry-run", action="store_true", help="Preview allocations without modifying files.")
    parser.add_argument("--json-report", action="store_true", help="Print JSON summary report.")
    args = parser.parse_args()

    report = organize(
        root=args.root,
        sources=args.source,
        discover=args.discover,
        reorganize_existing=args.reorganize_existing,
        replace_examples=args.replace_examples,
        rules_path=args.rules,
        keep_example_matching=args.keep_example_matching,
        dry_run=args.dry_run,
    )

    if args.json_report:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        mode = "DRY-RUN" if report["dry_run"] else "APPLIED"
        print(
            f"[ARCHITECT ORGANIZER | {mode}] allocated={len(report['allocated'])} | "
            f"skipped_existing={len(report['skipped_existing'])} | "
            f"blocked_by_neo={len(report['blocked_by_neo'])} | "
            f"removed_examples={len(report['removed_examples'])}"
        )
        for item in report["allocated"]:
            print(f"  + [{item['domain_controller']}] {item['section']}/{item['id']} ({item['alias']})")
        for blk in report["blocked_by_neo"]:
            print(f"  ! [NEO BLOCKED] {blk['alias']} ({blk['reason']}) <- {blk['source']}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
