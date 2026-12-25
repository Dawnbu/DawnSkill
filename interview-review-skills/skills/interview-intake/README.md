# 面试档案管理

为一次真实面试登记公司、岗位、日期时间、轮次，绑定投递简历、JD 和项目证据，或补充后续结果。

## 安装

在 DawnSkill 根目录运行以下命令。使用 Python 3.10+ 和 Git 仓库外的私人目录，已安装整包可跳过。

```sh
python -X utf8 interview-review-skills/install.py "$HOME/MyInterview" --only interview-intake
```

在 Codex 打开 MyInterview，新建会话。确认 .agents/skills/interview-intake/SKILL.md 和 .review/guide.md 存在。

## 快速上手

```text
$interview-intake 只登记，不落盘。星河科技后端二面，12 月 25 日下午，面试结果还没出，简历晚点给。
```

返回场次信息，简历待补，结果待反馈。时间精度保持到用户给出的范围。

## 使用限制

原始材料缺失时只能登记待办。未指定的简历或求职工作区不会自动读取。
