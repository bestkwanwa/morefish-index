#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# 保留命令行传入的环境变量优先级（高于 .env.local）
CLI_VPS_TARGET="${VPS_TARGET:-}"
CLI_REMOTE_DIR="${REMOTE_DIR:-}"

# 读取本地未提交的 .env.local（已在 .gitignore 中忽略）
if [[ -f "$SCRIPT_DIR/.env.local" ]]; then
  # shellcheck disable=SC1091
  source "$SCRIPT_DIR/.env.local"
fi

VPS_TARGET="${CLI_VPS_TARGET:-${VPS_TARGET:-}}"
REMOTE_DIR="${CLI_REMOTE_DIR:-${REMOTE_DIR:-/srv/www/morefish-index}}"

# 1. 校验 config.json 并预渲染纯静态 index.html
python3 "$SCRIPT_DIR/build.py"

if [[ -z "$VPS_TARGET" ]]; then
  echo "未设置 VPS_TARGET。请在当前目录创建 .env.local（不会被 git 提交），内容如下："
  echo '  VPS_TARGET="<vps-user>@<vps-ts-ip>"'
  echo '  REMOTE_DIR="/srv/www/morefish-index"'
  echo "或者临时执行：VPS_TARGET=user@100.x.y.z ./publish.sh"
  exit 1
fi

if [[ "$VPS_TARGET" == -* ]]; then
  echo "VPS_TARGET 不能以 '-' 开头：$VPS_TARGET" >&2
  exit 1
fi

# 2. 仅上传纯静态产物 index.html（单次 SSH 原子写入 + 644 权限，不依赖远端 rsync，也不上传 config.json）
REMOTE_DIR_Q="$(python3 -c 'import shlex, sys; print(shlex.quote(sys.argv[1]))' "$REMOTE_DIR")"

ssh -- "$VPS_TARGET" "set -e
dir=$REMOTE_DIR_Q
tmp=\"\$dir/.index.html.tmp\"
dst=\"\$dir/index.html\"
mkdir -p -- \"\$dir\"
trap 'rm -f -- \"\$tmp\"' EXIT
cat > \"\$tmp\"
chmod 644 \"\$tmp\"
mv -f -- \"\$tmp\" \"\$dst\"
trap - EXIT" < "$SCRIPT_DIR/index.html"

echo "✓ 已发布到 ${VPS_TARGET}:${REMOTE_DIR}/index.html（https://morefish.tech）"
