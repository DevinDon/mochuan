#!/usr/bin/env bash
# 墨川字体构建入口。所有路径都相对仓库根。
#
#   sources/build.sh check              检查源文件与输出目录
#   sources/build.sh hei                黑体：从头合成完整 VF 并导出 7 个文件
#   sources/build.sh song               宋体：从头合成完整 VF 并导出 7 个文件
#   sources/build.sh export-hei [vf]    跳过合成，用已有黑体母版重新导出
#   sources/build.sh export-song [vf]   跳过合成，用已有宋体母版重新导出
#   sources/build.sh refine-hei         端点细化后重建黑体母版并导出
#   sources/build.sh refine-song        端点细化后重建宋体母版并导出
#   sources/build.sh verify             验收字重轴、覆盖、连字与交付文件
#   sources/build.sh all                依次构建黑体、宋体（注意内存，勿并行）
set -euo pipefail

cd "$(dirname "$0")/.."

cmd="${1:-help}"
shift || true

# 总耗时打点：纳秒差用纯 bash 算术换算到 0.1s，避免依赖 bc/awk。
_start=$(date +%s%N)
_report() {   # $1 = 分支名
  local ns=$(( $(date +%s%N) - _start ))
  printf '[build] %s 总耗时 %d.%ds\n' "$1" $((ns / 1000000000)) $(((ns % 1000000000) / 100000000))
}

case "$cmd" in
  check)
    python3 sources/build_hei.py --check
    python3 sources/build_song.py --check
    ;;
  hei)
    python3 sources/build_hei.py "$@"
    _report hei
    ;;
  song)
    python3 sources/build_song.py "$@"
    _report song
    ;;
  export-hei)
    exec python3 sources/build_hei.py --export-only "${1:-MochuanHei-master.ttf}"
    ;;
  export-song)
    exec python3 sources/build_song.py --export-only "${1:-MochuanSong-master.ttf}"
    ;;
  refine-hei)
    exec python3 sources/synth_weights.py hei "$@"
    ;;
  refine-song)
    exec python3 sources/synth_weights.py song "$@"
    ;;
  verify)
    python3 sources/verify_fonts.py
    _report verify
    ;;
  all)
    python3 sources/build_hei.py
    python3 sources/build_song.py
    _report all
    ;;
  help|--help|-h)
    sed -n '4,12p' "$0" | sed 's/^# \{0,1\}//'
    ;;
  *)
    echo "未知命令: $cmd（可用: check / hei / song / export-hei / export-song / refine-hei / refine-song / verify / all）" >&2
    exit 1
    ;;
esac
