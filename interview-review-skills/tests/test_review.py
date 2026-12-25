"""Offline tests using only synthetic material and the installed command line."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PACK = Path(__file__).resolve().parents[1]


class ReviewTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.home = self.tmp / "私人工作区"
        self.tool = self.home / ".review/review.py"
        self.call(PACK / "install.py", self.home)
        self.source = self.tmp / "记录.txt"
        self.source.write_bytes("问：嗯，怎么做？答：没想好。\r\n那，失败呢？\r\n我：团队多大？".encode("utf-8-sig"))
        self.turns = [{"role": "提问", "line": 1, "id": "Q1", "topic": "缓存", "level": "一般"},
                      {"role": "回答", "line": 1, "offset": 8, "id": "Q1"},
                      {"role": "提问", "line": 2, "id": "Q1.1", "parent": "Q1"},
                      {"role": "反问", "line": 3}]
        self.case = self.home / "面试记录/第一场"

    def call(self, *args, ok=True):
        proc = subprocess.run([sys.executable, "-B", "-X", "utf8", *args], cwd=self.tmp,
                              capture_output=True, encoding="utf-8")
        self.assertEqual(proc.returncode == 0, ok, proc.stdout + proc.stderr)
        return proc.stdout if ok else proc.stderr

    def index(self, turns, ok=True, case=None):
        case = case or self.case
        (case / "分段.json").write_text(json.dumps(turns, ensure_ascii=False), "utf-8")
        return self.call(self.tool, "index", case, ok=ok)

    def test_install_select_and_protect(self):
        self.assertEqual(len(list(self.home.glob(".agents/skills/*/SKILL.md"))), 7)
        dest = self.tmp / "另一工作区"
        installer = PACK / "install.py"
        self.call(installer, dest, "--only", "interview-review")
        self.call(installer, dest, "--update")
        self.assertEqual(len(list(dest.glob(".agents/skills/*/SKILL.md"))), 1)
        (dest / "AGENTS.md").write_text("私人笔记", "utf-8")
        self.call(installer, dest, "--only", "answer-refine")
        self.assertEqual((dest / "AGENTS.md").read_text("utf-8"), "私人笔记")
        guide = dest / ".review/guide.md"
        guide.write_text("本地版本", "utf-8")
        self.assertIn("本地改动", self.call(installer, dest, "--update", ok=False))
        self.assertEqual(guide.read_text("utf-8"), "本地版本")
        self.call(installer, self.tmp, ok=False)
        repo = self.tmp / "repo"
        (repo / ".git").mkdir(parents=True)
        self.call(installer, repo / "workspace", ok=False)

    def test_original_and_resume_snapshot(self):
        resume = self.tmp / "简历.pdf"
        resume.write_bytes(b"v1")
        self.call(self.tool, "new", "第一场", self.source, "--company", "星河", "--resume", resume,
                  "--jd", self.source, "--kind", "逐字稿")
        resume.write_bytes(b"v2")
        self.call(self.tool, "new", "第一场", self.source, ok=False)
        self.assertEqual((self.case / "原始材料/简历-简历.pdf").read_bytes(), b"v1")
        self.assertEqual((self.case / "原始材料/记录.txt").read_bytes(), self.source.read_bytes())
        self.assertIn("星河", (self.case / "00-面试信息.md").read_text("utf-8"))
        self.assertIn("2\t那，失败呢？", self.call(self.tool, "lines", self.case))

    def test_turns_and_cross_case_search(self):
        for name, kind in [("第一场", "逐字稿"), ("第二场", "回忆")]:
            self.call(self.tool, "new", name, self.source, "--kind", kind)
            self.index(self.turns, case=self.case.parent / name)
        self.index(self.turns)
        rows = [json.loads(line) for line in self.call(self.tool, "bank").splitlines()]
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0]["text"], "问：嗯，怎么做？")
        self.assertEqual(rows[1]["parent"], "Q1")
        self.assertEqual(rows[1]["text"], "那，失败呢？\n")
        self.assertEqual(rows[2]["source"], "回忆")
        self.assertEqual(len(self.call(self.tool, "bank", "--query", "缓存", "--weak").splitlines()), 2)
        self.assertEqual(self.call(self.tool, "bank", "--query", "失败", "--weak"), "")
        self.assertIn("答：没想好。", (self.case / "02-真实面试问答.md").read_text("utf-8"))

    def test_reject_rewritten_and_out_of_order(self):
        self.call(self.tool, "new", "第一场", self.source)
        for bad in [{"text": "修改题目"}, {"line": 0}, {"line": 2}, {"offset": 8},
                    {"offset": -2}, {"parent": "Q1.1"}, {"role": "模拟"}, {"level": "通过"}]:
            self.index([{**self.turns[0], **bad}, *self.turns[1:]], ok=False)
        self.index(self.turns + [self.turns[0]], ok=False)
        self.index([*self.turns[:2], {**self.turns[2], "id": "Q1"}], ok=False)
        self.assertFalse((self.case / "02-真实面试问答.md").exists())
        self.assertEqual(self.call(self.tool, "bank"), "")

    def test_detect_modified_files(self):
        self.call(self.tool, "new", "第一场", self.source)
        self.index(self.turns)
        qa = self.case / "02-真实面试问答.md"
        qa.write_text("个人笔记", "utf-8")
        self.index(self.turns, ok=False)
        self.assertEqual(qa.read_text("utf-8"), "个人笔记")
        self.call(self.tool, "bank", ok=False)
        (self.case / "01-原始逐字稿.md").write_text("有修改", "utf-8")
        self.assertIn("已改变", self.call(self.tool, "lines", self.case, ok=False))

    def test_failed_import_leaves_no_case(self):
        audio = self.tmp / "音频.wav"
        audio.write_bytes(b"empty")
        self.assertIn("--model", self.call(self.tool, "new", "第一场", audio, ok=False))
        self.assertIn("缺少", self.call(self.tool, "audio", audio, "--model", self.tmp, ok=False))
        self.source.write_text("  ", "utf-8")
        self.call(self.tool, "new", "第一场", self.source, ok=False)
        self.call(self.tool, "new", "../跳出", self.source, ok=False)
        self.assertEqual(list(self.case.parent.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
