---
name: v42-nowledge
description: Organize local coding agent conversations (Claude Code, Codex, Cursor, OpenCode, Antigravity, OMP, Grok, etc.) into Vibe42 via Nowledge Mem. Read-only sync, strict objective filtering (exclude active Vibe42 sessions, archived Vibe42 Workspaces, all subagent/swarm/headless dispatch runs, and too-short chats—NO arbitrary AI cherry-picking), supports both one-click per-Workspace batch terminal restore (with safe batch guard) and card-by-card triage in an auto-opened restore assistant terminal, placing uncertain-Workspace chats at the very end of the memo list, with explicit "旧对话 · " naming and full rollback.
---

# v42-nowledge：通过 Nowledge Mem 把本地旧对话迁入 Vibe42（支持按工作区一键批量开对话 + 逐条筛选，未明确工作区的放最后处理）

## 核心原则（精准去噪、双模式自由选、零乱码、一打开就能用）

1. **绝不装自动注入 Hook 或 Agent 插件**：禁止往 `~/.claude/settings.json`、`~/.codex/config.toml`、`~/.cursor/` 装 `SessionStart` / `Stop` Hook。
2. **不动用户现有的 Nowledge Mem 设置**：禁止修改 Nowledge Mem 的 `knowledge-processing` 等后台配置（尊重用户原有设置）。
3. **只读扫描、绝不伪造文件**：同步时显式传 `auto_compact: false`，不动原 Agent 存储目录，不往代码仓库写垃圾文件。
4. **只做 4 条客观硬排除，不做 AI 主观精选砍单**：
   - **排除 1 — Vibe42 当前活跃会话**：`v42 agent list` 与 `v42 term list` 中所有活跃会话 UUID 与标题；
   - **排除 2 — Vibe42 已归档项目工作区与本 Skill 自身会话**：`v42 ws list --all` 中 `archived_at != null` 的具体项目路径（不含 `$HOME` 顶层目录）以及 `.v42-inbox` / `v42-nowledge` / `旧对话恢复助手`；
   - **排除 3 — 全部 Subagent / Swarm / 无头派工会话**：`antigravity_parent_cascade_id` / `parent_session_id` / `parent_conversation_id` / `is_subagent` / `is_sidechain`、无 `workspace_paths` 的 Antigravity 无头子会话、Codex `codex_exec` / `exec`、Claude `/subagents/`、脚手架目录（`/scratchpad`、`/(private/)?tmp/(claude|grok)-*`、`/.grok/worktrees/`、`/build/articles/`、`/build/agy/`）以及 `[swarm]` / `# 派工` / `Complete assignment thoroughly` / `[v42 ◊ from ` / 角色指派型派工提示词；
   - **排除 4 — 太短对话**：消息数 `< 4` 条（不足 2 个完整来回）、空会话、纯斜杠命令（`/usage`、`/clear`、`/help` 等）。
5. **同时支持「一键按工作区分批开终端对话」+「逐个筛选」，不清楚工作区的放便签最后处理**：
   - **分组顺序**：已明确匹配到现有 Vibe42 工作区的旧对话按工作区整组排在前面（同一工作区全部连在一起，最新在前）；**不清楚工作区的对话**（家目录 `~`、`/tmp`、无路径记录、未建工作区的目录）统一放到**便签清单最末尾**，留到最后慢慢处理；
   - **两种恢复方式并行可用**：
     - **一键按工作区分批开终端**：支持 `恢复 <工作区名> 全部` 或 `把已匹配工作区全部恢复`（单批上限 **15 条**防内存打爆，超过 15 条按工作区或每批 15 条分批执行）；
     - **逐个筛选恢复**：打开收件箱终端后，点右上角「`⋯`」右边的 **`[ | ]`** 分栏图标 → **`📝 便签`**，不要的直接点 `✓` 勾掉，要恢复的点右下角按钮贴进恢复助手回车即可。
6. **3 行纯人话卡片 + 自动开好「旧对话恢复助手」终端（彻底消灭 UUID 乱码、「未命名」、缺字方块和灰按钮）**：
   - **绝对禁止**在卡片里写 `[v42-restore: ...]`、UUID、`thread_id` 或技术废话；所有机器索引全放 `$HOME/.v42-inbox/manifest.json`（并同步到 `/tmp/v42-nowledge-manifest.json`）；
   - **严禁使用生僻几何字符（如 `◫`）**：Android 中文字体缺该字形会显示成乱码方块 `▯`；引导右侧便签栏时统一写 **`右上角「⋯」右边的 [ | ] 分栏图标 → 📝 便签`**，引导左侧工作区列表时统一写 **`左上角 ☰ 菜单 → Vibe42 工作区列表`**；
   - **不要**建纯「便签」标签页，改为在 `📥 旧对话精选 · 收件箱` 里自动打开并置顶 **`旧对话恢复助手`** 终端（写入 `$HOME/.v42-inbox/AGENTS.md` 与 `CLAUDE.md`），让右侧 **`📝 便签`** 卡片右下角按钮全部亮起可用；
   - 每条恢复出的对话都自动放到目标工作区**最顶部第 1 个标签页**，并用 `tab rename` 钉死命名为 **`旧对话 · <短标题>`**。
7. **干净独立目录 + 100% 无痕回退**：
   - 收件箱建在独立目录 `$HOME/.v42-inbox`（**禁止用 `$HOME`**），沉到侧栏最底部，所有便签 `--visibility private`；全程记录 manifest，支持一键关停终端并归档复原。

---

## 执行流程

### Step 0：环境探测（只读）

1. **检查本机 Nowledge Mem（`127.0.0.1:14242`）**：
   - 所有访问 `127.0.0.1:14242` 的请求必须绕过本机 HTTP 代理（`curl --noproxy 127.0.0.1`，或 Python 中使用 `urllib.request.ProxyHandler({})` / `NO_PROXY=127.0.0.1,localhost`）。
   ```bash
   curl --noproxy 127.0.0.1 -fsS http://127.0.0.1:14242/health
   curl --noproxy 127.0.0.1 -fsS http://127.0.0.1:14242/api/license/status
   ```
   - 无法连接时请用户先启动 Nowledge Mem，不要自行安装软件。未激活 Pro 时 50 条上限仅限提炼记忆，不影响 Threads 同步与检索。

2. **定位并核验 `v42` CLI，拉取全部工作区（含已归档）与活跃会话**：
   ```bash
   V42_BIN="$(command -v v42 || true)"
   if [ -z "$V42_BIN" ] && [ -x "/Applications/Vibe42.app/Contents/MacOS/v42" ]; then
     V42_BIN="/Applications/Vibe42.app/Contents/MacOS/v42"
   fi
   "$V42_BIN" computer list --format json
   "$V42_BIN" ws list --all --format json
   "$V42_BIN" agent list --format json
   "$V42_BIN" term list "$COMPUTER_ID" --format json
   "$V42_BIN" agents list --format json
   ```
   - `v42 --format json` 的外层结构为 `{"ok": true, "data": ...}`。
   - 记录：本机在线电脑 ID（`COMPUTER_ID`）、活跃 Workspace 映射表（`archived_at == null`）、已归档项目 Workspace 路径列表（`archived_at != null` 且非 `$HOME` / `/`）、活跃会话 UUID 集合与标题集合，以及 `data.launchers` 中本机可用的 Agent 列表。

---

### Step 1：只读增量同步本地 Agent 对话

- **不要改动 Nowledge Mem 的任何后台开关或配置**；
- 对比 `GET /threads/conversations/discover` 与 `GET /threads?limit=1000` 差集；
- 对未同步项逐条 `POST /threads/conversations/import`（必须传 `"auto_compact": false, "preserve_timestamps": true`）；
- 遇到 HTTP `400`（空会话 / 尚无可读用户消息）优雅跳过不中断；若已全部同步直接进入 Step 2。

---

### Step 2：4 条客观硬排除 + 按工作区分组确认（明确工作区在前，不清楚的在最后）

读取 `GET http://127.0.0.1:14242/threads?limit=1000`，**按顺序执行 4 条客观硬排除，严禁 AI 主观砍单**：

1. **排除 Vibe42 当前活跃会话**：`id` / `metadata.session_id` 命中 `v42 agent list` 活跃 UUID，或 `title`（去空格小写）命中 `v42 agent list` / `v42 term list` 活跃终端标题（长度 ≥ 4）。
2. **排除 Vibe42 已归档工作区与本 Skill 自身会话**：`workspace` / `metadata.cwd` 命中 `v42 ws list --all` 中已归档项目路径（不含 `$HOME`）或 `.v42-inbox`，或标题含 `v42-nowledge` / `旧对话恢复助手`。
3. **排除全部 Subagent / Swarm / 无头派工会话**：
   - 结构字段：`antigravity_parent_cascade_id` / `parent_session_id` / `parent_conversation_id` / `is_subagent` / `is_sidechain` 非空或为真；`source == "Antigravity"` 且 `workspace` 与 `metadata.workspace_paths` 均为空；`metadata.originator` 属于 `("codex_exec", "exec", "subagent")`；`metadata.original_file_path` 含 `/subagents/`；
   - 脚手架目录：`/scratchpad`、`/.grok/worktrees/`、`/build/articles/`、`/build/agy/`，或以 `/private/tmp/claude-`、`/tmp/claude-`、`/private/tmp/grok-`、`/tmp/grok-` 开头；
   - 派工提示词：标题开头匹配 `[swarm]`、`<USER_REQUEST>`、`<system-reminder`、`Complete assignment thoroughly`、`/plan `、`[v42 ◊ from `、`# 派工`、`# 本次工作方式`、`请作为`、`请用中文担任`、`请严格遵守只读原则`、`You are the/a ... (reviewer|auditor|researcher|assistant|agent|verifier|engineer|analyst|writer)`、`你是...（员|专家|助手|审|评|裁判|架构师|负责人|写作者|受邀|受委托|gemini|claude|codex|grok）`；或包含 `</SYSTEM_MESSAGE>`、`派工`、`红队审计`、`红队测试`、`独立复核`、`独立审查`、`独立验收`、`独立评审`、`独立预测试`、`只读审查`、`非交互式单轮`、`检索任务`、`调研任务`。
4. **排除太短对话**：`messages < 4`、空标题，或纯斜杠命令（`/usage`、`/help`、`/clear`、`/compact`、`/status`、`/logout`）。

5. **按「明确工作区在前、待定工作区在最后」归组并请用户确认**：
   - 用 `workspace`（或 `metadata.cwd`）与用户现有活跃 Vibe42 Workspace 的 `path` 做**最长目录前缀匹配**（含 `.worktrees/` 子目录）；
   - 匹配不到的目录（家目录 `~`、`/tmp`、无路径记录、未建过工作区的零散目录）统一归入 **`待定工作区`**（标注原目录，排在清单最末尾）；
   - **同一工作区内全部保留**（按 `last_activity` 倒序）；
   - 向用户输出 **排除统计 + 按工作区分布表（含条数、时间跨度、来源）**，并提供清晰的执行选项：
     - **A. 全部放进收件箱便签（明确工作区在前、待定工作区在最后）**：之后可逐条点选，也可随时按工作区一键批量开终端；
     - **B. 直接一键按工作区开终端 + 其余进收件箱**：例如把已匹配工作区的这 M 条直接分批开进各自工作区顶部（单批 ≤ 15 条），把末尾的「待定工作区」放进收件箱便签最后慢慢处理；
     - **C. 顺带排除不需要的范围**：如用户想排除 `/tmp` 或某个日期之前早已在 Vibe42 跑完关掉的老对话，一句话说明即可。

---

### Step 3：落地底部收件箱 + 3 行极简卡片（待定工作区排最后）+ 自动开好「旧对话恢复助手」终端

*(若用户在 Step 2 选了 B 直接一键恢复某些工作区，先按 Step 4 的分批开终端流程把那几个工作区恢复完，其余未恢复条目与「待定工作区」条目仍按本步写入收件箱！)*

1. **准备独立目录并建收件箱，沉到侧栏最底部（禁止用 `$HOME`）**：
   ```bash
   INBOX_NAME="📥 旧对话精选 · 收件箱"
   INBOX_DIR="$HOME/.v42-inbox"
   mkdir -p "$INBOX_DIR"
   WS_JSON="$("$V42_BIN" ws create "$COMPUTER_ID" "$INBOX_DIR" --name "$INBOX_NAME" --format json)"
   INBOX_ID="$(printf '%s' "$WS_JSON" | python3 -c 'import sys,json; print(json.load(sys.stdin)["data"]["id"])')"

   LAST_IDX="$("$V42_BIN" ws list --format json | python3 -c 'import sys,json; print(len(json.load(sys.stdin)["data"]["workspaces"]))')"
   "$V42_BIN" ws move "$INBOX_ID" --index "$LAST_IDX" --format json
   ```

2. **按顺序整组连续写入 3 行极简私有便签（不要单独建纯便签标签页！）**：
   - **排序规则**：
     - 前段：所有已匹配现有工作区的旧对话，按用户侧栏工作区顺序整组连在一起，组内最新在前；
     - **尾段（排最后）**：所有不清楚工作区的旧对话（`待定工作区`），统一排在便签清单最末尾，按时间从新到旧排列；
   - **写入顺序**：因为 Vibe42 新建的便签默认排在最上面，**必须从最后一条倒序依次顺序调用 `v42 memo add`**，保证界面从上到下编号 `#1, #2, ...`、同工作区紧连、待定工作区稳居最底端（单工作区上限 500 条）；
   - **严格 3 行模板**（零 UUID、零 `[v42-restore]`、零废话）：
     - 明确工作区卡片：
       ```text
       #1 [my-app] 旧对话 · 支付模块重构
       12月14日 · codex · 40条消息
       → 恢复到「my-app」工作区最顶部
       ```
     - 排在最末尾的待定工作区卡片：
       ```text
       #13 [待定工作区] 旧对话 · 修复模型列表与个人网站
       12月14日 · codex · 154条消息｜原目录 ~
       → 恢复时再选目标工作区
       ```
   - 命令：`"$V42_BIN" memo add "$INBOX_ID" "$CARD_TEXT" --visibility private --format json`

3. **写入全量机器索引与内置恢复指令到 `$INBOX_DIR`**：
   - 写入 **`$INBOX_DIR/manifest.json`**（同时复制到 **`/tmp/v42-nowledge-manifest.json`**），包含 `computer_id`、`inbox_workspace_id`、`inbox_dir`、`v42_bin`、`created_memos`（每条含 `n`、`memo_id`、`ws`、`ws_id`、`ws_matched: true/false`、`orig_cwd`、`short_title`、`restore_title`、`thread_id`、`source`、`messages`、`date`、`status: "pending"|"restored"`）、`helper_pane`、`helper_tab`、`helper_agent`、`restored_items: []`、`newly_synced_thread_ids`。
   - 写入 **`$INBOX_DIR/AGENTS.md`**（并复制一份 **`$INBOX_DIR/CLAUDE.md`**），明确教会恢复助手支持 3 种用法：
     1. **逐条恢复**（收到卡片或 `1` / `恢复 1、3`）：查 `./manifest.json`，拉取 `http://127.0.0.1:14242/threads/${thread_id}`（绕过代理），在目标工作区顶部第 1 位开新会话并 `tab rename "旧对话 · <短标题>"` + `tab move --index 1` + `agent send` 灌入 ≤800 字交接摘要 + `memo done` + 打印 3 行去向回执；
     2. **一键按工作区分批开终端**（收到 `恢复 <工作区名> 全部`、`把已匹配工作区全部恢复`、`一键恢复全部`）：筛选 `./manifest.json` 中对应 `ws` 且 `status == "pending"` 的全部条目；**单批安全护栏为 15 条**（≤ 15 条直接顺序逐条开好并置顶改名；> 15 条先按工作区或每批 15 条拆批，请用户确认后分批开，严禁一次并发开几十上百个活终端打爆内存）；完成后打印汇总表（工作区 / 顶部位置 / `旧对话 · <短标题>`）；
     3. **处理末尾的「待定工作区」卡片**（`ws_matched == false`）：列出用户现有活跃工作区编号，请用户选一个目标工作区（或指定新建目录），再按同样流程置顶恢复并命名 `旧对话 · <短标题>`。

4. **自动在收件箱里打开「旧对话恢复助手」终端标签页，钉死名字并置顶**：
   - 从 `v42 agents list` 的 `data.launchers` 中选本机已安装的 Agent 作为 `HELPER_AGENT`；
   ```bash
   HELPER_JSON="$("$V42_BIN" agent start "$COMPUTER_ID" --agent "$HELPER_AGENT" --workspace "$INBOX_ID" --name "旧对话恢复助手" --wait 25 --format json)"
   HELPER_PANE="$(printf '%s' "$HELPER_JSON" | python3 -c 'import sys,json; print(json.load(sys.stdin)["data"]["pane"])')"

   BLOCK_JSON="$("$V42_BIN" block new --workspace "$INBOX_ID" terminal "$HELPER_PANE" --new-tab --format json)"
   HELPER_TAB="$(printf '%s' "$BLOCK_JSON" | python3 -c 'import sys,json; print(json.load(sys.stdin)["data"]["tab_id"])')"

   "$V42_BIN" tab rename --workspace "$INBOX_ID" "$HELPER_TAB" "旧对话恢复助手" --format json
   "$V42_BIN" tab move --workspace "$INBOX_ID" "$HELPER_TAB" --index 1 --format json
   ```
   - 将 `helper_pane`、`helper_tab`、`helper_agent` 回写进 `$INBOX_DIR/manifest.json` 与 `/tmp/v42-nowledge-manifest.json`。
   - 给 `$HELPER_PANE` 发一条待命引导，让它在终端界面里**直接渲染一份带清晰图标与界面位置的引导卡片**（**禁止使用生僻符号 `◫`**，必须醒目标出「右侧便签栏怎么开」以及「恢复后去哪找」）：
     ```bash
     "$V42_BIN" agent send "$COMPUTER_ID" "$HELPER_PANE" "请直接按下面这个结构向用户发出简洁问好（保留图标与加粗，不要用 ◫ 等生僻字符，不要执行任何命令，说完等待用户指令即可）：
     👋 已整理好 **${COUNT} 条**旧对话（已匹配工作区的排前面，待定工作区的排在最后）：

     **👉 先打开右侧便签栏看清单**
     - 点界面右上角「⋯」右边那个 **[ | ] 分栏图标** → 切到 **📝 便签**，就能看到全部旧对话；
     - 逐条筛选：不需要的点 **✓** 勾掉；要恢复的点卡片右下角按钮贴进输入框，再按发送。

     **⚡ 或直接在这里一键按工作区批量恢复**
     - 回复 **「把已匹配工作区全部恢复」** 或 **「恢复 <工作区名> 全部」**（每批最多 15 条防内存过载）；
     - 排在最末尾的「待定工作区」恢复时会让你选归属工作区。

     **📍 恢复后去哪里找对话？**
     - 点左上角 **☰** 打开 Vibe42 工作区列表 → 点进对应项目工作区，**最顶部第 1 个标签页（旧对话 · xxx）** 就是恢复好的对话。" --format json || true
     ```

5. **向用户汇报结果（最后必须醒目提醒用户去 Vibe42 工作区列表里找收件箱和恢复后的对话）**：
   > 整理好了！已在侧栏最底部建好 **`📥 旧对话精选 · 收件箱`** 并自动开好 **`旧对话恢复助手`** 终端（已匹配工作区的 **M 条**排前面，不清楚工作区的 **K 条**排在便签最后）：
   >
   > **📍 下一步去哪里操作？**
   > 1. 打开 **Vibe42 左侧工作区列表**（手机点左上角 **`☰`**），划到最底部点开 **`📥 旧对话精选 · 收件箱`** → 进入 **`旧对话恢复助手`**；
   > 2. **逐条看全部旧对话**：在助手界面点右上角「`⋯`」右边那个 **`[ | ]` 分栏图标 → `📝 便签`**，不要的点 **`✓`** 勾掉，要恢复的点卡片右下角按钮贴进输入框再按发送；
   > 3. **一键按工作区分批开终端**：直接在这里或收件箱助手里回复 **`把已匹配工作区全部恢复`** / **`恢复 <工作区名> 全部`**（单批 ≤ 15 条）；末尾「待定工作区」恢复时会让你指定归属工作区；
   > 4. **恢复完成后去哪里找**：点左上角 **`☰`** 进入对应项目工作区，**最顶部第 1 个标签页**（名称为 **`旧对话 · <短标题>`**）就是恢复好的对话。

---

### Step 4：执行「恢复到工作区」（支持单条、多条、一键按工作区分批）

1. **解析目标条目**：
   - 从 `$HOME/.v42-inbox/manifest.json`（或 `/tmp/v42-nowledge-manifest.json`）取出请求的 1 条、多条或整个工作区的 `pending` 条目；
   - 若某条为 `ws_matched == false`（待定工作区）且用户尚未指定目标工作区，先列出现有活跃工作区列表请用户指定目标工作区；
   - **批量安全护栏**：如果本次需开活终端的总条数 **> 15 条**，暂停并发出友好提示（列出各工作区条数），建议按工作区分批或先开最新 15 条（经用户确认才继续下一批）。
2. **逐条恢复到对应工作区最顶部并钉死「旧对话 · 」名称**：
   - 绕过代理调用 `GET http://127.0.0.1:14242/threads/{thread_id}` 拉取原对话精华，提炼 ≤ 800 字交接说明；
   - 为保持组内时间顺序，批量恢复同一工作区时按**从旧到新**依次置顶到 `--index 1`，最终最新的一条自然停在最顶部第 1 位；
   ```bash
   RESTORE_TITLE="旧对话 · ${SHORT_TITLE}"
   START_JSON="$("$V42_BIN" agent start "$COMPUTER_ID" --agent "$AGENT_ID" --workspace "$TARGET_WS_ID" --name "$RESTORE_TITLE" --wait 25 --format json)"
   PANE_ID="$(printf '%s' "$START_JSON" | python3 -c 'import sys,json; print(json.load(sys.stdin)["data"]["pane"])')"

   BLOCK_JSON="$("$V42_BIN" block new --workspace "$TARGET_WS_ID" terminal "$PANE_ID" --new-tab --format json)"
   TAB_ID="$(printf '%s' "$BLOCK_JSON" | python3 -c 'import sys,json; print(json.load(sys.stdin)["data"]["tab_id"])')"

   "$V42_BIN" tab rename --workspace "$TARGET_WS_ID" "$TAB_ID" "$RESTORE_TITLE" --format json
   "$V42_BIN" tab move --workspace "$TARGET_WS_ID" "$TAB_ID" --index 1 --format json
   "$V42_BIN" agent send "$COMPUTER_ID" "$PANE_ID" "$HANDOFF_PROMPT" --format json || true
   ```
   - 每完成一条，立即追加 `{workspace_id, workspace_name, tab_id, pane_id, title}` 到 `manifest.json` 的 `restored_items`、更新该条 `status = "restored"`，并执行 `"$V42_BIN" memo done "$INBOX_ID" "$MEMO_ID" --format json`。
3. **输出清晰的「去 Vibe42 工作区哪里找」回执**：
   - 单条：
     ```text
     ✅ 旧对话已恢复！去 Vibe42 工作区里接着聊：
     - 怎么找到：点左上角 ☰ 打开工作区列表 → 进入「<目标工作区名>」
     - 所在位置：最顶部第 1 个标签页
     - 对话名称：旧对话 · <短标题>
     ```
   - 批量：输出一张简明汇总表（`目标工作区 | 所在位置（顶部） | 对话名称（旧对话 · <短标题>）`），并在末尾提醒用户「点左上角 **☰** 打开 Vibe42 工作区列表，切进对应项目最顶部即可直接继续聊；未处理的待定工作区便签仍在收件箱右侧 **📝 便签** 最末尾」。

---

### Step 5：一键无痕回退复原

```bash
# 1. 关闭收件箱里的「旧对话恢复助手」终端（以及可选关闭测试恢复出的临时标签页）
"$V42_BIN" term close "$COMPUTER_ID" "$HELPER_PANE" --force 2>/dev/null || true

# 2. 归档底部收件箱 Workspace（不删任何代码或原会话）
"$V42_BIN" ws archive "$INBOX_ID" --yes

# 3. 清理独立收件箱目录与临时清单
rm -f "$HOME/.v42-inbox/AGENTS.md" "$HOME/.v42-inbox/CLAUDE.md" "$HOME/.v42-inbox/manifest.json"
rmdir "$HOME/.v42-inbox" 2>/dev/null || true
rm -f /tmp/v42-nowledge-manifest.json /tmp/nmem-mcp-only.json
```
*(如需连同 Nowledge Mem 新增同步的线程一并回退，可直接运行本仓库自带的 `./rollback.sh --purge-synced`；本 Skill 不会修改 Nowledge Mem 原有配置。)*
