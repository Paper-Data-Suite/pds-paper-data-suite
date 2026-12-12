"""Suite-owned class attention admission, independent of app launchability.

Only released owners selected for #21/#22 class-scope qualification belong
here. Vitrine remains excluded until the separate upstream release and
workspace-scope gate pass. Exact installed custody and teacher consent are
still required; this constant is not an installed qualification receipt.
"""

from typing import Final

CLASS_ATTENTION_OWNERS: Final[tuple[str, ...]] = (
    "scoreform", "quillan", "concord", "meridian", "portia",
)
