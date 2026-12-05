#!/usr/bin/env bash
# 墨川字体构建入口。所有路径都相对仓库根。
#
#   sources/build.sh check              检查源文件与输出目录
#   sources/build.sh hei                黑体：从头合成完整 VF 并导出 4 个文件
#   sources/build.sh song               宋体：从头合成完整 VF 并导出 4 个文件
#   sources/build.sh export-hei [vf]    跳过合成，用已有黑体母版重新导出
#   sources/build.sh export-song [vf]   跳过合成，用已有宋体母版重新导出
#   sources/build.sh refine-hei         端点细化后重建黑体母版并导出
#   sources/build.sh refine-song        端点细化后重建宋体母版并导出
#   sources/build.sh verify             验收字重轴、覆盖、连字与交付文件
#   sources/build.sh all                并行构建黑体、宋体（墙钟取较慢一族）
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
    # 两族写路径全部落在各自 chdir 后的族缓存目录内，无文件级共享写点，可并行。
    # 日志分族落盘再按 hei→song 顺序拼接，避免两进程 stdout 交错、且每行带家族归属。
    log_dir=$(mktemp -d "${TMPDIR:-/tmp}/mochuan-all.XXXXXX")
    trap 'rm -rf "$log_dir"' EXIT

    python3 sources/build_hei.py >"$log_dir/hei.log" 2>&1 &
    hei_pid=$!
    python3 sources/build_song.py >"$log_dir/song.log" 2>&1 &
    song_pid=$!

    hei_rc=0
    wait "$hei_pid" || hei_rc=$?
    song_rc=0
    wait "$song_pid" || song_rc=$?

    # 无论成败都输出两族已产生的全部日志。
    sed 's/^/[hei] /' "$log_dir/hei.log"
    sed 's/^/[song] /' "$log_dir/song.log"

    # 墙钟：并行后不等于两族耗时之和。
    _report all

    if [ "$hei_rc" -ne 0 ] || [ "$song_rc" -ne 0 ]; then
      failed=""
      [ "$hei_rc" -eq 0 ] || failed="hei(退出码 $hei_rc)"
      [ "$song_rc" -eq 0 ] || failed="${failed:+${failed}、}song(退出码 $song_rc)"
      printf '[build] all 失败：%s\n' "$failed" >&2
      exit 1
    fi
    ;;
  help|--help|-h)
    sed -n '4,12p' "$0" | sed 's/^# \{0,1\}//'
    ;;
  *)
    echo "未知命令: $cmd（可用: check / hei / song / export-hei / export-song / refine-hei / refine-song / verify / all）" >&2
    exit 1
    ;;
esac
