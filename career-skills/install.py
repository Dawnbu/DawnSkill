"""Install workspace-local Codex skills. No network calls or account setup."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

PACK = Path(__file__).resolve().parent
SKILLS = sorted(p.parent.name for p in (PACK / "skills").glob("*/SKILL.md"))


def files(folder):
    for path in folder.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            yield path.relative_to(folder), path.read_bytes()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def install(root, selected=None, update=False):
    root = root.expanduser().resolve()
    if root.is_relative_to(PACK.parent):
        raise ValueError("请在 DawnSkill 仓库外选择私有工作区。")
    marker = root / ".career/installed.json"
    if root.exists() and (not root.is_dir() or any(root.iterdir()) and not marker.is_file()):
        raise ValueError("请选择空目录、新目录或本安装器创建的工作区。")
    if any((p / ".git").exists() for p in [root, *root.parents]):
        raise ValueError("请在 Git 仓库外初始化，避免提交个人资料。")
    for directory in (".career", ".career/installed.json", ".agents", ".agents/skills",
                      "data", "profile", "profile/resumes", "knowledge", "knowledge/applications",
                      "knowledge/interviews", "reports", "reports/daily", "reports/weekly",
                      "reports/jobs"):
        if (root / directory).resolve() != root / directory:
            raise ValueError(f"不写入重定向目录 {directory}")
    old = json.loads(marker.read_text("utf-8")) if marker.exists() else {}
    names = set(selected or (old.get("skills") if update else None) or SKILLS)
    if not names or names.difference(SKILLS):
        raise ValueError("技能名无效，请检查安装包。")
    managed = {Path(".career") / rel: data for rel, data in files(PACK / "runtime")}
    for name in sorted(names):
        for rel, data in files(PACK / "skills" / name):
            if rel == Path("README.md"):
                data = data.replace(b"../../README.md", b"https://github.com/Dawnbu/DawnSkill/tree/main/career-skills")
                data = data.replace(b"../../runtime/guide.md", b"../../../.career/guide.md")
            managed[Path(".agents/skills") / name / rel] = data

    hashes = old.get("files", {})
    changes = []
    for rel, data in managed.items():
        dest = root / rel
        if dest.resolve() != dest:
            raise ValueError(f"请检查链接 {rel}")
        if dest.is_file():
            current = digest(dest.read_bytes())
            if current == digest(data):
                continue
            if current != hashes.get(rel.as_posix()):
                raise ValueError(f"{rel} 有本地改动，已停止，请先备份并核对。")
            if not update:
                raise ValueError("有新版本，请使用 --update 更新。")
        changes.append((rel, data))
    templates = dict(files(PACK / "templates/workspace"))
    templates[Path(".gitignore")] = (PACK / "templates/gitignore").read_bytes()
    for rel, data in templates.items():
        dest = root / rel
        if dest.resolve() != dest:
            raise ValueError(f"请检查链接 {rel}")
        if not dest.exists():
            changes.append((rel, data))
    for rel in ("data", "profile/resumes", "knowledge/applications", "knowledge/interviews",
                "reports/daily", "reports/weekly", "reports/jobs"):
        (root / rel).mkdir(parents=True, exist_ok=True)
    for rel, data in changes:
        dest = root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    hashes.update({rel.as_posix(): digest(data) for rel, data in managed.items()})
    result = sorted(names.union(old.get("skills", [])))
    marker.write_text(json.dumps({"skills": result, "files": hashes}, indent=2), "utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--only", nargs="+", choices=SKILLS)
    parser.add_argument("--update", action="store_true")
    args = parser.parse_args()
    try:
        installed = install(args.workspace, args.only, args.update)
    except (OSError, ValueError) as error:
        sys.exit(str(error))
    print(args.workspace.expanduser().resolve(), ", ".join(installed), sep="\n")
    print("在 Codex 中打开这个目录，新建会话，调用 $" + (
        "career-setup" if "career-setup" in installed else installed[0]))
