#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 5 ]]; then
  echo "Usage: $0 ENGINE_IMAGE OLD_DATA OLD_LIB OLD_LOGS NEW_PREFIX" >&2
  exit 2
fi

image=$1
sources=("$2" "$3" "$4")
prefix=$5
targets=("${prefix}_data" "${prefix}_lib" "${prefix}_logs")
paths=(/var/www/euro-office/Data /var/lib/euro-office /var/log/euro-office)

for name in "$prefix" "${sources[@]}"; do
  if [[ ! "$name" =~ ^[a-zA-Z0-9][a-zA-Z0-9_.-]*$ ]]; then
    echo "Use Docker named volumes and a valid destination prefix." >&2
    exit 2
  fi
done
if [[ "${sources[0]}" == "${sources[1]}" || "${sources[0]}" == "${sources[2]}" || "${sources[1]}" == "${sources[2]}" ]]; then
  echo "Specify three distinct source volumes." >&2
  exit 2
fi

image_id=$(docker image inspect --format '{{.Id}}' "$image")
for source in "${sources[@]}"; do
  docker volume inspect "$source" >/dev/null
done
for target in "${targets[@]}"; do
  if docker volume inspect "$target" >/dev/null 2>&1; then
    printf 'Destination volume already exists: %s\n' "$target" >&2
    exit 2
  fi
done

label=net.okai.euro-office-volume-seed
owner="$(date -u +%Y%m%d%H%M%S)-$$-${RANDOM}"
cleanup() {
  local status=$?
  trap - EXIT
  if (( status != 0 )); then
    for target in "${targets[@]}"; do
      if [[ "$(docker volume inspect --format "{{index .Labels \"$label\"}}" "$target" 2>/dev/null)" == "$owner" ]]; then
        docker volume rm "$target" >/dev/null || printf 'Could not remove temporary volume %s\n' "$target" >&2
      fi
    done
  fi
  exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP

mounts=()
for i in 0 1 2; do
  docker volume create --label "$label=$owner" "${targets[$i]}" >/dev/null
  if [[ "$(docker volume inspect --format "{{index .Labels \"$label\"}}" "${targets[$i]}")" != "$owner" ]]; then
    printf 'Destination volume was created by another process: %s\n' "${targets[$i]}" >&2
    exit 2
  fi
  mounts+=(--mount "type=volume,source=${sources[$i]},target=/legacy/$i,readonly,volume-nocopy")
  mounts+=(--mount "type=volume,source=${targets[$i]},target=${paths[$i]}")
done

# Mount each empty destination at its native image path so Docker initializes
# it before the copy. Supervisor checks the log directories of disabled services.
docker run --rm --pull never --network none --read-only "${mounts[@]}" --entrypoint sh "$image_id" -ec '
  test -d /var/log/euro-office/documentserver/adminpanel
  cp -a /legacy/0/. /var/www/euro-office/Data/
  cp -a /legacy/1/. /var/lib/euro-office/
  cp -a /legacy/2/. /var/log/euro-office/
  test -d /var/log/euro-office/documentserver/adminpanel
'

printf '%s\n' "${targets[@]}"
