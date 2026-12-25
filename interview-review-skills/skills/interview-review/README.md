# 面试深度复盘

复盘已结束的真实面试，逐题诊断回答、追问、知识漏洞与简历风险。用户给录音或文本要求完整复盘时从这里开始。

## 安装

在 DawnSkill 根目录运行以下命令。使用 Python 3.10+ 和 Git 仓库外的私人目录，已安装整包可跳过。

```sh
python -X utf8 interview-review-skills/install.py "$HOME/MyInterview" --only interview-review
```

在 Codex 打开 MyInterview，新建会话。确认 .agents/skills/interview-review/SKILL.md 和 .review/guide.md 存在。

## 快速上手

```text
$interview-review 只在聊天里复盘。面试官：缓存怎么失效？我：加了 TTL。面试官：写入之后呢？我：没考虑过。
```

区分过期与写入后的数据一致性，指出追问暴露的缺口，不虚构项目已上线的方案。

## 使用限制

仅有题单时可以分析考点，没有回答证据时不会推算个人表现或通过率。
