#!/usr/bin/env bash
# Run the hospital simulator, capture 5 frames per episode, and build eval GT bundles.
#
# This wrapper is intended to be executed on the host machine from the repo root.
# It uses the existing docker compose stack in unified_autonomy_stack and the
# in-container Python scripts that already know how to spawn episodes and save
# frames.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SIM_ROOT="$REPO_ROOT/unified_autonomy_stack"

FRAMES_PER_EPISODE="${FRAMES_PER_EPISODE:-5}"
FRAMES_ROOT="${FRAMES_ROOT:-data/eval_frames_5}"
REPORT_DIR="${REPORT_DIR:-logs/eval}"
BUNDLE_DIR="${BUNDLE_DIR:-logs/eval/metric_bundle}"
EPISODES_CONFIG="${EPISODES_CONFIG:-configs/eval_episodes.yaml}"
WAIT_READY_S="${WAIT_READY_S:-100}"
KEEP_SIM="${KEEP_SIM:-0}"
SKIP_BUILD="${SKIP_BUILD:-0}"

DOCKER_BIN="${DOCKER_BIN:-$(command -v docker 2>/dev/null || true)}"
if [[ -z "$DOCKER_BIN" ]]; then
  for cand in \
    "/mnt/c/Program Files/Docker/Docker/resources/bin/docker" \
    "/mnt/c/Program Files (x86)/Docker/Docker/resources/bin/docker"; do
    if [[ -x "$cand" ]]; then
      DOCKER_BIN="$cand"
      break
    fi
  done
fi
if [[ -z "$DOCKER_BIN" ]]; then
  echo "[run-sim-eval] ERROR: docker binary not found. Enable Docker Desktop WSL integration or set DOCKER_BIN." >&2
  exit 1
fi

export DOMAIN_ID="${DOMAIN_ID:-0}"
export C2_GZ_WORLD="${C2_GZ_WORLD:-hospital}"
export DISPLAY="${DISPLAY:-:0}"

cd "$SIM_ROOT"

COMPOSE_FILES=(-f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml)

log() {
  printf '[run-sim-eval] %s\n' "$*"
}

compose() {
  "$DOCKER_BIN" compose "${COMPOSE_FILES[@]}" "$@"
}

cleanup() {
  if [[ "$KEEP_SIM" != "1" ]]; then
    log "Stopping simulator stack"
    compose --profile launch down --remove-orphans >/dev/null 2>&1 || true
  fi
}
trap cleanup EXIT

if [[ "$SKIP_BUILD" != "1" ]]; then
  log "Building simulator workspace"
  compose --profile build up --remove-orphans build_sim
fi

log "Starting simulator container"
compose --profile launch up -d --force-recreate ros2_launch_ugv_sim

log "Waiting for ROS2 workspace to become ready"
deadline=$((SECONDS + WAIT_READY_S))
while (( SECONDS < deadline )); do
  if compose exec -T ros2_launch_ugv_sim bash -lc \
    'source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && ros2 pkg prefix robot_bringup >/dev/null'; then
    break
  fi
  sleep 5
done

if (( SECONDS >= deadline )); then
  log "Timed out waiting for ros2_launch_ugv_sim"
  compose logs --no-color --tail 120 ros2_launch_ugv_sim || true
  exit 1
fi

log "Generating event-level GT files"
compose exec -T ros2_launch_ugv_sim bash -lc \
  "source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && cd /workspace/src/C2-App-139 && python3 scripts/run_eval_episodes.py --episodes $EPISODES_CONFIG --out-dir logs/eval"

log "Cleaning previous eval outputs"
compose exec -T ros2_launch_ugv_sim bash -lc \
  "rm -rf /workspace/src/C2-App-139/$FRAMES_ROOT /workspace/src/C2-App-139/$BUNDLE_DIR && mkdir -p /workspace/src/C2-App-139/$FRAMES_ROOT /workspace/src/C2-App-139/$BUNDLE_DIR"

log "Capturing $FRAMES_PER_EPISODE frames per episode"
compose exec -T ros2_launch_ugv_sim bash -lc \
  "source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && cd /workspace/src/C2-App-139 && python3 scripts/run_gz_eval_episodes.py --episodes $EPISODES_CONFIG --output-root $FRAMES_ROOT --report-dir $REPORT_DIR --frames-per-episode $FRAMES_PER_EPISODE"

log "Building metric bundle from captured frames"
compose exec -T ros2_launch_ugv_sim bash -lc \
  "source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && cd /workspace/src/C2-App-139 && python3 scripts/build_eval_bundle.py --episodes $EPISODES_CONFIG --frames-root $FRAMES_ROOT --out-dir $BUNDLE_DIR"

log "Done"
log "Outputs:"
log "  frames: $REPO_ROOT/$FRAMES_ROOT"
log "  report: $REPO_ROOT/$REPORT_DIR"
log "  bundle: $REPO_ROOT/$BUNDLE_DIR"
