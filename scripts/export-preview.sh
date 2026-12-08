#!/usr/bin/env bash
# 从 origin/data 导出前端预览数据。只读远端，不推送、不改 site 分支。
#
# 写出：
#   web/.generated/              contract v1（含 home-initial.json 的 reason）
#   web/public/data/entries.json version 3 索引
#   web/public/icons/            源图标
#
# 然后在仓库根目录：
#   pnpm --dir web dev
set -euo pipefail

root="$(git rev-parse --show-toplevel)"
cd "$root"

remote="${1:-origin}"
branch="${2:-data}"

git fetch "$remote" "$branch"

tmp="$(mktemp -d)"
cleanup() {
  git worktree remove --force "$tmp" >/dev/null 2>&1 || true
  rm -rf "$tmp"
}
trap cleanup EXIT

git worktree add --detach "$tmp" "$remote/$branch"

if [[ ! -f "$tmp/entries.db" ]]; then
  echo "远端 ${remote}/${branch} 上没有 entries.db" >&2
  exit 1
fi

args=(
  --db "$tmp/entries.db"
  --sources "$root/sources.toml"
  --out "$root/web/.generated"
  --preview-dir "$root/web/public"
)
if [[ -f "$tmp/verdicts.jsonl" ]]; then
  args+=(--verdicts "$tmp/verdicts.jsonl")
fi

PYTHONPATH="${root}/src${PYTHONPATH:+:$PYTHONPATH}" \
  python3 -m blog_aggregator export-site "${args[@]}"
