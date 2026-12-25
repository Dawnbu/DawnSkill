# 简历助手 · `resume-assistant`

为求职工作区管理简历版本、针对具体岗位挑选简历、核对经历证据及定向调整简历。

## 使用前准备

简历文件或文本。针对性调整还需目标岗位要求。

## 安装

已装完整的 [Career Skills](../../README.md) 可以直接使用。只需要本技能时，把下面这段发给 Codex。

```text
从 https://github.com/Dawnbu/DawnSkill 的 main 分支获取 career-skills。
在仓库外的私人求职目录安装 resume-assistant，用 install.py 的 --only resume-assistant 选项。
保留我已有的资料和配置，检查 .agents/skills/resume-assistant/SKILL.md 是否存在。
```

在 Codex 中打开安装目录，新建会话，用 `$resume-assistant` 加上请求试用。单独安装也会创建公用的空白档案和台账工具，其他技能可稍后补装。

## 快速上手

> 我有平台研发版和业务开发版两份简历。这个岗位主要做内部开发平台，帮我对照实际内容选一份，不改文件。

得到建议使用的版本、对应经历和不足。两份文件均保留。

## 更多用法

> 只把这段实习经历改成适合数据平台岗位的表达，列出修改理由。

## 常见问题

**版本很多，怎么避免传错？**

可以指定这次使用的文件名。助手会核对文件，未经要求不会把它设成默认版本。

更多配置与权限说明见[工作区操作手册](../../runtime/guide.md)。
