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
