#!/usr/bin/env bash
# ============================================================================
# v42-nowledge · 一键无痕回退复原
#
#   ./rollback.sh                  仅回退本次收件箱（不动原 Agent 会话与代码）
#   ./rollback.sh --purge-synced   连同本次「新同步进 Nowledge Mem」的线程一起回退
#
# 说明：
#   - ws archive 只是把收件箱从侧栏移走并归档，目录里的文件不会被删；
#   - 原 Agent 的本地会话目录、代码仓库、Nowledge Mem 的后台配置一律不动；
#   - 已恢复进各工作区的标签页会被关掉（如需保留，可在执行前先注释第 2 步）。
# ============================================================================
set -uo pipefail

V42="${V42_BIN:-$(command -v v42 || true)}"
if [ -z "$V42" ] && [ -x "/Applications/Vibe42.app/Contents/MacOS/v42" ]; then
  V42="/Applications/Vibe42.app/Contents/MacOS/v42"
fi

INBOX_DIR="$HOME/.v42-inbox"
MANIFEST="$INBOX_DIR/manifest.json"
[ -f "$MANIFEST" ] || MANIFEST="/tmp/v42-nowledge-manifest.json"

if [ -z "$V42" ] || [ ! -f "$MANIFEST" ]; then
  echo "找不到 v42 CLI 或 manifest.json（$MANIFEST），无可回退的内容。" >&2
  exit 1
fi

jget() {
  python3 - "$1" "$2" 2>/dev/null <<'PY' || echo ""
import json, sys
with open(sys.argv[1], "r", encoding="utf-8") as f:
    d = json.load(f)
val = eval(sys.argv[2], {"__builtins__": {}}, {"d": d})
print("" if val is None else val)
PY
}

INBOX_ID="$(jget "$MANIFEST" "d.get('inbox_workspace_id','')")"
COMPUTER_ID="$(jget "$MANIFEST" "d.get('computer_id','')")"
HELPER_PANE="$(jget "$MANIFEST" "d.get('helper_pane') or ''")"
NEWLY="$(jget "$MANIFEST" "','.join(d.get('newly_synced_thread_ids') or [])")"

echo "==> 1/5  关闭「旧对话恢复助手」终端"
if [ -n "$HELPER_PANE" ]; then
  "$V42" term close "$COMPUTER_ID" "$HELPER_PANE" --force 2>/dev/null || true
fi

echo "==> 2/5  关闭本次恢复出来的标签页"
python3 - "$MANIFEST" <<'PY' > /tmp/v42-nowledge-restored.tsv 2>/dev/null || true
import json, sys
try:
    with open(sys.argv[1], "r", encoding="utf-8") as f:
        m = json.load(f)
except Exception:
    m = {"restored_items": []}
for it in m.get("restored_items") or []:
    ws, tab = it.get("workspace_id"), it.get("tab_id")
    if ws and tab:
        print(f"{ws}\t{tab}")
PY
while IFS=$'\t' read -r ws tab; do
  [ -n "$tab" ] && "$V42" tab close --workspace "$ws" "$tab" --force 2>/dev/null || true
done < /tmp/v42-nowledge-restored.tsv
rm -f /tmp/v42-nowledge-restored.tsv

echo "==> 3/5  归档底部收件箱 Workspace（归档不删任何文件）"
if [ -n "$INBOX_ID" ]; then
  "$V42" ws archive "$INBOX_ID" --yes
fi

echo "==> 4/5  清理独立收件箱目录与临时清单"
rm -f "$INBOX_DIR/AGENTS.md" "$INBOX_DIR/CLAUDE.md" "$INBOX_DIR/manifest.json"
rmdir "$INBOX_DIR" 2>/dev/null || true
rm -f /tmp/v42-nowledge-manifest.json /tmp/nmem-mcp-only.json

echo "==> 5/5  处理本次新同步进 Nowledge Mem 的线程"
if [ "${1:-}" = "--purge-synced" ] && [ -n "$NEWLY" ]; then
  IDS_JSON="$(python3 - "$NEWLY" <<'PY'
import json, sys
ids = [x for x in sys.argv[1].split(",") if x]
print(json.dumps({"selection": {"thread_ids": ids, "mode": "ids"}, "cascade_delete_memories": False}))
PY
)"
  curl --noproxy 127.0.0.1 -fsS -X POST http://127.0.0.1:14242/threads/bulk/delete \
    -H 'Content-Type: application/json' -d "$IDS_JSON" && echo
else
  echo "    本次新同步线程：${NEWLY:-（无）} —— 未做任何删除。"
  echo "    如需一并删除，加参数重跑：./rollback.sh --purge-synced"
fi

echo ""
echo "✅ 回退完成。原 Agent 本地会话、代码仓库与 Nowledge Mem 后台配置均未被改动。"
