"""Pure candidate registry contract; no transport, persistence or activation."""
from dataclasses import dataclass
import re

VERSION = "ics.marketplace-registry.v1"
_ID = re.compile(r"[a-z][a-z0-9-]{1,63}", re.ASCII)
_RESERVED = frozenset({"amazon", "mercado-livre", "shopee", "tiktok-shop"})
CAPABILITIES = ("manual_intake", "discovery", "catalog", "affiliate_links", "results_import")


@dataclass(frozen=True)
class MarketplaceCandidate:
    program_id: str
    display_name: str
    region: str = "BR"

    def __post_init__(self):
        if not isinstance(self.program_id, str) or not _ID.fullmatch(self.program_id):
            raise ValueError("marketplace_invalid_id")
        if self.program_id in _RESERVED:
            raise ValueError("marketplace_reserved_id")
        if (not isinstance(self.display_name, str)
                or not 1 <= len(self.display_name.strip()) <= 100
                or any(ord(c) < 32 or ord(c) == 127 for c in self.display_name)):
            raise ValueError("marketplace_invalid_name")
        if self.region != "BR":
            raise ValueError("marketplace_unsupported_region")

    def record(self):
        return {
            "schema_version": VERSION,
            "program_id": self.program_id,
            "display_name": self.display_name.strip(),
            "region": self.region,
            "state": "UNVERIFIED",
            "capabilities": {key: False for key in CAPABILITIES},
            "allowed_hosts": [],
            "account_eligibility": "UNKNOWN",
            "zero_cost_verified": False,
        }


def candidate_registry(candidates):
    """Build an isolated snapshot; candidates cannot grant any capability."""
    result = {}
    for candidate in candidates:
        if type(candidate) is not MarketplaceCandidate:
            raise ValueError("marketplace_invalid_candidate")
        if candidate.program_id in result:
            raise ValueError("marketplace_duplicate_id")
        result[candidate.program_id] = candidate.record()
    return result


# Explicit legacy research allowlist. Candidate metadata cannot extend it.
_RESEARCH_DOMAINS = (("Amazon", "amazon.com.br"),
                     ("Mercado Livre", "mercadolivre.com.br"))


def research_marketplaces():
    return frozenset(name for name, _ in _RESEARCH_DOMAINS)


def research_domain(marketplace):
    from .providers import MARKETPLACES
    domain = dict(_RESEARCH_DOMAINS).get(marketplace)
    if domain is None or domain not in MARKETPLACES.get(marketplace, {}).get("hosts", ()):
        raise ValueError("research_invalid_marketplaces")
    return domain
