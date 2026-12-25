"""Install the local interview workspace without downloading models or dependencies."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

PACK = Path(__file__).resolve().parent
SKILLS = sorted(path.parent.name for path in (PACK / "skills").glob("*/SKILL.md"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def install(root, selected=None, update=False):
    root = root.expanduser().resolve()
    if root.is_relative_to(PACK.parent) or any((p / ".git").exists() for p in [root, *root.parents]):
        raise ValueError("请在 DawnSkill 和 Git 仓库之外建立私人工作区。")

    def target(rel):
        path = root / rel
        if path.resolve() != path:
            raise ValueError(f"不写入重定向路径 {rel}")
        return path

    marker = target(".review/installed.json")
    if root.exists() and (not root.is_dir() or any(root.iterdir()) and not marker.is_file()):
        raise ValueError("请选择新目录、空目录或本安装器创建的工作区。")
    old = json.loads(marker.read_text("utf-8")) if marker.exists() else {}
    names = set(selected or (old.get("skills") if update else None) or SKILLS)
    if not names or names.difference(SKILLS):
        raise ValueError("请检查技能名称和安装包。")
    hashes = old.get("files", {})
    sources = {".review": PACK / "runtime"}
    for name in sorted(names):
        sources[f".agents/skills/{name}"] = PACK / "skills" / name
    changes = {}
    for folder, source in sources.items():
        for file in source.rglob("*"):
            if not file.is_file() or "__pycache__" in file.parts:
                continue
            rel = (Path(folder) / file.relative_to(source)).as_posix()
            dest = target(rel)
            data = file.read_bytes()
            if dest.exists():
                current = digest(dest.read_bytes())
                if current == digest(data):
                    hashes[rel] = current
                    continue
                if current != hashes.get(rel):
                    raise ValueError(f"{rel} 有本地改动，停止更新，请先核对。")
                if not update:
                    raise ValueError("有新版本，请使用 --update 更新。")
            changes[dest] = data
            hashes[rel] = digest(data)
    for name, data in [("AGENTS.md", (PACK / "templates/AGENTS.md").read_bytes()),
                       (".gitignore", b"*\n")]:
        if not target(name).exists():
            changes[target(name)] = data
    for directory in ("个人资料/简历", "个人资料/项目资料", "个人资料/实习经历",
                      "面试记录", "个人题库", "模拟复练", "成长报告"):
        target(directory).mkdir(parents=True, exist_ok=True)
    for path, data in changes.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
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
        names = install(args.workspace, args.only, args.update)
    except (OSError, ValueError) as error:
        sys.exit(str(error))
    print(args.workspace.expanduser().resolve(), ", ".join(names), sep="\n")
    print("在 Codex 打开该目录并新建会话，调用 $" + (
        "interview-review" if "interview-review" in names else names[0]))
