#!/usr/bin/env bash
# Fetch the robot and object models used by mj_blame into ./assets (pinned commits).
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p assets; cd assets
fetch () {  # url dir commit paths...
  local url=$1 dir=$2 commit=$3; shift 3
  [ -d "$dir/.git" ] || git clone --filter=blob:none --no-checkout "$url" "$dir"
  git -C "$dir" sparse-checkout set --no-cone "$@"
  git -C "$dir" checkout -q "$commit"
}
fetch https://github.com/google-deepmind/mujoco_menagerie.git mujoco_menagerie \
  0b8773ab17a2472e819ac366cd9f73d4df352435 /universal_robots_ur5e/ /robotiq_2f85/
fetch https://github.com/elpis-lab/YCB_Dataset.git YCB_Dataset \
  9e8c6488a2ff673d9aa48a91492fb89423c1b106 \
  /ycb/c_cups/ /ycb/apple/ /ycb/rubiks_cube/ /ycb/large_marker/
fetch https://github.com/kevinzakka/mujoco_scanned_objects.git mujoco_scanned_objects \
  6ff8d275cebfd5b47e49685e3cfbe64b20e49a3c \
  /models/Big_O_Sponges_Assorted_Cellulose_12_pack/ \
  "/models/Eat_to_Live_The_Amazing_NutrientRich_Program_for_Fast_and_Sustained_Weight_Loss_Revised_Edition_Book/" \
  /models/Jawbone_UP24_Wireless_Activity_Tracker_Pink_Coral_L/
echo "assets ready in $(pwd)"
