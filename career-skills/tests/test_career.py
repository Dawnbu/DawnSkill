import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

PACK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACK))
from install import SKILLS, install
from runtime import career, connect

JOB = {"company": "示例云", "title": "研发实习", "source": "官网",
       "url": "https://example.org/jobs?id=42", "city": "上海"}
DAY = "2030-04-02"


class Workspace(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "私人 求职"

    def test_install_partial_upgrade_keep_private(self):
        root = self.root
        self.assertEqual(install(root, ["job-matching"]), ["job-matching"])
        self.assertTrue((root / ".gitignore").exists())
        (root / "USER.md").write_text("个人目标", "utf-8")
        (root / "config.json").write_text("{}", "utf-8")
        (root / "data/private").write_text("private", "utf-8")
        self.assertEqual(install(root, update=True), ["job-matching"])
        self.assertEqual(install(root), SKILLS)
        self.assertEqual(len(SKILLS), 9)
        self.assertEqual((root / "USER.md").read_text("utf-8"), "个人目标")
        self.assertEqual((root / "config.json").read_text("utf-8"), "{}")
        self.assertEqual((root / "data/private").read_text(), "private")
        for name in SKILLS:
            skill = root / ".agents/skills" / name
            self.assertIn(f"name: {name}\n", (skill / "SKILL.md").read_text("utf-8"))
            guide = (skill / "README.md").read_text("utf-8").split("](")[-1].split(")")[0]
            self.assertTrue((skill / guide).is_file())
        (root / ".career/career.py").write_text("local edit")
        with self.assertRaises(ValueError):
            install(root, update=True)

    def test_refuse_unrelated_or_public(self):
        for root in [PACK / "private", self.root]:
            if root == self.root:
                root.mkdir()
                (root / "mine").touch()
            with self.assertRaises(ValueError):
                install(root)

    def test_separate_processes_share_state(self):
        install(self.root)
        batch = self.root / "data/jobs.json"
        batch.write_text(json.dumps([JOB]), "utf-8")

        def run(*args):
            return json.loads(subprocess.check_output(
                [sys.executable, "-X", "utf8", self.root / ".career/career.py", *args],
                cwd=self.root))

        self.assertEqual(run("ingest", batch), [[1, "added", "new"]])
        run("record", "1", "recommended", "--evidence", "report")
        self.assertEqual(run("ingest", batch), [[1, "seen", "recommended"]])
        self.assertEqual(run("list", "--stage", "new"), [])
        self.assertEqual(run("history", "1")[0]["stage"], "recommended")
        self.assertEqual(run("report")["distinct_jobs_by_event"], {"recommended": 1})

    def test_preview_no_connection(self):
        install(self.root)
        msg = self.root / "data/demo.txt"
        msg.write_text("测试提醒", "utf-8")
        with patch.object(connect, "ROOT", self.root), patch.object(connect, "send") as send:
            with patch.object(sys, "argv", ["connect", "notify", "one", str(msg)]):
                with patch("sys.stdout", new=io.StringIO()) as output:
                    connect.main()
                    self.assertIn("PREVIEW", output.getvalue())
                sys.argv.append("--send")
                with self.assertRaises(SystemExit):
                    connect.main()
            send.assert_not_called()

    def test_outgoing_email_without_inbox_access(self):
        install(self.root)
        config = self.root / "config.json"
        settings = json.loads(config.read_text("utf-8"))
        settings["notifications"].update(email=True, email_to="recipient@example.org")
        config.write_text(json.dumps(settings), "utf-8")
        msg = self.root / "data/notice.txt"
        msg.write_text("测试提醒", "utf-8")
        args = ["connect", "notify", "event1", str(msg), "--channel", "email"]
        env = {"CAREER_SMTP_HOST": "smtp.example.org", "CAREER_SMTP_USER": "sender",
               "CAREER_SMTP_PASSWORD": "demo", "CAREER_SMTP_FROM": "sender@example.org"}
        with (patch.object(connect, "ROOT", self.root),
              patch.object(sys, "argv", args), patch("sys.stdout", new=io.StringIO()) as output,
              patch.object(connect, "credentials", return_value=env),
              patch.object(connect, "inbox") as inbox,
              patch.object(connect.smtplib, "SMTP_SSL") as smtp):
            connect.main()
            smtp.assert_not_called()
            self.assertIn("recipient@example.org", output.getvalue())
            args.append("--send")
            connect.main()
            connect.main()
            self.assertIn("skipped:sent", output.getvalue())
            inbox.assert_not_called()
            client = smtp.return_value.__enter__.return_value
            client.login.assert_called_once_with("sender", "demo")
            client.send_message.assert_called_once()
            sent = client.send_message.call_args.args[0]
            self.assertEqual(sent["To"], "recipient@example.org")
            self.assertEqual(sent["From"], "sender@example.org")
            self.assertEqual(sent.get_content().strip(), "测试提醒")


class Ledger(unittest.TestCase):
    def setUp(self):
        self.db = career.database(":memory:")
        self.addCleanup(self.db.close)
        career.ingest(self.db, [JOB], DAY)

    def test_sources_batch_and_changes(self):
        other = dict(JOB, source="外部表", url=JOB["url"] + "&utm_source=x")
        career.record(self.db, 1, "skipped", "user", DAY)
        self.assertEqual(career.ingest(self.db, [other], DAY), [[1, "seen", "skipped"]])
        self.assertEqual(career.jobs(self.db)[0]["sources"], ["官网", "外部表"])
        items = [dict(JOB, batch="春招"), dict(JOB, deadline="2030-05-01")]
        self.assertEqual(career.ingest(self.db, items, DAY),
                         [[2, "added", "new"], [1, "changed", "skipped"]])

    def test_invalid_batch_atomic(self):
        for bad in [dict(JOB, url="javascript:alert()"), {}, dict(JOB, source=3)]:
            with self.assertRaises(ValueError):
                career.ingest(self.db, [dict(JOB, ref="2"), bad], DAY)
            self.assertEqual(len(career.jobs(self.db)), 1)

    def test_progress_evidence_and_history(self):
        with self.assertRaises(ValueError):
            career.record(self.db, 1, "applied", "filled", DAY)
        self.assertEqual(career.jobs(self.db)[0]["stage"], "new")
        career.record(self.db, 1, "applied", "receipt", DAY)
        with self.assertRaises(ValueError):
            career.record(self.db, 1, "recommended", "report", DAY)
        with self.assertRaises(ValueError):
            career.record(self.db, 1, "test", "user", DAY, due="2030-04-04T14:00")
        invite = (1, "interview", "mail-1", "2030-04-04", "一面", "2030-04-08T14:00+08:00")
        career.record(self.db, *invite)
        self.assertEqual(career.record(self.db, *invite), "duplicate")
        self.assertEqual(career.record(self.db, 1, "test", "mail-2", "2030-04-03"), "history")
        self.assertEqual(career.jobs(self.db)[0]["stage"], "interview")
        with self.assertRaises(ValueError):
            career.record(self.db, 1, "applied", "user", "2030-04-04")
        career.record(self.db, 1, "interview", "user", "2030-04-05", "改期", "2030-04-09T14:00+08:00")
        summary = career.report(self.db, 2, "2030-04-05")
        self.assertEqual(summary["distinct_jobs_by_event"], {"interview": 1})
        self.assertEqual(summary["open_due"][0]["due"], "2030-04-09T14:00+08:00")
        career.record(self.db, 1, "offer", "user", "2030-04-10")
        self.assertEqual(career.report(self.db, 10, "2030-04-10")["open_due"], [])

    def test_duplicate_notification_and_unknown_delivery(self):
        with patch.object(connect, "send") as send:
            self.assertEqual(connect.notify(self.db, "1", {}, "提醒"), "sent")
            self.assertEqual(connect.notify(self.db, "1", {}, "提醒"), "skipped:sent")
            send.side_effect = TimeoutError
            with self.assertRaises(TimeoutError):
                connect.notify(self.db, "2", {}, "改期")
            self.assertEqual(connect.notify(self.db, "2", {}, "改期"), "skipped:unconfirmed")
            self.assertEqual(send.call_count, 2)


class Services(unittest.TestCase):
    def test_feishu_signature_and_response(self):
        env = {"FEISHU_BOT_WEBHOOK": "https://open.feishu.cn/open-apis/bot/v2/hook/demo",
               "FEISHU_BOT_SECRET": "demo"}
        with patch.object(connect, "build_opener") as build:
            post = build.return_value.open
            post.return_value.__enter__.return_value = io.BytesIO(b'{"code":0}')
            connect.send(env, "提醒")
            payload = json.loads(post.call_args.args[0].data)
            self.assertEqual(payload["content"]["text"], "提醒")
            self.assertTrue(payload["sign"])
            post.return_value.__enter__.return_value = io.BytesIO(b'{"code":19021}')
            with self.assertRaises(RuntimeError):
                connect.send(env, "提醒")
            with self.assertRaises(ValueError):
                connect.send({"FEISHU_BOT_WEBHOOK": "https://example.org/"}, "提醒")

    def test_imap_readonly(self):
        env = {"CAREER_IMAP_HOST": "example.org", "CAREER_IMAP_USER": "demo",
               "CAREER_IMAP_PASSWORD": "demo"}
        with patch.object(connect.imaplib, "IMAP4_SSL") as imap:
            client = imap.return_value.__enter__.return_value
            client.select.return_value = ("OK", [])
            client.uid.side_effect = [
                ("OK", [b"1 2 3"]),
                ("OK", [(b"", b"Subject: Interview\r\nMessage-ID: <3>\r\n")]),
                ("OK", [(b"", b"Subject: Newsletter\r\n")])]
            matches = connect.inbox(env, 2)
            client.select.assert_called_once_with("INBOX", readonly=True)
            self.assertEqual([m["id"] for m in matches], ["<3>"])
            for call in client.uid.call_args_list[1:]:
                self.assertIn("BODY.PEEK[HEADER.FIELDS", call.args[2])
