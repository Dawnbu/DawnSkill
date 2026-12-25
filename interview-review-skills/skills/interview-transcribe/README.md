# 面试转写与还原

从面试录音、会议转写、粘贴文本或回忆整理原始问答、真实追问和时间定位。适合只整理面经、校对逐字稿。

## 安装

在 DawnSkill 根目录运行以下命令。使用 Python 3.10+ 和 Git 仓库外的私人目录，已安装整包可跳过。

```sh
python -X utf8 interview-review-skills/install.py "$HOME/MyInterview" --only interview-transcribe
```

在 Codex 打开 MyInterview，新建会话。确认 .agents/skills/interview-transcribe/SKILL.md 和 .review/guide.md 存在。

## 快速上手

```text
$interview-transcribe 只整理，不留存。面试官：嗯，你这个，为什么要用缓存啊？
我：读得多。
面试官：那缓存没命中呢？
```

保留“嗯，你这个，为什么要用缓存啊？”及对应回答，把“那缓存没命中呢？”关联为追问。

## 使用限制

本地音频需另备 faster-whisper 与模型。语音识别可能听错，时间段不等于说话人。
