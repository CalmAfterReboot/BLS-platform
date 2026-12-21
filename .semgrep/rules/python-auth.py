import os

# ruleid: env-allowlist-split-keeps-empty-string
KEYS = set(os.getenv("API_KEYS", "").split(","))

# ruleid: env-allowlist-split-keeps-empty-string
KEYS2 = frozenset(os.environ.get("API_KEYS", "").split(","))

# ok: env-allowlist-split-keeps-empty-string
SAFE = {k.strip() for k in os.getenv("API_KEYS", "").split(",") if k.strip()}
