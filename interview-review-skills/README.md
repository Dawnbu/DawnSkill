# Interview Review Skills · AI 个人面试复盘助手

把面试录音或一段文字交给 Codex，回看面试官具体问了什么、自己怎么答、追问从哪里开始。可以只整理原始问答，也可以结合当时投递的简历做逐题复盘，准备下一轮。

**保留原话是默认行为。** 脚本从逐字稿截取发言，题目概括、建议口播和模拟追问单独存放。转写可能听错，回忆和会议摘要也可能漏掉细节，助手会标明材料来源和需要核对的位置。

## 安装

准备 Codex、Python 3.10+，以及 Git 仓库外的私人目录。文本流程的本地工具只用 Python 标准库，语义判断和复盘写作由 Codex 完成。无需安装 Career Skills。

在 DawnSkill 根目录运行以下命令。也可以直接让 Codex 执行。

```sh
python -X utf8 interview-review-skills/install.py "$HOME/MyInterview"
```

在 Codex 中打开 **MyInterview**，新建会话。确认 `.review/installed.json` 中有七项，`.agents/skills/` 下各有一份 SKILL.md。执行 `python -X utf8 .review/review.py bank` 检查题库，首次使用成功时没有输出。

按需安装可以在安装命令末尾加 `--only interview-transcribe interview-review`。后续再装其他技能会保留已有项。更新使用 `--update`，默认更新已安装项，发现受管理文件有本地修改会停止。个人资料与 AGENTS.md 不由更新命令覆盖。

## 快速上手

### 先试用一段文本

```text
$interview-review 只在聊天里复盘这段示例，不留存。星河科技后端一面。
面试官：嗯，你这个，为什么要用缓存啊？
我：读得多。
面试官：那，写完之后呢？
我：只设了过期时间。
面试官：那过期之前是不是会读到老数据？
```

预期能看到一条主问和两条真实追问，保留“那，写完之后呢？”的原文。助手会说明过期前的数据一致性风险，最后一题没有记录到回答，应标待评。不会把示范方案写成你的项目经历。

### 用自己的材料正式复盘

```text
这是星河科技 AI 应用开发实习技术二面，12 月 25 日下午。
附件有当时投递的简历、JD 和会议逐字稿。请完整复盘并归档。
重点看看面试官为什么一直追问我的第二个项目，结合我指定的项目文档给出口播。
```

可以只给录音或文本，公司、岗位、时间、轮次、结果和简历都能后补。已转写文本推荐 UTF-8 的 txt、md、srt、vtt。PDF、Word 简历和截图由助手按可用能力读取。用户只记得几道题时，标为回忆题，缺失的回答不评分。

### 使用录音

可输入 WAV、MP3、M4A 等。先按[本地录音配置](runtime/guide.md#本地录音)准备独立 Python 环境和本地多语言模型，也可以使用自己已有的转写文本。安装技能包不会安装音频依赖或下载模型。

```text
$interview-transcribe 这是面试.m4a，模型在 D:/Models/whisper。
只做转写和真实问答整理，听不清或分不出说话人的地方给我时间点，先不要分析。
```

工具在本地 CPU 转写，输出时间段。助手依靠对话内容和已有标签区分说话人，无法保证多人录音逐字准确。脚本没有内置云端转写接口。音频录入会保留一份原件，若只想临时分析请明确说“不留存”。该选项控制工作区归档，无法改变所使用的 AI 客户端的数据处理方式。

## 技能清单

| 技能 | 可以直接对 Codex 说 |
| --- | --- |
| [面试档案管理 · interview-intake](skills/interview-intake/README.md) | 补录技术二面结果，帮我确认这场用的是哪份简历 |
| [面试转写与还原 · interview-transcribe](skills/interview-transcribe/README.md) | 只整理问答，保留所有追问、打断和提示 |
| [面试深度复盘 · interview-review](skills/interview-review/README.md) | 结合这次投的简历，逐题分析我的回答和简历风险 |
| [回答优化 · answer-refine](skills/answer-refine/README.md) | 对照我给的源码，把 Q3 改成一分钟能说完的回答 |
| [分析报告 · interview-report](skills/interview-report/README.md) | 明天二面，按优先级列出今晚要补的三个问题 |
| [个人题库 · interview-bank](skills/interview-bank/README.md) | 最近五场关于 Agent 的问题，哪些我反复没答好？ |
| [真题复练 · interview-replay](skills/interview-replay/README.md) | 原顺序重放上次的追问，一次一题，最后再点评 |

## 打开复盘结果

完整复盘放在 `面试记录/日期_公司_岗位_轮次/`。先看 **05 面试总结报告**，再按题号回到 **02 真实面试问答** 和 **03 逐题深度复盘**。临近下一场时，使用 **04 优化回答与追问** 和 **06 学习与改进计划**。原始材料、00 面试信息、01 逐字稿与校对记录各自保留。

题库直接查询已核对的场次。确认过的口播和专题清单在 `个人题库/`，模拟表现另存 `模拟复练/`，历史趋势在 `成长报告/`。如同时使用 Career Skills，可明确指定 MyCareer 中的简历和岗位档案供助手只读核对，不会自动同步文件或更新投递状态。

## 常见问题

**为什么运行 new 后没有分析报告？** new 只负责导入。让 Codex 在 MyInterview 中用 `$interview-review` 继续该场，助手负责分段、核对和分析。命令与数据格式见[工作区手册](runtime/guide.md)。

**术语转错或者面试官分错了怎么办？** 给出时间点和正确内容。术语校对单独记录，角色错分保留旧版后重新分段。不要直接修改 01 原文或来源校验值。

**怎么判断改进了没有？** 让助手比较原答和复练的新答，或指定可比的真实场次生成阶段总结。没有材料支撑的维度不做排名或通过率预测。

## 验证

在仓库根目录运行 `python -B -X utf8 -m unittest discover -s interview-review-skills/tests -v`。离线测试使用合成材料和临时工作区，不下载语音模型。
