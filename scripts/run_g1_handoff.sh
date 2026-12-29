#!/usr/bin/env bash
# WSL 경로를 확인하고 잠금된 CPU 환경에서 인계 자료 실행을 시작한다.
set -euo pipefail

if [[ $# -gt 0 && $1 != -* ]]; then
  if [[ $1 =~ ^[[:alpha:]]: ]]; then
    incoming=$(wslpath -u "$1")
  else
    incoming=$(realpath -m -- "$1")
  fi
  shift
  set -- "$incoming" "$@"
fi

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
export PYTHONPATH=src CUDA_VISIBLE_DEVICES= MPLBACKEND=Agg
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export LIBGL_ALWAYS_SOFTWARE=1
export LP_NUM_THREADS="${LP_NUM_THREADS:-2}"
exec uv run --locked --group rl python -u -m human_motion_analysis.g1_handoff "$@"
