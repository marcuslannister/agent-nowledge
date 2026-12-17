# v42-nowledge

一个把散落在各处的本地 Coding Agent 旧对话（Claude Code、Codex、Cursor、OpenCode、Antigravity、OMP、Grok Build 等），通过 **Nowledge Mem** 本地只读汇聚并整理进 **Vibe42** 工作区的 Agent Skill。

## 核心设计原则

- **绝不装自动注入 Hook / 插件**：不改动 `~/.claude/settings.json`、`~/.codex/config.toml`、`~/.cursor/` 等任何 Agent 配置。
- **不动 Nowledge Mem 原有后台设置**：不修改后台提炼开关，避免意外消耗 token；免费本地模式即可完成 Threads 同步与检索。
- **只读扫描 + 4 条客观硬排除**：显式传 `auto_compact: false`，只自动过滤「Vibe42 活跃会话」「已归档工作区」「Subagent / Swarm / 无头派工 / 脚手架」「少于 4 条消息或纯斜杠命令」，不做 AI 主观砍单。
- **双模式自由恢复**：
  - 侧栏最底部独立收件箱 `📥 旧对话精选 · 收件箱`（目录 `~/.v42-inbox`，不污染 `$HOME`）+ 自动打开并置顶「旧对话恢复助手」终端 + 右侧 `📝 便签` 3 行极简卡片（已匹配工作区整组在前，待定工作区排最后），点卡片右下角「发送」即可把旧对话恢复到对应工作区**最顶部第 1 位**（命名 `旧对话 · <短标题>`）；
  - 也支持在恢复助手里一句话按工作区批量恢复（`恢复 <工作区名> 全部` / `把已匹配工作区全部恢复`，单批 ≤ 15 条防内存过载）。
- **100% 无痕回退**：自带 [`rollback.sh`](./rollback.sh)，不动原 Agent 对话文件和代码仓库。

## 前置准备

1. 已安装并启动 [Nowledge Mem](https://mem.nowledge.co/download)（首次引导中建议在「接入你的 AI 工具」和「选出 Mem 可以读的会话」两页点 **跳过**，保持零 Hook 零自动提炼）。
2. 确认本地接口可用（如开了本机代理请绕过代理）：
   ```bash
   curl --noproxy 127.0.0.1 -fsS http://127.0.0.1:14242/health
   ```
3. 已安装 [Vibe42](https://vibe42.ai/) 且至少有一个可用的本地 Coding Agent（如 MCode、Claude Code、Codex、OMP、Antigravity 等）。

## 使用方法

### 方式 1：克隆到本地直接用（推荐）

```bash
git clone https://github.com/Xiangyu-Li97/v42-nowledge.git ~/.agents/skills/v42-nowledge
```

然后在 Vibe42 中打开任意一个 Agent 对话，发这一句：

```text
请用 Nowledge 帮我把本地旧对话整理到 Vibe42：~/.agents/skills/v42-nowledge/SKILL.md
```

### 方式 2：直接把 Raw 链接发给支持读网页的 Agent

```text
请读取并严格按这份 Skill 执行，用 Nowledge 帮我把本地旧对话整理到 Vibe42：
https://raw.githubusercontent.com/Xiangyu-Li97/v42-nowledge/main/SKILL.md
```

### 方式 3：使用 `skills` CLI 安装

```bash
npx skills add Xiangyu-Li97/v42-nowledge
```

## 一键无痕回退

```bash
# 仅回退收件箱与测试恢复的标签页（不动原 Agent 会话与代码）
bash ~/.agents/skills/v42-nowledge/rollback.sh

# 连同本次新同步进 Nowledge Mem 的线程一并回退
bash ~/.agents/skills/v42-nowledge/rollback.sh --purge-synced
```

## 文件说明

- [`SKILL.md`](./SKILL.md) — 完整执行规则与 Step 0–Step 5 流程定义
- [`rollback.sh`](./rollback.sh) — 一键无痕回退脚本

## License

MIT
