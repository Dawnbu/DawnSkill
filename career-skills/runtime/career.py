"""Private local job ledger. Run from the installed workspace."""
import argparse
import json
import sqlite3
import sys
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[1]
EARLY = ("new", "recommended", "saved", "skipped", "ineligible")
STAGES = EARLY + ("applied", "test", "interview", "offer", "rejected", "withdrawn", "closed")
FIELDS = ("company", "title", "url", "source", "city", "batch", "ref", "requirements", "deadline")


def database(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS jobs(
            id INTEGER PRIMARY KEY, identity TEXT UNIQUE, info TEXT, found TEXT,
            stage TEXT DEFAULT 'new', due TEXT);
        CREATE TABLE IF NOT EXISTS events(
            id INTEGER PRIMARY KEY, job INTEGER, stage TEXT, evidence TEXT,
            day TEXT, note TEXT, due TEXT, UNIQUE(job,stage,evidence,day,note,due));
    """)
    return db


def normalize(item):
    if not isinstance(item, dict) or set(item).difference(FIELDS):
        raise ValueError("岗位格式有误，请核对字段。")
    if not all(isinstance(v, str) for v in item.values()):
        raise ValueError("岗位字段必须是字符串。")
    job = {k: v.strip() for k, v in item.items() if v.strip()}
    for k in FIELDS[:4]:
        if k not in job:
            raise ValueError(f"缺少 {k}")
    url = urlsplit(job["url"])
    if url.scheme not in ("http", "https") or not url.hostname or url.username is not None:
        raise ValueError("请使用公开的 HTTP(S) 投递链接。")
    if "deadline" in job:
        job["deadline"] = date.fromisoformat(job["deadline"]).isoformat()
    query = sorted((k, v) for k, v in parse_qsl(url.query, keep_blank_values=True)
                   if not k.lower().startswith("utm_"))
    canonical = urlunsplit((url.scheme, url.netloc.lower(), url.path.rstrip("/"),
                            urlencode(query), url.fragment))
    key = [job["company"].casefold(), job.get("batch"), job.get("ref") or canonical]
    return json.dumps(key), job


def ingest(db, items, today):
    if not isinstance(items, list):
        raise ValueError("输入应为岗位 JSON 数组。")
    result = []
    with db:
        db.execute("BEGIN IMMEDIATE")
        for item in items:
            key, job = normalize(item)
            row = db.execute("SELECT * FROM jobs WHERE identity=?", (key,)).fetchone()
            source = job.pop("source")
            if row:
                old = json.loads(row["info"])
                merged = {**old, **job}
                merged["sources"] = list(dict.fromkeys(old["sources"] + [source]))
                changed = any(old.get(k) != merged.get(k)
                              for k in ("title", "city", "requirements", "deadline"))
                db.execute("UPDATE jobs SET info=? WHERE id=?", (json.dumps(merged), row["id"]))
                result.append([row["id"], "changed" if changed else "seen", row["stage"]])
            else:
                job["sources"] = [source]
                cur = db.execute("INSERT INTO jobs(identity,info,found) VALUES(?,?,?)",
                                 (key, json.dumps(job), today))
                result.append([cur.lastrowid, "added", "new"])
    return result


def record(db, job, stage, evidence, day, note="", due=""):
    if stage not in STAGES or not evidence.strip():
        raise ValueError("请提供有效阶段和依据。")
    if stage == "applied" and evidence not in ("user", "receipt"):
        raise ValueError("已投递只能依据用户确认或成功回执。")
    day = date.fromisoformat(day).isoformat()
    if due:
        when = datetime.fromisoformat(due)
        if when.tzinfo is None:
            raise ValueError("待办时间必须带时区偏移。")
        due = when.isoformat(timespec="minutes")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT stage FROM jobs WHERE id=?", (job,)).fetchone()
        if not row:
            raise ValueError("岗位编号不存在。")
        values = (job, stage, evidence, day, note, due)
        cur = db.execute("INSERT OR IGNORE INTO events(job,stage,evidence,day,note,due) "
                         "VALUES(?,?,?,?,?,?)", values)
        if not cur.rowcount:
            return "duplicate"
        last = db.execute("SELECT * FROM events WHERE job=? ORDER BY day DESC,id DESC LIMIT 1",
                          (job,)).fetchone()
        if last["id"] != cur.lastrowid:
            return "history"
        if row["stage"] not in EARLY and stage in EARLY and evidence != "user":
            raise ValueError("已有投递进度，不能用推荐结果覆盖。")
        if stage == "applied" and row["stage"] not in EARLY + ("applied",):
            raise ValueError("已有后续进度，请核实投递日期和批次。")
        db.execute("UPDATE jobs SET stage=?,due=? WHERE id=?", (stage, due or None, job))
    return "recorded"


def jobs(db):
    return [dict(json.loads(r["info"]), id=r["id"], stage=r["stage"], due=r["due"],
                 found=r["found"]) for r in db.execute("SELECT * FROM jobs ORDER BY id")]


def report(db, days, today):
    if days <= 0:
        raise ValueError("天数必须为正。")
    start = (date.fromisoformat(today) - timedelta(days=days - 1)).isoformat()
    recent = [dict(e) for e in db.execute(
        "SELECT * FROM events WHERE day BETWEEN ? AND ? ORDER BY day,id", (start, today))]
    all_jobs = jobs(db)
    counts = {s: len({e["job"] for e in recent if e["stage"] == s}) for s in STAGES}
    return {"start": start, "end": today,
            "discovered": sum(start <= j["found"] <= today for j in all_jobs),
            "distinct_jobs_by_event": {s: n for s, n in counts.items() if n},
            "events": recent,
            "open_due": sorted([j for j in all_jobs if j["due"]],
                               key=lambda j: datetime.fromisoformat(j["due"]))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    add = sub.add_parser("ingest")
    add.add_argument("file", type=Path)
    add.add_argument("--day", default=date.today().isoformat())
    ls = sub.add_parser("list")
    ls.add_argument("--stage", choices=STAGES)
    event = sub.add_parser("record")
    event.add_argument("job", type=int)
    event.add_argument("stage", choices=STAGES)
    event.add_argument("--evidence", required=True)
    event.add_argument("--day", default=date.today().isoformat())
    event.add_argument("--note", default="")
    event.add_argument("--due", default="")
    history = sub.add_parser("history")
    history.add_argument("job", type=int)
    summary = sub.add_parser("report")
    summary.add_argument("--days", type=int, default=7)
    summary.add_argument("--end", default=date.today().isoformat())
    args = parser.parse_args()
    with closing(database(ROOT / "data/career.db")) as db:
        if args.action == "ingest":
            result = ingest(db, json.loads(args.file.read_text("utf-8-sig")),
                            date.fromisoformat(args.day).isoformat())
        elif args.action == "list":
            result = [j for j in jobs(db) if not args.stage or args.stage == j["stage"]]
        elif args.action == "record":
            result = record(db, args.job, args.stage, args.evidence, args.day, args.note, args.due)
        elif args.action == "history":
            result = [dict(e) for e in db.execute(
                "SELECT * FROM events WHERE job=? ORDER BY day,id", (args.job,))]
        else:
            result = report(db, args.days, date.fromisoformat(args.end).isoformat())
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, sqlite3.Error) as error:
        sys.exit(str(error))
