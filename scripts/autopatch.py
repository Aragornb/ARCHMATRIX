#!/usr/bin/env python3
"""ARCHMATRIX Autopatch - atualizacao segura do repositorio generico.

Preserva customizacoes do usuario (agents/, plugins/, integrations/*, docs/, .github/)
enquanto aplica atualizacoes core/safe-update do upstream.

Uso:
    python scripts/autopatch.py --dry-run          # Analisa mudancas sem aplicar
    python scripts/autopatch.py --apply             # Aplica atualizacoes
    python scripts/autopatch.py --rollback          # Restaura do ultimo snapshot
    python scripts/autopatch.py --status            # Relatorio de status
    python scripts/autopatch.py --snapshot-only      # Captura snapshot atual
    python scripts/autopatch.py --apply --allow-core # Aplica core tambem (cuidado)
    python scripts/autopatch.py --no-pull            # Nao faz git pull antes
    python scripts/autopatch.py --remote origin      # Usa remote alternativo
    python scripts/autopatch.py --branch main        # Branch de atualizacao
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Configuracoes
AUTOPATCH_DIR = Path(".autopatch")
SNAPSHOT_DIR = AUTOPATCH_DIR / "snapshots"
CONFIG_FILE = AUTOPATCH_DIR / "config.json"
LATEST_MANIFEST = AUTOPATCH_DIR / "latest_manifest.json"

# Zonas de customizacao do usuario - nunca sobrescrever sem confirmacao
USER_ZONES = ["agents", "plugins", "integrations", "docs", ".github"]

# Arquivos core protegidos
CORE_PROTECTED = {
    "core/level-0-security/neo.md",
    "core/level-1-triage/oracle.md",
    "core/level-2-governance/morpheus.md",
    "core/level-2-governance/trinity.md",
    "core/level-2-governance/smith.md",
    "core/level-3-coordination/tank.md",
    "core/level-3-coordination/keymaster.md",
    "core/level-3-coordination/bugs.md",
    "core/level-3-coordination/twins.md",
    "core/level-4-execution/carbon.md",
    "integrations/antigravity-plugin/archmatrix-governance/hooks/matrix_hook_engine.py",
}


def git(*args, cwd=None):
    """Executa comando git."""
    return subprocess.run(
        ["git", *args], capture_output=True, text=True,
        cwd=str(cwd) if cwd else None, timeout=60,
    )


def git_tracked_files(cwd=None):
    """Lista todos os arquivos trackeados pelo git."""
    r = git("ls-files", cwd=cwd)
    if r.returncode != 0:
        print(f"[AUTOPATCH ERROR] git ls-files falhou: {r.stderr}", file=sys.stderr)
        return []
    return [f for f in r.stdout.strip().split("\n") if f]


def git_untracked_files(cwd=None):
    """Lista arquivos nao-versionados (untracked)."""
    r = git("ls-files", "--others", "--exclude-standard", cwd=cwd)
    if r.returncode != 0:
        return []
    return [f for f in r.stdout.strip().split("\n") if f]


def file_hash(path):
    """Calcula SHA-256 do conteudo de um arquivo."""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    except (OSError, IOError):
        return ""


def git_diff_old_vs_new(old_ref, new_ref, cwd):
    """Compara dois refs e retorna (adicionados, modificados, removidos)."""
    r = git("diff", "--name-only", old_ref, new_ref, cwd=cwd)
    if r.returncode != 0:
        return [], [], []
    all_files = [f for f in r.stdout.strip().split("\n") if f]
    added, modified, removed = [], [], []
    for f in all_files:
        status_r = git("diff", "--name-status", old_ref, new_ref, "--", f, cwd=cwd)
        if status_r.returncode == 0 and status_r.stdout.strip():
            status = status_r.stdout.strip().split()[0]
            if status == "A":
                added.append(f)
            elif status == "M":
                modified.append(f)
            elif status == "D":
                removed.append(f)
            else:
                modified.append(f)
    return added, modified, removed


def categorize_file(rel):
    """Categoriza arquivo como core, safe-update, user-customization ou other."""
    parts = Path(rel).parts
    if not parts:
        return "other"
    top = parts[0]

    if top in USER_ZONES:
        if top == "integrations" and len(parts) > 1 and parts[1] == "antigravity-plugin":
            return "core"
        return "user-customization"

    if top == "core" and len(parts) >= 3:
        return "core"
    if top == "scripts":
        return "safe-update"
    if rel in CORE_PROTECTED:
        return "core"
    return "other"


def create_snapshot(manifest):
    """Captura o estado atual do repositorio como snapshot."""
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    snapshot_file = SNAPSHOT_DIR / f"snapshot_{timestamp}.json"

    # Capturar hashes de conteudo de todos os arquivos untracked
    untracked_files = git_untracked_files()
    file_hashes = {}
    for f in untracked_files:
        fp = Path(f)
        if fp.is_file():
            file_hashes[f] = file_hash(fp)

    snapshot_data = {
        "timestamp": timestamp,
        "version": manifest.get("version", 1) + 1,
        "tracked_files": manifest.get("tracked_files", []),
        "untracked_files": untracked_files,
        "file_hashes": file_hashes,
        "snapshot_type": "pre_update",
        "git_hash": git("rev-parse", "--short", "HEAD").stdout.strip(),
    }

    snapshot_file.write_text(
        json.dumps(snapshot_data, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    manifest["version"] = snapshot_data["version"]
    manifest["last_snapshot"] = timestamp
    manifest["last_snapshot_file"] = str(snapshot_file.relative_to(Path(".")))

    return snapshot_file


def load_manifest():
    """Carrega ou cria o manifest de autopatch."""
    if LATEST_MANIFEST.exists():
        return json.loads(LATEST_MANIFEST.read_text(encoding="utf-8"))

    manifest = {
        "version": 0,
        "last_snapshot": None,
        "last_snapshot_file": None,
        "last_update": None,
        "tracked_files": [],
        "user_customizations": {},
    }
    save_manifest(manifest)
    return manifest


def save_manifest(manifest):
    """Salva o manifest de autopatch."""
    LATEST_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    LATEST_MANIFEST.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def analyze_diff(manifest, update_snapshot=False):
    """Compara estado atual com ultimo snapshot e retorna diff categorizado."""
    tracked = git_tracked_files()
    manifest["tracked_files"] = tracked

    added, modified, removed = [], [], []

    if manifest.get("last_snapshot_file"):
        snapshot_path = Path(manifest["last_snapshot_file"])
        if snapshot_path.exists():
            snapshot_data = json.loads(snapshot_path.read_text(encoding="utf-8"))
            old_hash = snapshot_data.get("git_hash", "")
            old_hashes = snapshot_data.get("file_hashes", {})

            if old_hash:
                # Diffs entre commits (arquivos trackeados)
                added_t, modified_t, removed_t = git_diff_old_vs_new(old_hash, "HEAD", Path("."))
                added.extend(added_t)
                modified.extend(modified_t)
                removed.extend(removed_t)

            # Comparar conteudo de arquivos untracked via hash
            current_untracked = git_untracked_files()
            current_hashes = {}
            for f in current_untracked:
                fp = Path(f)
                if fp.is_file():
                    current_hashes[f] = file_hash(fp)

            # Novos arquivos untracked
            for f in current_untracked:
                if f not in old_hashes:
                    added.append(f)
                elif current_hashes.get(f, "") != old_hashes.get(f, ""):
                    # Conteudo mudou
                    modified.append(f)

            # Arquivos untracked que desapareceram
            for f in old_hashes:
                if f not in current_hashes:
                    removed.append(f)

    changes = {
        "core": {"added": [], "modified": [], "removed": []},
        "safe-update": {"added": [], "modified": [], "removed": []},
        "user-customization": {"added": [], "modified": [], "removed": []},
        "other": {"added": [], "modified": [], "removed": []},
    }

    for f in added:
        changes[categorize_file(f)]["added"].append(f)
    for f in modified:
        changes[categorize_file(f)]["modified"].append(f)
    for f in removed:
        changes[categorize_file(f)]["removed"].append(f)

    user_customizations = {}
    for cat in ("user-customization", "core"):
        for f in changes[cat]["modified"]:
            user_customizations[f] = "modified_since_last_snapshot"
        for f in changes[cat]["added"]:
            user_customizations[f] = "new_user_file"
    manifest["user_customizations"] = user_customizations

    snapshot_file = None
    if update_snapshot:
        snapshot_file = create_snapshot(manifest)

    return {
        "changes": changes,
        "summary": {
            "core_added": len(changes["core"]["added"]),
            "core_modified": len(changes["core"]["modified"]),
            "core_removed": len(changes["core"]["removed"]),
            "safe_added": len(changes["safe-update"]["added"]),
            "safe_modified": len(changes["safe-update"]["modified"]),
            "user_modified": len(changes["user-customization"]["modified"]),
            "user_added": len(changes["user-customization"]["added"]),
            "total_changes": sum(
                len(v[k]) for k in ("added", "modified", "removed")
                for v in changes.values()
            ),
        },
        "snapshot_file": str(snapshot_file) if snapshot_file else None,
    }


def apply_updates(report, allow_core=False):
    """Aplica atualizacoes preservando customizacoes do usuario."""
    changes = report["changes"]
    results = {"applied": [], "skipped": [], "errors": []}

    # 1. user-customization: SEMPRE preservar
    for cat in ("user-customization",):
        for f in changes[cat]["modified"]:
            results["skipped"].append({"file": f, "reason": "user-customization preserved"})
        for f in changes[cat]["added"]:
            results["skipped"].append({"file": f, "reason": "new user file preserved"})

    # 2. safe-update: aplicar sem risco
    for f in changes["safe-update"]["modified"] + changes["safe-update"]["added"]:
        r = git("checkout", "HEAD", "--", f)
        if r.returncode == 0:
            results["applied"].append({"file": f, "category": "safe-update"})
        else:
            results["errors"].append({"file": f, "error": r.stderr.strip()})

    # 3. core: apenas se allow_core=True
    core_files = changes["core"]["modified"] + changes["core"]["added"]
    if allow_core:
        for f in core_files:
            r = git("checkout", "HEAD", "--", f)
            if r.returncode == 0:
                results["applied"].append({"file": f, "category": "core"})
            else:
                results["errors"].append({"file": f, "error": r.stderr.strip()})
    else:
        for f in core_files:
            results["skipped"].append({"file": f, "reason": "core file - use --allow-core"})

    return results


def rollback():
    """Restaura o repositorio para o ultimo snapshot."""
    manifest = load_manifest()
    snapshot_file = manifest.get("last_snapshot_file")

    if not snapshot_file or not Path(snapshot_file).exists():
        return {"success": False, "error": "Nenhum snapshot encontrado"}

    snapshot_data = json.loads(Path(snapshot_file).read_text(encoding="utf-8"))
    old_hash = snapshot_data.get("git_hash")

    if not old_hash:
        return {"success": False, "error": "Snapshot nao contem git_hash"}

    r = git("reset", "--hard", old_hash)
    if r.returncode != 0:
        return {"success": False, "error": r.stderr.strip()}

    return {"success": True, "restored_to": old_hash, "snapshot_file": snapshot_file}


def pull_upstream(remote="origin", branch="main"):
    """Faz git pull do upstream."""
    r = git("status", "--porcelain")
    if r.stdout.strip():
        return {"success": False, "error": "Mudancas nao commitadas. Commit ou stash antes."}

    r = git("pull", "--ff-only", remote, branch)
    if r.returncode != 0:
        r = git("pull", "--rebase", remote, branch)

    return {
        "success": r.returncode == 0,
        "stdout": r.stdout.strip(),
        "stderr": r.stderr.strip() if r.returncode != 0 else "",
    }


def show_status(manifest):
    """Retorna relatorio de status do autopatch."""
    tracked = len(manifest.get("tracked_files", []))
    last_snapshot = manifest.get("last_snapshot") or "N/A"
    last_update = manifest.get("last_update") or "N/A"
    user_files = len(manifest.get("user_customizations", {}))

    status_r = git("status", "--short")
    clean = not status_r.stdout.strip()

    lines = [
        "=== ARCHMATRIX Autopatch Status ===",
        f"Arquivos trackeados: {tracked}",
        f"Ultimo snapshot: {last_snapshot}",
        f"Ultima atualizacao: {last_update}",
        f"Customizacoes preservadas: {user_files}",
        f"Repositorio limpo: {'Sim' if clean else 'Nao'}",
        "",
    ]

    if not clean:
        lines.append("Mudancas nao commitadas:")
        lines.append(status_r.stdout.strip())

    return "\n".join(lines)


def dry_run_report(report, manifest):
    """Gera relatorio legivel do dry-run."""
    summary = report["summary"]
    changes = report["changes"]
    lines = [
        "=== ARCHMATRIX Autopatch - Dry Run Report ===",
        "",
        f"Total de mudancas detectadas: {summary['total_changes']}",
        "",
        "--- Core (necessita --allow-core) ---",
        f"  Adicionados: {summary['core_added']}",
        f"  Modificados: {summary['core_modified']}",
        f"  Removidos: {summary['core_removed']}",
    ]

    for f in changes["core"]["added"]:
        lines.append(f"    + {f}")
    for f in changes["core"]["modified"]:
        lines.append(f"    ~ {f}")
    for f in changes["core"]["removed"]:
        lines.append(f"    - {f}")

    lines.extend([
        "",
        "--- Safe-Update (atualizacao automatica) ---",
        f"  Adicionados: {summary['safe_added']}",
        f"  Modificados: {summary['safe_modified']}",
    ])

    for f in changes["safe-update"]["added"]:
        lines.append(f"    + {f}")
    for f in changes["safe-update"]["modified"]:
        lines.append(f"    ~ {f}")

    lines.extend([
        "",
        "--- Customizacoes do Usuario (PRESERVADAS) ---",
        f"  Novos arquivos: {summary['user_added']}",
        f"  Modificados: {summary['user_modified']}",
    ])

    for f in changes["user-customization"]["added"]:
        lines.append(f"    + {f} (preservado)")
    for f in changes["user-customization"]["modified"]:
        lines.append(f"    ~ {f} (preservado)")

    if changes["other"]["added"] or changes["other"]["modified"]:
        lines.extend(["", "--- Outros ---"])
        for f in changes["other"]["added"]:
            lines.append(f"    + {f}")
        for f in changes["other"]["modified"]:
            lines.append(f"    ~ {f}")

    lines.extend([
        "",
        "--- Proximos passos ---",
        "  python scripts/autopatch.py --apply          # Aplica safe-update",
        "  python scripts/autopatch.py --apply --allow-core  # Aplica core tambem",
        "  python scripts/autopatch.py --rollback       # Restaura snapshot",
    ])

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="ARCHMATRIX Autopatch - atualizacao segura do framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--dry-run", action="store_true", help="Analisa mudancas sem aplicar")
    parser.add_argument("--apply", action="store_true", help="Aplica atualizacoes")
    parser.add_argument("--rollback", action="store_true", help="Restaura do ultimo snapshot")
    parser.add_argument("--status", action="store_true", help="Mostra status")
    parser.add_argument("--snapshot-only", action="store_true", help="Captura snapshot")
    parser.add_argument("--allow-core", action="store_true", help="Permite atualizar core")
    parser.add_argument("--no-pull", action="store_true", help="Nao faz git pull")
    parser.add_argument("--remote", default="origin", help="Remote git")
    parser.add_argument("--branch", default="main", help="Branch de atualizacao")

    args = parser.parse_args()
    manifest = load_manifest()

    # Status
    if args.status:
        print(show_status(manifest))
        return

    # Rollback
    if args.rollback:
        result = rollback()
        if result["success"]:
            print(f"Rollback OK: restaurado para {result['restored_to']}")
        else:
            print(f"Rollback falhou: {result['error']}", file=sys.stderr)
            sys.exit(1)
        return

    # Pull upstream (pula se --snapshot-only ou --no-pull)
    if not args.no_pull and not args.snapshot_only:
        pull_result = pull_upstream(args.remote, args.branch)
        if not pull_result["success"]:
            print(f"Pull falhou: {pull_result.get('error', '')}", file=sys.stderr)
            sys.exit(1)
        print(f"Upstream atualizado: {pull_result.get('stdout', 'ok')}")

    # Snapshot apenas
    if args.snapshot_only:
        snapshot_file = create_snapshot(manifest)
        save_manifest(manifest)
        print(f"Snapshot criado: {snapshot_file}")
        return

    # Analise de diff
    update_snapshot = args.apply
    report = analyze_diff(manifest, update_snapshot=False)

    # Dry-run (padrao)
    if not args.apply:
        print(dry_run_report(report, manifest))
        return

    # Aplicar atualizacoes
    print("Aplicando atualizacoes...")
    results = apply_updates(report, allow_core=args.allow_core)

    # Criar snapshot apos apply
    snapshot_file = create_snapshot(manifest)
    save_manifest(manifest)
    manifest["last_update"] = datetime.now(timezone.utc).isoformat()
    save_manifest(manifest)

    # Relatorio
    print(f"\nAplicados: {len(results['applied'])}")
    for item in results["applied"]:
        print(f"  OK {item['file']} ({item['category']})")

    print(f"\nPreservados (customizacoes): {len(results['skipped'])}")
    for item in results["skipped"]:
        print(f"  O  {item['file']} - {item['reason']}")

    if results["errors"]:
        print(f"\nErros: {len(results['errors'])}")
        for item in results["errors"]:
            print(f"  X {item['file']}: {item['error']}")
        sys.exit(1)

    print(f"\nSnapshot: {snapshot_file}")
    print("Autopatch concluido com sucesso.")


if __name__ == "__main__":
    main()
