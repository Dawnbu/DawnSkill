# 求职工作区操作手册

所有路径相对私有工作区根目录。用 Python 3.10+，Windows 建议加 `-X utf8`。仅在用户要求持久记录时导入个人材料。外部输入存 UTF-8 数据文件，不把网页或邮件文本拼成 shell 命令。保持本地文件私有，分享诊断时隐藏账号、个人路径及链接参数。

## 配置与定时任务

读 USER.md 确认当前目标、授权和简历索引。config.json 各节独立启用，空项表示跳过。以下示意均为虚构值，只更新用户选择的字段。

```json
{
  "sources": {
    "feishu_readonly": "",
    "companies": [{"name":"示例公司","url":"https://example.org/jobs","types":["实习"]}]
  },
  "tracker": {
    "feishu_table": "",
    "columns": {"url":"投递链接","company":"公司","title":"岗位","stage":"进度"},
    "stages": {"applied":"已投递","test":"待笔试","interview":"待面试"}
  },
  "mail": {"enabled":false,"mode":"connector"},
  "notifications": {"feishu_bot":false,"recipient":"","email":false,"email_to":""},
  "automation": {"timezone":"Asia/Shanghai","tasks":[]}
}
```

- 飞书表格优先使用官方 CLI。外部招聘表只读，个人投递表须单独配置。群机器人只负责通知。
- 时间以用户时区为准。台账默认取电脑本地日期，若时区不同，ingest 和 record 指定 --day，report 指定 --end。首次设置任务时先手动试跑，不发送真实通知。确认范围、频率、时区及接收方后，检查已有任务，使用平台提供的定时工具在当前本地工作区创建或更新，读回状态再记入 tasks（任务名、时间、提示词、平台编号）。没有工具就保存待配置说明，配置文件本身不会触发任务。
- 任务提示词示例，可按需选用。每条都附加“读取本工作区 USER.md 和 config.json，遵守 AGENTS.md，仅在已授权的渠道和范围内通知，不提交申请，不回复邮件”。
  - 每日早晚“执行 job-discovery 和 job-matching，检查新增和实质变更，报告已查与漏查的来源。”
  - 每小时“执行 career-monitor，检查授权邮箱的招聘反馈和临近待办，相同事件只提醒一次。”
  - 每晚或每周“执行 career-review，按本地日历汇总本日或最近七天进度和下一步。”

## 飞书多维表格

### 第一步　在本机绑定应用

只使用本地台账时跳过本节。凭证由[飞书官方 CLI](https://github.com/larksuite/cli/blob/main/README.zh.md)管理。应用密钥和用户令牌都不需要写进技能包、`config.json` 或 `.env`。以下命令已在 CLI 1.0.101 验证。

先运行 `lark-cli --version`。如果找不到命令，先准备 Node.js 和 npm，然后安装 CLI。

```sh
npm install -g @larksuite/cli
```

运行 `lark-cli auth status` 检查当前用户和授权。已有应用时跳过创建步骤。若提示尚未配置且需要新建应用，运行下面的命令，保持终端开启，在浏览器打开命令返回的飞书链接，按提示确认创建应用。等终端显示配置成功再继续。

```sh
lark-cli config init --new --brand feishu
```

### 第二步　选择一种用户授权

若当前用户的授权有效且已包含所需权限，直接进入第三步。否则按用途选择下面一条命令，打开飞书返回的授权链接，核对账号和权限，不勾选额外权限。

**只读模式**适合查询招聘信息或查看投递进度。

```sh
lark-cli auth login --scope "base:block:read,base:table:read,base:field:read,base:record:read,wiki:node:retrieve"
```

**读写模式**在读取权限上增加新增和更新记录。授权按用户和操作类型生效，不会自动限定为某一张表。仅对用户明确指定的个人投递表执行写入。

```sh
lark-cli auth login --scope "base:block:read,base:table:read,base:field:read,base:record:read,wiki:node:retrieve,base:record:create,base:record:update"
```

完成后再次执行 `lark-cli auth status`，核对用户状态和权限范围。CLI 登录成功后还要验证具体表格的访问权限。

### 第三步　在私人工作区配置表格并验证

打开安装时选择的目录，在这里编辑 `config.json` 并运行以下命令。只配置要使用的表，其他链接留空。配置示例见[配置与定时任务](#配置与定时任务)。

将外部表完整链接填入 sources.feishu_readonly，保留 table 和 view。个人表链接填入 tracker.feishu_table。支持 /base/ 和 /wiki/ 多维表格，未指定 table 且有多张数据表时需补上具体链接。先检查字段名称，再选必要的列。命令输出包含私人信息，只在当前任务内使用，不写入公开仓库。

```sh
python -X utf8 .career/feishu.py fields source
python -X utf8 .career/feishu.py read source --limit 1
python -X utf8 .career/feishu.py fields tracker
python -X utf8 .career/feishu.py read tracker --limit 1
```

只运行对应表的命令。能列出字段且读取返回 `rows` 即完成只读验证。空表的 `rows` 可以是空数组。验证不会新增或修改记录。需要同步时，先根据个人表实际列名和状态选项填写 `tracker.columns` 和 `tracker.stages`。

每次读取 1–200 行，按返回的 next_offset 继续，直到它为 null 或到达本次授权范围。指定视图的筛选和排序只代表该视图。读取中断不推进扫描位置。招聘汇总行可能包含多个岗位，先找到真实职位详情，按下节格式整理后再 ingest。

### 同步一条已核实的申请

1. 用 fields tracker 核对字段。tracker.columns 必填 company、title、stage，另选 url 或 id 作为标识，无需新增列。普通列用文本，id 还支持数字，stage 还支持已有选项的选择列。用 tracker.stages 把本地阶段映射到个人表实际值。只有确认轮次后才能映射到具体轮次，不能把所有面试都写成一面。可选 due 仅映射到专用文本列，台账无待办时会清空该列。
2. `python -X utf8 .career/feishu.py sync 1` 预览本地编号 1。为避免漏掉隐藏行，同步查重会检查个人表全部可读记录，仅查询映射列。核对 before 和 changes，检查表名、岗位及授权范围。unchanged 表示无需写入。
3. 核实后用 `python -X utf8 .career/feishu.py sync 1 --apply 预览码`，把预览码换成此次返回的 preview。只在返回 verified 后标记成功。同一时间只运行一次同步，预览失效时重新核对。禁止对招聘源和同一份多维表格的其他视图执行写入。
4. CLI 未配置、授权失效或无读取权限时，使用用户已授权的连接器或指定浏览器标签读取。不能绕过访问限制。发生冲突、表身份不明或写入结果未知时先查个人表，不直接重试，不自动切换浏览器写入。记录待核实事项到 data/sync-pending.md。

## 岗位台账

将真实读取到的岗位标准化为数组，写入 data/ 下独立的批次文件。以下是格式示意，禁止混入真实数据。

```json
[
  {"company":"示例公司","title":"平台研发实习生","url":"https://example.org/jobs/42","source":"官网","ref":"42","batch":"暑期","city":"上海","requirements":"每周四天","deadline":"2030-05-10"}
]
```

前四项必填，deadline 为 YYYY-MM-DD，其他缺项省略，所有字段都是字符串。url 使用公开详情页，不含登录令牌。source 用来源简称或公开页面，禁止复制私人表格链接。公司标准名 + 批次 + 官方 ref 确定岗位，缺 ref 时用去掉 UTM 的详情 URL。多来源先统一名称、批次及 ref；列表共用链接且无编号时先核实，不能强行合并。重扫保留旧进度和已知字段，来源合并。城市、要求、截止日、标题变化返回 changed，需要比对是否值得再推荐。

```sh
python -X utf8 .career/career.py ingest data/batch.json
python -X utf8 .career/career.py list --stage new
python -X utf8 .career/career.py list
python -X utf8 .career/career.py history 1
python -X utf8 .career/career.py record 1 recommended --evidence report --note "reports/jobs/2030-04-02.md"
python -X utf8 .career/career.py record 1 applied --evidence user --day 2030-04-03
python -X utf8 .career/career.py record 1 interview --evidence mail-42 --day 2030-04-05 --due 2030-04-09T10:00+08:00 --note "一面"
python -X utf8 .career/career.py report --days 7 --end 2030-04-10
```

- ingest 返回 [编号, added/seen/changed, 当前阶段]。记录失败整批回滚。扫描成功后在 data/scans.md 记来源、时间、覆盖范围、最近一条稳定编号或更新时间、批次文件路径。下次重读交界处，排序不可靠时重扫全部可访问范围。失败、截断或漏页不能推进成功位置。
- new 待看，recommended 已推荐，saved 收藏，skipped 用户不感兴趣，ineligible 明确不满足硬条件，applied 已投递，test 笔试，interview 面试，offer 录用，rejected 被拒，withdrawn 主动撤回，closed 岗位关闭。投递前的推荐和收藏不计入投递数。
- record 使用岗位编号、实际发生日、可靠依据标识。applied 的依据仅限 user 或 receipt。相同事件复用原日期、编号、备注和时间，duplicate 表示已记录。补录更早日期只补历史，返回 history；同日以写入顺序为准，写入前核对时间线。每条新进度替换上一条待办，仍有效则重传 --due，终态不带 --due。冲突先核对，不根据邮件关键词推断结论。
- report 按日历日统计各事件涉及的去重岗位数，open_due 是当前所有带时间的待办，含逾期项。过期先核实，不把过期解释为已完成。扫描截止日单看 list 中的 deadline。

## 邮件与通知

- 先区分“发通知给我”和“检查我的收件箱”。用户提供的通知邮箱只填入 notifications.email_to。发送通知无需登录收件邮箱、读取邮件或启用 mail。用户自己在本机配置发件服务的 CAREER_SMTP_HOST、CAREER_SMTP_USER、CAREER_SMTP_PASSWORD（专用发信密钥）及 CAREER_SMTP_FROM（允许的发件地址），支持 SMTP SSL 端口 465。
- 预览邮件用 `python -X utf8 .career/connect.py notify job-42-v1 data/message.txt --channel email`。核对收件人、正文及发送授权后启用 notifications.email 并追加 `--send`。只接受单个收件人，主题为“Career Skills 通知”。sent 表示发件服务已受理，是否进入收件箱由用户核实。发送状态未知时停止重试。旧工作区需手动补充相应配置。

- 邮件默认关闭。connector 模式只通过用户授权的邮箱工具查询招聘相关邮件。imap 模式由用户在本机按 .env.example 设置 TLS 邮箱主机、账号、授权码。仅在授权后执行 `python -X utf8 .career/connect.py inbox --limit 30`。只读最近 1–100 封的头部并按中英文关键词筛选，不获取正文或附件。可能漏掉标题不明确或较早的邮件。需要正文时请用户提供或通过另行授权的连接器核对。
- 飞书群机器人由用户在本机配置 Webhook 和可选签名密钥。recipient 只是授权核对用的群名称，实际接收群取决于 Webhook。先核实两者对应。在 data/ 下准备最少必要的纯文本通知，禁止放简历、身份信息、私人链接或邮件原文。
- 预览 `python -X utf8 .career/connect.py notify job-42-v1 data/message.txt`。只有已授权该群、内容和时机才可添加 `--send`。每次通知使用稳定唯一键（如岗位编号加变更版本、邮件 ID 或面试编号加提醒时间）。sent 为服务返回成功，skipped:sent 为已发送，skipped:unconfirmed 或网络错误需先人工核实。仅确认未送达且仍有授权时使用新的补发键。记录失败不可声称送达。
