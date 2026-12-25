# Career Skills · Codex 个人求职助手

把一个本地目录交给 Codex，用它持续跟进求职。从早上找岗位、晚上填网申，到几周后准备面试，都可以在同一份档案和投递记录上继续。

> **你决定投哪里，亲自登录和提交。** 助手可以找机会、核对条件、填表、记录进度和提醒你。默认不发消息，不开启任何定时任务。

## 一天里可以这样用

| 你对 Codex 说 | 助手会做什么 |
| --- | --- |
| 今天有值得投的岗位吗？ | 检查你选择的来源，去重后给出理由、风险、截止日期和直达链接 |
| 我只能每周到岗三天，哪几个还合适？ | 分清硬条件与加分项，列出还要核实的问题 |
| 我登录好了，用研发版简历填当前这份网申 | 核对公司与岗位，填入已确认内容，停在需要你决定的地方 |
| 这个岗位我提交成功了 | 记录时间与依据，按授权同步你的管理表 |
| 下周要面试了，帮我看看当时投的什么版本 | 结合投递记录和简历索引还原当时的材料，找不到版本时找你确认 |
| 最近两周进展怎么样？ | 按岗位去重统计，区分本期新投和早期投递收到的反馈 |

## 安装

准备好 Codex、Python 3.10 或更高版本，以及一个**在 Git 仓库之外**的本地私人目录。支持 Windows、macOS 和 Linux 的 Python 路径写法，当前离线测试环境为 Windows。核心脚本只用标准库，无需模型 API 密钥。浏览器、邮件和通知能力按需启用。

### 交给 Codex 安装

复制下面的提示词。目标目录可以换成你指定的位置。

```text
请从 https://github.com/Dawnbu/DawnSkill 的 main 分支获取 career-skills。
阅读包内 README.md，检查 Python 版本，在我主目录下的 MyCareer 安装整包。
用 career-skills/install.py 创建独立工作区，不覆盖其他目录，不启用外部服务。
安装后核对 .career/installed.json 和九份 SKILL.md，运行本地台账 list 检查。
告诉我应该在 Codex 中打开哪个目录，以及第一句该说什么。
```

### 手动安装

已下载本仓库时，直接在 DawnSkill 根目录运行最后一行。下列命令适用于 PowerShell 和使用 `$HOME` 的 shell。若 Python 命令名是 `python3`，请对应替换。

```sh
git clone https://github.com/Dawnbu/DawnSkill.git
cd DawnSkill
python -X utf8 career-skills/install.py "$HOME/MyCareer"
```

想先试用一部分，可以改用下面这条。单项安装同样包含共享工具与空白档案。没装初始化技能时可直接编辑 USER.md 和 config.json。

```sh
python -X utf8 career-skills/install.py "$HOME/MyCareer" --only career-setup job-discovery job-matching
```

在 Codex 中打开 **MyCareer**，新建会话。技能安装在工作区的 [`.agents/skills/`](https://developers.openai.com/codex/skills/) 下，不修改其他工作区的同名技能。

## 快速上手

### 1. 先告诉助手你要找什么

> 帮我初始化求职工作区。我在上海找后端实习，每周能去三天。我会自己选岗位和提交，先在本地记录，不接邮箱和飞书。

助手会把确认过的目标写进 USER.md。可以稍后给它简历、招聘官网清单和想排除的公司。工作区内交给助手筛选的真实岗位清单默认持续跟踪，想临时比较时加一句“只分析，不留存”。

### 2. 用一条不入库的请求试用

> 只做模拟，不联网也不留存。甲岗位要求一周四天，乙岗位要求三天、会 Go 优先。我每周能去三天，没写过 Go。告诉我该先看哪一个。

预期会指出甲的出勤要求有冲突，乙符合已知出勤要求，并把 Go 经验列为加分项。示例不会污染真实记录。

### 3. 开始跟进真实机会

> 这是我整理的几条官网岗位链接。帮我核对招聘批次和截止时间，推荐值得投的岗位，记录已经看过的机会。下次只告诉我新增和实质变化。

换一个会话后，可以说“上次有哪些岗位还没投？”后续请求都在这个目录继续。若要设置扫描时间、接入邮箱或同步飞书，参阅[工作区操作手册](runtime/guide.md)。

## 技能清单

- [初始化求职工作区 · `career-setup`](skills/career-setup/README.md)　在 Codex 中首次建立私人求职档案，或调整目标、简历索引、招聘来源、飞书、邮箱和定时任务时使用。
- [岗位发现 · `job-discovery`](skills/job-discovery/README.md)　从已配置的企业招聘官网、只读飞书汇总表或用户提供的清单发现新岗位，增量扫描、追踪变化并去重。
- [岗位匹配 · `job-matching`](skills/job-matching/README.md)　根据求职目标、简历和招聘要求筛选职位，解释适配度、排序并推荐值得投递的岗位。
- [简历助手 · `resume-assistant`](skills/resume-assistant/README.md)　为求职工作区管理简历版本、针对具体岗位挑选简历、核对经历证据及定向调整简历。
- [辅助网申 · `application-assistant`](skills/application-assistant/README.md)　用户已经登录并指定招聘网站页面后，按确认过的个人资料协助填写网申、上传指定简历和检查表单，始终由本人提交。
- [投递管理 · `application-tracker`](skills/application-tracker/README.md)　登记已确认的投递、笔试、面试、录用及拒信，查询某次申请的时间线、待办，按授权同步个人飞书表。
- [面试助手 · `interview-assistant`](skills/interview-assistant/README.md)　针对已经选择的职位或面试轮次准备问题、进行逐题模拟，记录面试反馈和复练计划。
- [招聘邮件与提醒 · `career-monitor`](skills/career-monitor/README.md)　检查招聘反馈和笔面试待办，按用户配置预览或发送飞书群及邮件提醒。
- [求职复盘 · `career-review`](skills/career-review/README.md)　根据工作区记录制作求职日报、周报或指定周期的复盘，分析求职进度、瓶颈和可执行的改进措施。

## 资料保存在哪里

| 位置 | 保存内容 |
| --- | --- |
| `USER.md` | 求职目标、限制条件、简历索引、通知权限 |
| `profile/` | 用户选择保存的简历、可复用的网申答案 |
| `config.json` | 招聘来源、服务开关、个人表格映射及计划 |
| 本机环境变量或 `.env` | 发信密钥、可选的收件授权码、机器人 Webhook 等凭证 |
| `data/` | SQLite 台账、岗位批次文件、扫描进度和待核实记录 |
| `knowledge/`、`reports/` | 网申经验、面试复盘、岗位清单、日报和周报 |
| `.agents/skills/`、`.career/` | 本工作区的技能、配套工具和操作手册 |

工作区本地文件没有额外加密，请用自己能控制访问权限的目录，别把整个目录上传到 GitHub。交给 Codex 处理的内容仍受所用服务的数据处理规则约束。配置飞书同步、浏览器填表或通知后，相应信息会按授权发送到目标服务。

## 可选服务与边界

| 功能 | 需要的条件 | 没配置时 |
| --- | --- | --- |
| 官网及飞书招聘汇总表 | 官网通过网页读取，飞书优先使用官方 CLI 读取指定视图，外部表只读 | 可提供链接、文本或导出清单 |
| 个人飞书管理表 | 通过官方 CLI 查重、预览、按授权新增或更新，写后回读 | 本地台账继续工作 |
| 招聘邮件 | 已授权的邮箱工具或 IMAP，只读脚本筛选最近邮件头 | 可手动提供通知内容 |
| 邮件提醒 | 独立的 SMTP 发件服务（SSL 465）及一个收件地址，不需要访问收件箱 | 只预览，不发送 |
| 飞书群提醒 | [群机器人](https://open.feishu.cn/document/client-docs/bot-v3/add-custom-bot?lang=zh-CN) Webhook 和可选签名，另需发送授权 | 只在会话中预览 |
| 定时任务 | [Codex 本地定时能力](https://developers.openai.com/codex/app/automations/)，运行时保持电脑和桌面应用开启 | 随时可手动运行 |

首次接入请看[飞书多维表格配置](runtime/guide.md#飞书多维表格)。飞书 CLI 不可用时可通过已授权的连接器或指定浏览器标签读取。若写入结果不确定，先查表核实，不切换渠道重复写入。遇到权限限制或页面不完整时，助手会列出未查到的范围。

## 更新与排查

拿到新版代码后，在 DawnSkill 根目录执行下面的命令。更新只处理已安装的技能及运行工具，保留原来的个人文件和配置。检测到受管理文件有本地修改会停下，先比较并备份再处理。要补装技能，使用上面的 `--only` 命令并列出新增项。

```sh
python -X utf8 career-skills/install.py "$HOME/MyCareer" --update
```

- **没有看到技能**　检查 Codex 打开的是 MyCareer，确认 `.agents/skills/技能名/SKILL.md` 存在。新建会话并输入 `$career-setup` 试用，必要时重启 Codex。
- **提示目录不合适**　首次选择空目录或新路径。不要清空已有求职文件，可以在新工作区引用原始材料。
- **只想检查台账**　在 MyCareer 运行 `python -X utf8 .career/career.py list`，首次返回空数组属于正常情况。

维护者在 DawnSkill 根目录运行 `python -B -X utf8 -m unittest discover -s career-skills/tests -v` 可执行离线测试。测试使用临时工作区和模拟服务。
