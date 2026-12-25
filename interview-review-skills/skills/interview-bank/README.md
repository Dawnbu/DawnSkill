# 个人面试题库

从过往真实面试中检索、归类和统计原题、追问、高频错题与已确认口播，按岗位或项目准备复习清单。

## 安装

在 DawnSkill 根目录运行以下命令。使用 Python 3.10+ 和 Git 仓库外的私人目录，已安装整包可跳过。

```sh
python -X utf8 interview-review-skills/install.py "$HOME/MyInterview" --only interview-bank
```

在 Codex 打开 MyInterview，新建会话。确认 .agents/skills/interview-bank/SKILL.md 和 .review/guide.md 存在。

## 快速上手

```text
$interview-bank 只查询最近五场真实面试中关于缓存的追问，按知识点归类，给我每道原题及出处。
```

列出各场题号、原文和共同主题。空库明确提示没有可统计记录。

## 使用限制

只查询当前工作区的指定范围。没有足够准确的时间或来源时单独说明。
