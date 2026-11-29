"""E3C2A executable: one synthetic-only worker frame via standard streams.

No producer import, no teacher workspace path, no Core callback, no action
reference and no network request. This process is NOT OS-sandboxed; never
use it with live records. Exit codes are bounded; exceptions are not shown.
"""

from __future__ import annotations

import sys
from pathlib import Path

# With -I, the script directory is not automatically on sys.path.
# This fixed source checkout insertion loads only our pure wire schema.
_SOURCE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_SOURCE))

from paper_data_suite.module_attention_worker_protocol import (  # noqa: E402
    _MAX_BYTES,
    respond_to_synthetic_view,
)


def main() -> int:
    try:
        data = sys.stdin.buffer.read(_MAX_BYTES + 1)
        reply = respond_to_synthetic_view(data)
        if reply is None or len(reply) > _MAX_BYTES:
            return 2
        sys.stdout.buffer.write(reply)
        sys.stdout.buffer.flush()
        return 0
    except (OSError, ValueError, TypeError):
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
