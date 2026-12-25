# DawnSkill

这里收录我日常使用的 AI 技能（Skills）。每个技能解决一类具体问题，配合使用的技能会整理成技能包（Skill Pack）。

## 技能目录

| 技能 / 技能包 | 能帮你做什么 | 安装 |
| --- | --- | --- |
| [Career Skills · Codex 个人求职助手](./career-skills/README.md) | 从找岗位、挑简历、填网申到跟进笔面试，在同一份私人档案上持续工作 | [复制安装提示词](#career-skills) |
| [Interview Review Skills · AI 个人面试复盘助手](./interview-review-skills/README.md) | 用录音或文本还原真实问答，结合简历逐题复盘、优化口播、复练错题 | [复制安装提示词](#interview-review-skills) |

### Career Skills

把下面的提示词发给 Codex。整包包含九个技能，也可以按[技能清单](./career-skills/README.md#技能清单)挑选安装。登录和提交申请都由你本人完成。

```text
从 https://github.com/Dawnbu/DawnSkill 的 main 分支获取 career-skills 技能包。
按包内 README.md 使用 install.py，在我主目录下的 MyCareer 安装整包。
保留已有资料，不启用外部服务。检查九个技能和本地台账，告诉我如何打开工作区并初始化。
```

### Interview Review Skills

整包包含七个技能，可以单独安装。文本复盘无需语音模型，录音转写按需[配置本地环境](./interview-review-skills/runtime/guide.md#本地录音)。

```text
从 https://github.com/Dawnbu/DawnSkill 的 main 分支获取 interview-review-skills 技能包。
按包内 README.md 使用 install.py，在我主目录下的 MyInterview 安装整包。
保留已有资料，不下载模型，不上传面试材料。核对七个技能和本地题库，告诉我如何开始第一场复盘。
```

## 如何使用

1. 打开对应技能的 README，查看需要准备的材料、工具或权限。
2. 安装完成后，新建一个会话，复制「快速上手」中的示例，换成自己的材料。
3. 对照示例中的预期结果检查输出。如果助手没有识别技能，先查看该技能的「常见问题」。

## 仓库结构

每个独立技能或技能包在根目录下各占一个文件夹。技能包内的每个技能也有自己的使用说明。

```text
DawnSkill/
├── README.md
├── docs/
│   └── skill-readme-template.md
├── <技能目录>/
│   ├── README.md           给用户看的使用说明
│   └── SKILL.md            给 AI 助手读取的技能指令
└── <技能包目录>/
    ├── README.md           技能清单、组合用法和整包安装说明
    └── skills/<包内技能目录>/
        ├── README.md
        └── SKILL.md
```

新增技能时，可复制[单技能 README 模板](./docs/skill-readme-template.md)到技能目录，命名为 `README.md`。
