#!/usr/bin/env sh
# Runs `init -backend=false` and `validate` in every directory that holds .tf files.
# Usage: scripts/ci/tf-validate.sh <terraform|tofu>
#
# Read-only: no backend, no credentials, no plan. Providers are downloaded into
# each directory's .terraform/ (git-ignored). Exits non-zero if any directory fails,
# after trying them all, so one run reports every broken root or module.
set -eu

tool="${1:?usage: tf-validate.sh <terraform|tofu>}"
failed=""

dirs=$(find modules projects -name '*.tf' -not -path '*/.terraform/*' -exec dirname {} \; | sort -u)

for dir in $dirs; do
  echo "== $tool validate: $dir"
  if (cd "$dir" && "$tool" init -backend=false -input=false -no-color >/dev/null && "$tool" validate -no-color); then
    :
  else
    failed="$failed $dir"
  fi
done

if [ -n "$failed" ]; then
  echo "FAILED ($tool):$failed"
  exit 1
fi
echo "All directories valid under $tool."
