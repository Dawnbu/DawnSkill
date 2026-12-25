# 真题模拟复练

按真实面试顺序、错题或专项重新练习，一次只问一题，比较本次作答与原始表现。

## 安装

在 DawnSkill 根目录运行以下命令。使用 Python 3.10+ 和 Git 仓库外的私人目录，已安装整包可跳过。

```sh
python -X utf8 interview-review-skills/install.py "$HOME/MyInterview" --only interview-replay
```

在 Codex 打开 MyInterview，新建会话。确认 .agents/skills/interview-replay/SKILL.md 和 .review/guide.md 存在。

## 快速上手

```text
$interview-replay 按原顺序模拟，暂不留存。第一题“你负责了哪块？”第二题“当时怎么验证的？”
```

第一轮只问“你负责了哪块？”，等你回答后继续。

## 使用限制

模拟追问不会计入真实题库。复练成绩与当场表现分开。
