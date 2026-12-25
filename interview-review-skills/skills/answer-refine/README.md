# 面试回答优化

结合真实面试回答、简历、源码或工作记录，生成能直接说出口的个性化口播，核对个人贡献和技术细节。

## 安装

在 DawnSkill 根目录运行以下命令。使用 Python 3.10+ 和 Git 仓库外的私人目录，已安装整包可跳过。

```sh
python -X utf8 interview-review-skills/install.py "$HOME/MyInterview" --only answer-refine
```

在 Codex 打开 MyInterview，新建会话。确认 .agents/skills/answer-refine/SKILL.md 和 .review/guide.md 存在。

## 快速上手

```text
$answer-refine 帮我改成一段能直接说的回答。原题“你怎么验证的？”我当时说“跑了一下”。实际只在本地用 20 条样例回归过。
```

口播明确本地回归范围，指出仍缺什么判断标准，不编造线上效果。

## 使用限制

需要用户指定可读取的项目资料。只有题目时提供答题思路，无法核实个人经历。
