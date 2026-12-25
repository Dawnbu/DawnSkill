"""Read Feishu Base views and sync a verified local application via the official CLI."""
import argparse
import hashlib
import json
import re
import shutil
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def cli(command, *args):
    path = shutil.which("lark-cli")
    if not path:
        raise ValueError("未安装 lark-cli，请按操作手册配置或使用已授权的浏览器。")
    # Avoid cmd.exe parsing URL query strings or field values in npm's Windows shim.
    if Path(path).suffix.lower() in (".cmd", ".bat"):
        path = Path(path).parent / "node_modules/@larksuite/cli/bin/lark-cli.exe"
    try:
        proc = subprocess.run([path, "base", "+" + command, "--as", "user", "--format",
                               "json", *args], capture_output=True, stdin=subprocess.DEVNULL,
                              timeout=45, encoding="utf-8")
        reply = json.loads(proc.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        raise ValueError(f"{command} 未取得有效响应，请检查 CLI 安装和网络。") from None
    if proc.returncode or reply.get("ok") is not True:
        error = reply.get("error", {})
        reason = str(error.get("subtype") or error.get("type", "unknown"))
        reason = reason if re.fullmatch(r"[a-z_]{1,50}", reason) else "unknown"
        raise ValueError(f"{command} 失败 ({reason})，请检查 lark-cli auth status 和表格权限。")
    return reply["data"]


def resolve(url):
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or not (parsed.hostname or "").endswith((".feishu.cn", ".larksuite.com"))
            or not re.fullmatch(r"/(base|wiki)/[A-Za-z0-9]+/?", parsed.path)):
        raise ValueError("请配置飞书多维表格或知识库的完整链接。")
    info = cli("url-resolve", "--url", url)
    if info.get("resource_type") != "bitable" or not info.get("base_token"):
        raise ValueError("链接未解析为多维表格。")
    query = parse_qs(parsed.query)
    for param in ("table", "view"):
        if param in query and query[param] != [info.get(param + "_id")]:
            raise ValueError("表或视图与链接不符，停止操作。")
    return info


def table_args(info):
    base = ["--base-token", info["base_token"]]
    table = info.get("table_id")
    if not table:
        tables = cli("table-list", *base)["tables"]
        if len(tables) != 1:
            raise ValueError("无法唯一确定数据表，请使用包含 table 参数的链接。")
        table = tables[0]["id"]
    return [*base, "--table-id", table]


def fields(table):
    return {f["name"]: {"type": f["type"], "options": [o["name"] for o in f.get("options") or []]}
            for f in cli("field-list", *table)["fields"]}


def page(table, offset, limit, columns=(), view=None):
    args = [*table, "--offset", str(offset), "--limit", str(limit)]
    if view:
        args.extend(["--view-id", view])
    for name in columns:
        args.extend(["--field-id", name])
    data = cli("record-list", *args)
    scope = data["query_context"]["record_scope"]
    if scope != ("view_filtered_records" if view else "all_records"):
        raise ValueError("CLI 返回的记录范围不符，请核对视图。")
    names = data["fields"]
    if data.get("ignored_fields") or not set(columns).issubset(names) or len(set(names)) != len(names):
        raise ValueError("返回列不完整或有重复，请核对字段权限。")
    rows = [{"record_id": rid, "values": dict(zip(names, row, strict=True))}
            for rid, row in zip(data["record_id_list"], data["data"], strict=True)]
    if data["has_more"] and not rows:
        raise ValueError("分页中断，不能视作已读完。")
    return {"rows": rows, "next_offset": offset + len(rows) if data["has_more"] else None}


def match(table, columns, job):
    offset, found = 0, None
    while offset is not None:
        batch = page(table, offset, 200, columns.values())
        for row in batch["rows"]:
            old = row["values"]
            same_role = all(old[columns[k]] == job[k] for k in ("company", "title"))
            keys = [k for k in ("id", "url") if k in columns]
            same_key = [str(old[columns[k]]) == str(job[k]) for k in keys]
            if same_role or any(same_key):
                if found or not same_role or not all(same_key):
                    raise ValueError("有重复或冲突的岗位，请核对公司、岗位、链接及编号。")
                found = row
        offset = batch["next_offset"]
    return found


def values_for(job, tracker, schema):
    columns = tracker["columns"]
    if (not {"company", "title", "stage"} <= columns.keys() or not {"id", "url"} & columns.keys()
            or len(set(columns.values())) != len(columns)):
        raise ValueError("请映射公司、岗位、阶段及至少一个唯一标识，列名不可重复。")
    if job["stage"] not in ("applied", "test", "interview", "offer", "rejected", "withdrawn"):
        raise ValueError("只同步有已核实投递进度的岗位。")
    values = {}
    for key, name in columns.items():
        if key not in ("id", "url", "company", "title", "stage", "due") or name not in schema:
            raise ValueError("字段映射无效，请检查 tracker.columns。")
        value = job[key]
        if key == "stage":
            value = tracker.get("stages", {}).get(value, value)
        kind = schema[name]["type"]
        if kind == "text":
            values[name] = str(value) if value is not None else None
        elif key == "id" and kind == "number":
            values[name] = value
        elif key == "stage" and kind == "select" and value in schema[name]["options"]:
            values[name] = [value]
        else:
            raise ValueError("字段类型或阶段选项不匹配，请核对字段及 tracker.stages。")
    return values


def sync(config, job, apply=None):
    tracker = config["tracker"]
    info = resolve(tracker["feishu_table"])
    source = config["sources"].get("feishu_readonly")
    if source and resolve(source)["base_token"] == info["base_token"]:
        raise ValueError("目标与只读招聘源属于同一份多维表格，禁止写入。")
    table = table_args(info)
    columns = tracker["columns"]
    desired = values_for(job, tracker, fields(table))
    old = match(table, columns, job)
    before = old["values"] if old else {}
    changes = {k: v for k, v in desired.items() if before.get(k) != v}
    if not changes:
        return {"action": "unchanged"}
    args = [*table, "--json", json.dumps(changes, ensure_ascii=False)]
    if old:
        args.extend(["--record-id", old["record_id"]])
    snapshot = json.dumps([table, old, changes], sort_keys=True).encode()
    ticket = hashlib.sha256(snapshot).hexdigest()[:16]
    if not apply:
        cli("record-upsert", *args, "--dry-run")
        return {"action": "update" if old else "create", "before": before,
                "changes": changes, "preview": ticket}
    if apply != ticket:
        raise ValueError("预览已失效，请重新检查变更。")
    try:
        cli("record-upsert", *args)
        after = match(table, columns, job)
        if (not after or after["values"] != desired
                or old and old["record_id"] != after["record_id"]):
            raise ValueError
    except (ValueError, KeyError, TypeError):
        raise ValueError("写入结果未确认，请先查个人表，禁止直接重发或切换浏览器补写。") from None
    return {"action": "verified", "record_id": after["record_id"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for command in ("fields", "read"):
        read = sub.add_parser(command)
        read.add_argument("target", choices=("source", "tracker"))
    read.add_argument("--offset", type=int, default=0)
    read.add_argument("--limit", type=int, default=20)
    read.add_argument("--field", action="append", default=[])
    write = sub.add_parser("sync")
    write.add_argument("job", type=int)
    write.add_argument("--apply", metavar="PREVIEW")
    args = parser.parse_args()
    config = json.loads((ROOT / "config.json").read_text("utf-8-sig"))
    if args.action == "sync":
        db = ROOT / "data/career.db"
        with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
            row = conn.execute("SELECT info,stage,due FROM jobs WHERE id=?", (args.job,)).fetchone()
        if not row:
            raise ValueError("没有找到指定岗位。")
        job = dict(json.loads(row[0]), id=args.job, stage=row[1], due=row[2])
        result = sync(config, job, args.apply)
    else:
        url = (config["sources"]["feishu_readonly"] if args.target == "source"
               else config["tracker"]["feishu_table"])
        info = resolve(url)
        table = table_args(info)
        if args.action == "fields":
            result = fields(table)
        else:
            if args.offset < 0 or not 1 <= args.limit <= 200:
                raise ValueError("offset 不能为负数，limit 范围为 1 到 200。")
            result = page(table, args.offset, args.limit, args.field, info.get("view_id"))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        sys.exit(str(error))
    except (KeyError, TypeError, AttributeError, OSError, sqlite3.Error):
        sys.exit("请核对工作区配置、台账和 CLI 返回格式。若已尝试写入，先核对结果。")
