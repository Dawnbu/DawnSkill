# 辅助网申 · `application-assistant`

用户已经登录并指定招聘网站页面后，按确认过的个人资料协助填写网申、上传指定简历和检查表单，始终由本人提交。

## 使用前准备

已登录的指定招聘标签、目标岗位、确认过的资料和浏览器操作能力。

## 安装

已装完整的 [Career Skills](../../README.md) 可以直接使用。只需要本技能时，把下面这段发给 Codex。

```text
从 https://github.com/Dawnbu/DawnSkill 的 main 分支获取 career-skills。
在仓库外的私人求职目录安装 application-assistant，用 install.py 的 --only application-assistant 选项。
保留我已有的资料和配置，检查 .agents/skills/application-assistant/SKILL.md 是否存在。
```

在 Codex 中打开安装目录，新建会话，用 `$application-assistant` 加上请求试用。单独安装也会创建公用的空白档案和台账工具，其他技能可稍后补装。

## 快速上手

> 我已登录招聘页，帮我按指定的研发版简历填写基本资料。先别上传，停在提交前。

只检查和填写已授权字段，列出需要确认的内容，最终提交留给你。

## 更多用法

> 只检查这页自动解析出来的教育经历是否正确，不要修改。

## 常见问题

**网站要求短信验证怎么办？**

由你在原页面完成验证，再继续。助手不会要求你把验证码发到聊天里。

更多配置与权限说明见[工作区操作手册](../../runtime/guide.md)。
