"""Optional IMAP header checks and authorized Feishu or email notifications."""
import argparse
import base64
import hashlib
import hmac
import imaplib
import json
import os
import re
import smtplib
import sqlite3
import ssl
import sys
import time
from contextlib import closing
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from pathlib import Path
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]


def credentials(root):
    values = {}
    if (root / ".env").is_file():
        for line in (root / ".env").read_text("utf-8-sig").splitlines():
            if line.strip() and not line.lstrip().startswith("#"):
                key, sep, value = line.partition("=")
                if sep:
                    values[key.strip()] = value.strip()
    return {**values, **os.environ}


def inbox(env, limit):
    if not 1 <= limit <= 100:
        raise ValueError
    with imaplib.IMAP4_SSL(env["CAREER_IMAP_HOST"], ssl_context=ssl.create_default_context(),
                           timeout=20) as client:
        client.login(env["CAREER_IMAP_USER"], env["CAREER_IMAP_PASSWORD"])
        if client.select("INBOX", readonly=True)[0] != "OK":
            raise RuntimeError
        status, data = client.uid("search", None, "ALL")
        if status != "OK":
            raise RuntimeError
        headers = []
        for uid in reversed(data[0].split()[-limit:]):
            status, data = client.uid("fetch", uid,
                                      "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE MESSAGE-ID)])")
            if status != "OK" or not data or not isinstance(data[0], tuple):
                raise RuntimeError
            message = BytesParser(policy=policy.default).parsebytes(data[0][1])
            sender, subject = str(message.get("From", "")), str(message.get("Subject", ""))
            if re.search(r"招聘|应聘|投递|网申|面试|笔试|测评|邀约|录用|实习|offer|interview|recruit|career",
                         sender + " " + subject, re.I):
                headers.append({"id": str(message.get("Message-ID") or uid.decode()),
                                "from": sender, "subject": subject,
                                "date": str(message.get("Date", ""))})
    return headers


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def send(env, text):
    hook = env["FEISHU_BOT_WEBHOOK"]
    if not re.fullmatch(r"https://open\.feishu\.cn/open-apis/bot/v2/hook/[\w-]+", hook):
        raise ValueError
    payload = {"msg_type": "text", "content": {"text": text}}
    secret = env.get("FEISHU_BOT_SECRET")
    if secret:
        stamp = str(int(time.time()))
        signature = hmac.new(f"{stamp}\n{secret}".encode(), b"", hashlib.sha256).digest()
        payload.update(timestamp=stamp, sign=base64.b64encode(signature).decode())
    req = Request(hook, json.dumps(payload, ensure_ascii=False).encode(),
                  {"Content-Type": "application/json"})
    with build_opener(NoRedirect()).open(req, timeout=15) as response:
        result = json.load(response)
    if result.get("code", result.get("StatusCode")) != 0:
        raise RuntimeError


def send_email(env, text, recipient):
    message = EmailMessage()
    message["Subject"] = "Career Skills 通知"
    message["From"] = env["CAREER_SMTP_FROM"]
    message["To"] = recipient
    message.set_content(text)
    with smtplib.SMTP_SSL(env["CAREER_SMTP_HOST"], 465, timeout=20,
                          context=ssl.create_default_context()) as client:
        client.login(env["CAREER_SMTP_USER"], env["CAREER_SMTP_PASSWORD"])
        client.send_message(message, to_addrs=[recipient])


def notify(db, key, env, text, *, recipient=None):
    if not text.strip() or not key.strip():
        raise ValueError
    if recipient is not None:
        if not re.fullmatch(r"[^@,;<>\s]+@[^@,;<>\s]+", recipient):
            raise ValueError
        key = "email:" + key
    db.execute("CREATE TABLE IF NOT EXISTS notifications(name TEXT PRIMARY KEY, state TEXT)")
    with db:
        cur = db.execute("INSERT OR IGNORE INTO notifications VALUES(?, 'unconfirmed')", (key,))
        if not cur.rowcount:
            state = db.execute("SELECT state FROM notifications WHERE name=?", (key,)).fetchone()[0]
            return "skipped:" + state
    if recipient is None:
        send(env, text)
    else:
        send_email(env, text, recipient)
    with db:
        db.execute("UPDATE notifications SET state='sent' WHERE name=?", (key,))
    return "sent"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    mail = sub.add_parser("inbox")
    mail.add_argument("--limit", type=int, default=30)
    bot = sub.add_parser("notify")
    bot.add_argument("key")
    bot.add_argument("message", type=Path)
    bot.add_argument("--channel", choices=("feishu", "email"), default="feishu")
    bot.add_argument("--send", action="store_true")
    args = parser.parse_args()
    config = json.loads((ROOT / "config.json").read_text("utf-8-sig"))
    if args.action == "inbox":
        if config["mail"]["enabled"] is not True or config["mail"]["mode"] != "imap":
            sys.exit("请先启用 IMAP 并确认只读邮件范围。")
        print(json.dumps(inbox(credentials(ROOT), args.limit), ensure_ascii=False, indent=2))
    else:
        text = args.message.read_text("utf-8-sig")
        channel = config["notifications"]
        email = args.channel == "email"
        target = channel.get("email_to" if email else "recipient", "").strip()
        if not args.send:
            print("PREVIEW", args.channel, target, text)
            return
        if channel.get("email" if email else "feishu_bot") is not True or not target:
            sys.exit("未启用所选通知渠道或未配置接收人。")
        env = credentials(ROOT)
        if email and not all(env.get("CAREER_SMTP_" + k) for k in ("HOST", "USER", "PASSWORD", "FROM")):
            sys.exit("缺少 SMTP 发件配置，未尝试发送。")
        with closing(sqlite3.connect(ROOT / "data/career.db")) as db:
            print(notify(db, args.key, env, text, recipient=target if email else None))


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, RuntimeError, imaplib.IMAP4.error, sqlite3.Error,
            TypeError, AttributeError):
        sys.exit("操作未确认成功，请检查配置、凭证和服务权限。如已尝试发送，先核对送达情况，勿盲目重试。")
