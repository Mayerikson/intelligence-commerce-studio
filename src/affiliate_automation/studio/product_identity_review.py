"""Conservative read-only identity hints; never establish product equivalence."""
import unicodedata
from collections import defaultdict


def normalized_name(value):
    if not isinstance(value, str):
        return ""
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def identity_review(products):
    """Group exact normalized names within a category for owner review only."""
    groups = defaultdict(list)
    for product in products:
        name = normalized_name(product.get("name"))
        category = product.get("category")
        if name and isinstance(category, str) and category and product.get("id"):
            groups[(category, name)].append(product)
    candidates = []
    for (category, name), rows in sorted(groups.items()):
        ids = sorted({row["id"] for row in rows})
        if len(ids) > 1:
            candidates.append(dict(category=category, normalized_name=name,
                                   product_ids=ids, reason="NORMALIZED_NAME_COLLISION",
                                   equivalence="UNKNOWN", requires_owner_review=True))
    return dict(policy_version="product-identity-review-v1", candidates=candidates,
                automatic_merge=False)


def canonical_gtin(value):
    """Validate GTIN-8/12/13/14 and return its zero-padded 14-digit form.

    A valid checksum is not evidence of assignment or product equivalence.
    """
    if not isinstance(value, str) or len(value) not in (8, 12, 13, 14):
        raise ValueError("invalid_gtin")
    if not value.isascii() or not value.isdigit() or not any(c != "0" for c in value):
        raise ValueError("invalid_gtin")
    total = sum(int(digit) * (3 if index % 2 == 0 else 1)
                for index, digit in enumerate(reversed(value[:-1])))
    if (10 - total % 10) % 10 != int(value[-1]):
        raise ValueError("invalid_gtin_checksum")
    return value.zfill(14)
