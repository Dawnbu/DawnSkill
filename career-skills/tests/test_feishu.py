import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime import feishu as fs


class Feishu(unittest.TestCase):
    def setUp(self):
        self.config = {
            "sources": {"feishu_readonly": "https://demo.feishu.cn/base/External?view=vewDemo"},
            "tracker": {"feishu_table": "https://demo.feishu.cn/wiki/Private",
                        "columns": {"company": "公司", "title": "岗位", "url": "链接", "stage": "状态"},
                        "stages": {"applied": "已投递", "test": "笔试"}}}
        self.job = dict(company="示例", title="研发", url="https://example.org/1", stage="applied")
        self.rows = {}
        self.writes = []
        self.fail = False
        self.mock = self.enter_cli()

    def enter_cli(self):
        mocked = patch.object(fs, "cli", side_effect=self.respond)
        self.addCleanup(mocked.stop)
        return mocked.start()

    def respond(self, command, *args):
        if command == "url-resolve":
            if "/wiki/" in args[1]:
                return {"resource_type": "bitable", "base_token": "private"}
            return {"resource_type": "bitable", "base_token": "external",
                    "table_id": "tblDemo", "view_id": "vewDemo"}
        if command == "table-list":
            return {"tables": [{"id": "tblPersonal"}]}
        if command == "field-list":
            return {"fields": [{"name": name, "type": "text"} for name in ("公司", "岗位", "链接")]
                    + [{"name": "状态", "type": "select", "options": [{"name": "已投递"}, {"name": "笔试"}]}]}
        if command == "record-list":
            keys = list(self.config["tracker"]["columns"].values())
            offset = int(args[args.index("--offset") + 1])
            ids = list(self.rows)[offset:offset + 1]
            return {"fields": keys, "record_id_list": ids, "has_more": offset + 1 < len(self.rows),
                    "data": [[self.rows[r][k] for k in keys] for r in ids],
                    "query_context": {"record_scope": "view_filtered_records" if "--view-id" in args
                                      else "all_records"}}
        self.assertEqual(command, "record-upsert")
        self.assertEqual(args[:4], ("--base-token", "private", "--table-id", "tblPersonal"))
        if "--dry-run" not in args:
            rid = args[args.index("--record-id") + 1] if "--record-id" in args else "rec1"
            data = json.loads(args[args.index("--json") + 1])
            self.writes.append(data)
            self.rows.setdefault(rid, {}).update(data)
            if self.fail:
                raise ValueError("timeout")
        return {}

    def test_preview_create_update_and_retry(self):
        preview = fs.sync(self.config, self.job)
        self.assertEqual(preview["action"], "create")
        self.assertEqual(self.writes, [])
        self.assertEqual(fs.sync(self.config, self.job, preview["preview"])["action"], "verified")
        self.assertEqual(fs.sync(self.config, self.job)["action"], "unchanged")
        self.job["stage"] = "test"
        preview = fs.sync(self.config, self.job)
        self.assertEqual(preview["action"], "update")
        fs.sync(self.config, self.job, preview["preview"])
        self.assertEqual(self.writes[1], {"状态": ["笔试"]})
        self.assertEqual(len(self.rows), 1)

    def test_duplicate_on_second_page(self):
        values = {"公司": "示例", "岗位": "研发", "链接": self.job["url"], "状态": ["笔试"]}
        self.rows.update(rec1=values, rec2=values)
        with self.assertRaisesRegex(ValueError, "重复"):
            fs.sync(self.config, self.job)
        self.assertFalse(self.writes)

    def test_refuse_source_alias_and_stale_preview(self):
        preview = fs.sync(self.config, self.job)
        self.job["title"] = "另一个岗位"
        with self.assertRaisesRegex(ValueError, "预览"):
            fs.sync(self.config, self.job, preview["preview"])
        self.config["tracker"]["feishu_table"] = "https://demo.feishu.cn/base/External"
        with self.assertRaisesRegex(ValueError, "只读"):
            fs.sync(self.config, self.job)
        self.assertFalse(self.writes)

    def test_uncertain_result_not_resent(self):
        self.fail = True
        preview = fs.sync(self.config, self.job)
        with self.assertRaisesRegex(ValueError, "未确认"):
            fs.sync(self.config, self.job, preview["preview"])
        self.assertEqual(fs.sync(self.config, self.job)["action"], "unchanged")
        self.assertEqual(len(self.writes), 1)

    def test_view_preserved(self):
        info = fs.resolve(self.config["sources"]["feishu_readonly"])
        fs.page(fs.table_args(info), 0, 10, view=info["view_id"])
        self.assertEqual(self.mock.call_args.args[-2:], ("--view-id", "vewDemo"))
        with self.assertRaisesRegex(ValueError, "视图"):
            fs.resolve("https://demo.feishu.cn/base/External?view=vewOther")

    def test_unmapped_select_and_unconfirmed_stage(self):
        for stage in ("interview", "recommended"):
            self.job["stage"] = stage
            with self.assertRaises(ValueError):
                fs.sync(self.config, self.job)
        self.assertFalse(self.writes)


class Cli(unittest.TestCase):
    def test_missing_cli_and_auth_error(self):
        with patch("shutil.which", return_value=None), self.assertRaisesRegex(ValueError, "未安装"):
            fs.cli("table-list")
        failure = json.dumps({"ok": False, "error": {"subtype": "token_expired", "message": "private"}})
        with patch("shutil.which", return_value="/bin/lark-cli"), patch("subprocess.run") as run:
            run.return_value = subprocess.CompletedProcess([], 1, stdout=failure)
            with self.assertRaisesRegex(ValueError, "token_expired") as err:
                fs.cli("table-list")
            self.assertNotIn("private", str(err.exception))
            self.assertIn("user", run.call_args.args[0])
