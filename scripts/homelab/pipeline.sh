#!/usr/bin/env bash
# Preview, apply or drift-check the machines. Run by the private repository's
# workflows, and from the workstation to create the first runner.
#
#   pipeline.sh preview             save a plan and print what it would do
#   pipeline.sh apply <plan-id>     apply exactly that saved plan   CHANGES PROXMOX
#   pipeline.sh drift               exit 2 if Proxmox differs from the file
#
# Needs: OPS_DIR (machines.yaml, limits.yaml, site.tfvars, backend.tf),
#        PIPELINE_HOME (plans and state backups, private to this account),
#        PROXMOX_VE_ENDPOINT, PROXMOX_VE_API_TOKEN.
set -euo pipefail
umask 077

: "${OPS_DIR:?}" "${PIPELINE_HOME:?}" "${PROXMOX_VE_ENDPOINT:?}" "${PROXMOX_VE_API_TOKEN:?}"
platform="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OPS_DIR="$(cd "$OPS_DIR" && pwd)"
root="$platform/infra/proxmox"
vars=(-var-file="$OPS_DIR/site.tfvars" -var "machines_file=$OPS_DIR/machines.yaml")

prepare() {
  python3 "$platform/scripts/homelab/machines.py" check \
    --file "$OPS_DIR/machines.yaml" --limits "$OPS_DIR/limits.yaml"
  cp "$OPS_DIR/backend.tf" "$root/backend.tf"
  local backend=()
  # The local backend keeps state under PIPELINE_HOME, so the same files work
  # on the workstation (first runner) and on the runner.
  if grep -q 'backend "local"' "$OPS_DIR/backend.tf"; then
    mkdir -p "$PIPELINE_HOME/state"
    backend=(-backend-config="path=$PIPELINE_HOME/state/proxmox.tfstate")
  fi
  tofu -chdir="$root" init -input=false -no-color -reconfigure "${backend[@]}" >/dev/null
}

# What the plan was made from. Apply refuses a plan made from anything else.
fingerprint() {
  cat "$OPS_DIR/machines.yaml" "$OPS_DIR/limits.yaml" "$OPS_DIR/site.tfvars" \
      "$root"/*.tf "$platform"/scripts/homelab/*.py | sha256sum | cut -d' ' -f1
}

case "${1:-}" in
  preview)
    prepare
    id="$(date -u +%Y%m%d-%H%M%S)"
    dir="$PIPELINE_HOME/plans/$id"
    mkdir -p "$dir"
    tofu -chdir="$root" plan -input=false -no-color "${vars[@]}" -out="$dir/plan.tfplan" >/dev/null
    fingerprint > "$dir/fingerprint"
    tofu -chdir="$root" show -json "$dir/plan.tfplan" > "$dir/plan.json"
    echo "Plan $id"
    # Report refusals here, but leave the decision to apply, which takes allow_destroy.
    python3 "$platform/scripts/homelab/check_plan.py" "$dir/plan.json" || true
    ;;
  apply)
    id="${2:?plan id}"
    [[ "$id" =~ ^[0-9]{8}-[0-9]{6}$ ]] || { echo "Not a plan id: $id" >&2; exit 1; }
    dir="$PIPELINE_HOME/plans/$id"
    [[ -f "$dir/plan.tfplan" ]] || { echo "No saved plan $id. Run preview again." >&2; exit 1; }
    prepare
    [[ "$(fingerprint)" == "$(cat "$dir/fingerprint")" ]] ||
      { echo "Files changed since plan $id. Run preview again." >&2; exit 1; }
    python3 "$platform/scripts/homelab/check_plan.py" "$dir/plan.json" \
      --allow-destroy "${ALLOW_DESTROY:-}"
    mkdir -p "$PIPELINE_HOME/backups"
    tofu -chdir="$root" state pull > "$PIPELINE_HOME/backups/$id.tfstate"
    # OpenTofu itself refuses the plan if the state moved on since preview.
    tofu -chdir="$root" apply -input=false -no-color "$dir/plan.tfplan"
    rm -rf "$dir"
    ;;
  drift)
    prepare
    status=0
    tofu -chdir="$root" plan -input=false -no-color -detailed-exitcode "${vars[@]}" >/dev/null || status=$?
    case $status in
      0) echo "No drift." ;;
      2) echo "Proxmox differs from machines.yaml. Run preview to see how." ;;
    esac
    exit $status
    ;;
  *)
    echo "usage: pipeline.sh preview | apply <plan-id> | drift" >&2
    exit 1
    ;;
esac
