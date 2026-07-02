#!/usr/bin/env bash
set -eo pipefail

source /opt/ros/humble/setup.bash

if [[ ! -f /workspace/install/setup.bash ]]; then
  echo "[c2-live] ERROR: /workspace/install/setup.bash not found."
  echo "[c2-live] Build the sim workspace first:"
  echo "  docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml --profile build run --rm build_sim"
  exit 2
fi

source /workspace/install/setup.bash

repair_share_dir() {
  local package_name="$1"
  local relative_dir="$2"
  local source_dir="/workspace/src/$package_name/$relative_dir"
  local install_dir="/workspace/install/$package_name/share/$package_name/$relative_dir"

  if [[ ! -d "$source_dir" ]]; then
    return
  fi

  local needs_repair=0
  if [[ ! -d "$install_dir" ]]; then
    needs_repair=1
  elif find "$install_dir" -type f -size 0 -print -quit | grep -q .; then
    needs_repair=1
  fi

  if [[ "$needs_repair" -eq 1 ]]; then
    echo "[c2-live] Repairing $package_name/$relative_dir from source tree."
    rm -rf "$install_dir"
    mkdir -p "$(dirname "$install_dir")"
    cp -a "$source_dir" "$install_dir"
  fi
}

repair_package_file() {
  local package_name="$1"
  local file_name="$2"
  local source_file="/workspace/src/$package_name/$file_name"
  local install_file="/workspace/install/$package_name/share/$package_name/$file_name"

  if [[ -f "$source_file" && ! -s "$install_file" ]]; then
    echo "[c2-live] Repairing $package_name/$file_name from source tree."
    mkdir -p "$(dirname "$install_file")"
    cp "$source_file" "$install_file"
  fi
}

for package_name in subt_cave_sim rmf_gz ugv_gz robot_bringup; do
  repair_package_file "$package_name" package.xml
  for relative_dir in worlds models resources launch config; do
    repair_share_dir "$package_name" "$relative_dir"
  done
done

for prefix in /workspace/install/*; do
  if [[ -d "$prefix/share/ament_index/resource_index/packages" ]]; then
    export AMENT_PREFIX_PATH="$prefix${AMENT_PREFIX_PATH:+:$AMENT_PREFIX_PATH}"
    export CMAKE_PREFIX_PATH="$prefix${CMAKE_PREFIX_PATH:+:$CMAKE_PREFIX_PATH}"
  fi
  if [[ -d "$prefix/bin" ]]; then
    export PATH="$prefix/bin:$PATH"
  fi
  package_name="$(basename "$prefix")"
  package_setup="$prefix/share/$package_name/package.sh"
  if [[ -f "$package_setup" ]]; then
    export COLCON_CURRENT_PREFIX="$prefix"
    source "$package_setup"
  fi
done

export PYTHONPATH="/workspace/src/C2-App-139${PYTHONPATH:+:$PYTHONPATH}"

robot_bringup_src="/workspace/src/robot_bringup"
robot_bringup_share="/workspace/install/robot_bringup/share/robot_bringup"
robot_bringup_launch="$robot_bringup_share/launch/ros2/ugv_sim.launch.xml"
robot_bringup_lib="/workspace/install/robot_bringup/lib/robot_bringup"
if [[ -d "$robot_bringup_src/launch" && ( ! -s "$robot_bringup_launch" ) ]]; then
  echo "[c2-live] Repairing zero-byte robot_bringup launch install from source tree."
  mkdir -p "$robot_bringup_share"
  cp -a "$robot_bringup_src/launch" "$robot_bringup_share/"
  if [[ -d "$robot_bringup_src/config" ]]; then
    cp -a "$robot_bringup_src/config" "$robot_bringup_share/"
  fi
fi
if [[ -d "$robot_bringup_src/scripts/ros2" ]]; then
  mkdir -p "$robot_bringup_lib"
  for script in "$robot_bringup_src"/scripts/ros2/*.py; do
    script_name="$(basename "$script")"
    if [[ -f "$script" && ! -s "$robot_bringup_lib/$script_name" ]]; then
      echo "[c2-live] Repairing robot_bringup executable: $script_name"
      cp "$script" "$robot_bringup_lib/$script_name"
      chmod +x "$robot_bringup_lib/$script_name"
    fi
  done
fi

ugv_gz_src="/workspace/src/ugv_gz"
ugv_gz_lib="/workspace/install/ugv_gz/lib/ugv_gz"
if [[ -d "$ugv_gz_src/scripts" ]]; then
  mkdir -p "$ugv_gz_lib"
  for script in "$ugv_gz_src"/scripts/*.py; do
    script_name="$(basename "$script")"
    if [[ -f "$script" && ! -s "$ugv_gz_lib/$script_name" ]]; then
      echo "[c2-live] Repairing ugv_gz executable: $script_name"
      cp "$script" "$ugv_gz_lib/$script_name"
      chmod +x "$ugv_gz_lib/$script_name"
    fi
  done
fi

echo "[c2-live] AMENT_PREFIX_PATH=${AMENT_PREFIX_PATH:-}"
echo "[c2-live] robot_bringup prefix:"
if ! ros2 pkg prefix robot_bringup; then
  echo "[c2-live] ERROR: robot_bringup is still not visible to ROS2."
  echo "[c2-live] Install prefixes present:"
  find /workspace/install -maxdepth 2 -type d -name robot_bringup -o -name ugv_gz -o -name rmf_gz -o -name subt_cave_sim
  echo "[c2-live] Rebuild the sim workspace, then recreate the container:"
  echo "  docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml --profile build run --rm build_sim"
  echo "  docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml down --remove-orphans"
  echo "  docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml --profile launch up --force-recreate ros2_launch_ugv_sim"
  exit 3
fi

if [[ ! -s "$robot_bringup_launch" ]]; then
  echo "[c2-live] ERROR: $robot_bringup_launch is empty or missing."
  echo "[c2-live] Rebuild build_sim or restore workspaces/robot_bringup/launch."
  exit 4
fi
if [[ ! -x "$robot_bringup_lib/pc_sparsify.py" ]]; then
  echo "[c2-live] ERROR: $robot_bringup_lib/pc_sparsify.py is missing or not executable."
  exit 5
fi
if [[ ! -x "$ugv_gz_lib/path_tracker.py" ]]; then
  echo "[c2-live] ERROR: $ugv_gz_lib/path_tracker.py is missing or not executable."
  exit 6
fi

world_name="${C2_GZ_WORLD:-empty}"
semantic_scene="${C2_SEMANTIC_SCENE:-}"
if [[ -z "$semantic_scene" ]]; then
  if [[ "$world_name" == "hospital" ]]; then
    semantic_scene="true"
  else
    semantic_scene="false"
  fi
fi
if [[ "$world_name" == "pittsburgh_mine" ]]; then
  pittsburgh_mesh="/workspace/src/subt_cave_sim/models/pittsburgh_mine/pittsburgh_mine.dae"
  if grep -q "git-lfs.github.com/spec" "$pittsburgh_mesh" 2>/dev/null; then
    echo "[c2-live] ERROR: pittsburgh_mine requires Git LFS mesh assets that are not present."
    echo "[c2-live] Use C2_GZ_WORLD=empty for the live robot demo, or fetch Git LFS assets first."
    exit 7
  fi
fi

echo "[c2-live] Launching UGV sim world: $world_name semantic_scene=$semantic_scene headless=true"
exec ros2 launch robot_bringup ugv_sim.launch.xml \
  world:="$world_name" \
  semantic_scene:="$semantic_scene" \
  headless:=true
