"""Local interview archive. The assistant labels turns, this script copies their text."""
import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECORDS = ROOT / "面试记录"
TRANSCRIPT = "01-原始逐字稿.md"
QUESTIONS = "02-真实面试问答.md"
ROLES = {"提问", "回答", "提示", "纠正", "讲解", "反馈", "反问", "其他", "待核"}
LEVELS = {"较好", "一般", "较差", "未答", "待评"}
SOURCES = ("逐字稿", "回忆", "笔记", "录音转写")


def read_json(path):
    return json.loads(path.read_text("utf-8-sig"))


def local(path):
    if path.resolve() != path:
        raise ValueError(f"请检查重定向路径 {path}")
    return path


def timestamp(seconds):
    whole, millis = divmod(round(seconds * 1000), 1000)
    return f"{timedelta(seconds=whole)}.{millis:03d}"


def transcribe(audio, model, language):
    if not model or not model.is_dir():
        raise ValueError("请用 --model 指定本地 faster-whisper 模型目录，或提供转写文本。")
    for name in ("model.bin", "config.json", "tokenizer.json"):
        if not (model / name).is_file():
            raise ValueError(f"本地模型缺少 {name}，请先补齐模型文件。")
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise ValueError("转写需要 faster-whisper，请按 guide.md 配置独立环境或提供文本。") from exc
    engine = WhisperModel(str(model.resolve()), device="cpu", compute_type="int8",
                          local_files_only=True)
    segments, _ = engine.transcribe(str(audio), language=language)
    lines = []
    for part in segments:
        if part.text.strip():
            lines.append(f"[{timestamp(part.start)}–{timestamp(part.end)}] {part.text}")
    if not lines:
        raise ValueError("没有识别到文本，请检查录音或提供人工转写。")
    return "\n".join(lines)


def new(args):
    local(RECORDS)
    if not re.fullmatch(r"[\w .()（）-]{1,100}", args.name) or args.name.endswith((".", " ")):
        raise ValueError("场次名限 1–100 个文字、数字、空格、括号、点、下划线或短横线，末尾不能有点或空格。")
    dest = local(RECORDS / args.name)
    if dest.exists():
        raise ValueError("已有同名场次，请复用或使用不同名称。")
    kind = args.kind
    with tempfile.TemporaryDirectory(dir=RECORDS) as folder:
        case = Path(folder)
        materials = case / "原始材料"
        materials.mkdir()
        source = materials / args.source.name
        shutil.copyfile(args.source, source)
        if source.suffix.lower() in {".txt", ".md", ".srt", ".vtt"}:
            text = source.read_text("utf-8-sig")
        elif source.suffix.lower() in {".mp3", ".wav", ".m4a", ".flac", ".ogg", ".mp4", ".webm"}:
            text = transcribe(source, args.model, args.language)
            kind = "录音转写"
        else:
            raise ValueError("请先提取为 UTF-8 文本或使用支持的录音格式。")
        if not text.strip():
            raise ValueError("材料没有正文。")
        fields = {"公司": args.company, "岗位": args.job, "轮次": args.round,
                  "面试时间": args.date, "部门": None, "形式": None, "时长": None,
                  "结果": None, "自我感受": None, "关联项目资料": None}
        for label, file in [("简历", args.resume), ("JD", args.jd)]:
            if file:
                snapshot = materials / (label + "-" + file.name)
                with snapshot.open("xb") as out, file.open("rb") as src:
                    shutil.copyfileobj(src, out)
                fields[label] = str(snapshot.relative_to(case).as_posix())
            else:
                fields[label] = None
        info = [f"# {args.name}", "", f"- 来源：{kind}", f"- 原件：原始材料/{source.name}"]
        info.extend(f"- {key}：{val or '未提供'}" for key, val in fields.items())
        (case / "00-面试信息.md").write_text("\n".join(info) + "\n", "utf-8")
        data = text.encode("utf-8")
        (case / TRANSCRIPT).write_bytes(data)
        meta = {"source": kind, "sha256": hashlib.sha256(data).hexdigest()}
        (case / "来源.json").write_text(json.dumps(meta, ensure_ascii=False), "utf-8")
        case.rename(dest)
    print(dest)


def load_source(case):
    local(case)
    meta = read_json(local(case / "来源.json"))
    data = local(case / TRANSCRIPT).read_bytes()
    if hashlib.sha256(data).hexdigest() != meta["sha256"]:
        raise ValueError(f"{case.name} 的逐字稿已改变，请先核对原件，校对另存。")
    return meta["source"], data.decode("utf-8")


def extract(case):
    source, text = load_source(case)
    turns = read_json(local(case / "分段.json"))
    if not isinstance(turns, list) or not turns:
        raise ValueError("分段.json 应为非空数组。")
    starts = [0] + [m.end() for m in re.finditer("\n", text)]
    offsets = []
    seen = set()
    for i, turn in enumerate(turns, 1):
        if not isinstance(turn, dict) or turn.keys() - {"line", "offset", "role", "id", "parent", "topic", "level"}:
            raise ValueError(f"分段 {i} 有未知字段，不接受改写正文。")
        line, col = turn.get("line"), turn.get("offset", 0)
        if type(line) != int or type(col) != int or not 1 <= line <= len(starts):
            raise ValueError(f"分段 {i} 行号或偏移错误。")
        pos = starts[line-1] + col
        limit = starts[line] if line < len(starts) else len(text)
        if col < 0 or pos >= limit or (offsets and pos <= offsets[-1]) or (not offsets and pos):
            raise ValueError(f"分段 {i} 应从第一行开始并按原文严格递增，检查字符位置。")
        offsets.append(pos)
        role, qid = turn.get("role"), turn.get("id")
        if role not in ROLES:
            raise ValueError(f"分段 {i} 角色无效。")
        if role == "提问":
            if not isinstance(qid, str) or not re.fullmatch(r"Q\d+(\.\d+)*", qid) or qid in seen:
                raise ValueError(f"分段 {i} 需要唯一的 Q 题号。")
            if "parent" in turn and turn["parent"] not in seen:
                raise ValueError(f"分段 {i} 追问必须关联此前的问题。")
            if turn.get("level", "待评") not in LEVELS or not isinstance(turn.get("topic", ""), str):
                raise ValueError(f"分段 {i} 评价或主题无效。")
            seen.add(qid)
        elif (qid is not None and qid not in seen) or {"parent", "topic", "level"} & turn.keys():
            raise ValueError(f"分段 {i} 只能关联已有题号，主题和评价属于提问。")
    parts = []
    for turn, left, right in zip(turns, offsets, offsets[1:] + [len(text)]):
        raw = text[left:right]
        if not raw.strip():
            raise ValueError("空白不能独立作为发言。")
        parts.append({**turn, "text": raw})
    return source, parts


def markdown(case, source, parts):
    out = [f"# {case.name} · {source}", "", "以下按原顺序截取。角色和题号为标注，录音转写、笔记和回忆需核对。"]
    for p in parts:
        title = f"{p['role']} · L{p['line']} +{p.get('offset', 0)}"
        if p.get("id"):
            title = p["id"] + " " + title
        if "parent" in p:
            title += " · 追问 " + p["parent"]
        raw = p["text"]
        fence = max(re.findall(r"\x60+", raw) + ["\x60\x60"], key=len) + "\x60"
        out.extend(["", f"## {title}", "", fence, raw.removesuffix("\n"), fence])
    return ("\n".join(out) + "\n").encode("utf-8")


def render(case):
    path = local(case / QUESTIONS)
    data = markdown(case, *extract(case))
    if path.exists() and path.read_bytes() != data:
        raise ValueError("问答已有差异，请先核对并另存旧版，再重新生成。")
    if not path.exists():
        with path.open("xb") as f:
            f.write(data)
    print(path)


def bank(query, weak):
    for case in sorted(local(RECORDS).iterdir()):
        path = local(case / QUESTIONS)
        if not path.is_file():
            continue
        source, parts = extract(case)
        if path.read_bytes() != markdown(case, source, parts):
            raise ValueError(f"{case.name} 分段与问答不一致，请核对后重新运行 index。")
        for part in parts:
            if part["role"] != "提问":
                continue
            if weak and part.get("level") not in {"一般", "较差", "未答"}:
                continue
            if query.casefold() in " ".join([case.name, part.get("topic", ""), part["text"]]).casefold():
                print(json.dumps({"case": case.name, "source": source, **part}, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("new", help="从文本或录音建立场次")
    create.add_argument("name")
    create.add_argument("source", type=Path)
    create.add_argument("--kind", choices=SOURCES, default="笔记")
    for key in ("company", "job", "date", "round"):
        create.add_argument("--" + key)
    for key in ("resume", "jd"):
        create.add_argument("--" + key, type=Path)
    audio = commands.add_parser("audio", help="只转写到标准输出")
    audio.add_argument("source", type=Path)
    for cmd in (create, audio):
        cmd.add_argument("--model", type=Path)
        cmd.add_argument("--language", help="如 zh 或 en，默认自动检测")
    for cmd in ("lines", "index"):
        commands.add_parser(cmd).add_argument("case", type=Path)
    search = commands.add_parser("bank")
    search.add_argument("--query", default="")
    search.add_argument("--weak", action="store_true")
    args = parser.parse_args()
    if args.command == "new":
        new(args)
    elif args.command == "audio":
        print(transcribe(args.source, args.model, args.language))
    elif args.command == "bank":
        bank(args.query, args.weak)
    else:
        case = args.case.absolute()
        if case.parent != RECORDS or case.name == "..":
            raise ValueError("请指定面试记录下的场次目录。")
        if args.command == "index":
            render(case)
        else:
            for i, line in enumerate(load_source(case)[1].split("\n"), 1):
                print(f"{i}\t{line}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError, TypeError, KeyError) as error:
        sys.exit(str(error))
