"""Internal candidate persistence; not an authorization or public API boundary."""
from .marketplace_registry import MarketplaceCandidate

KIND = "marketplace_candidate"


def register_candidate(store, candidate):
    """Create a candidate in an already owner-scoped store; never activate it."""
    if type(candidate) is not MarketplaceCandidate:
        raise ValueError("marketplace_invalid_candidate")
    with store.atomic():
        return store.put(KIND, candidate.program_id, candidate.record(), expected=0)


def list_candidates(store):
    """Return safe candidate projections, not operational permissions."""
    return [
        dict(MarketplaceCandidate(row["program_id"], row["display_name"],
                                  row["region"]).record(), version=row["version"])
        for row in store.list(KIND)
    ]
