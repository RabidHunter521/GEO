"""Plan gating for the client view (review move 17).

A client's plan (Basic or Executive, the names on the contract and
seenby.my/pricing) decides which client-view surfaces its share link shows.
The mapping lives in core.constants.PLAN_FEATURES. A client with no plan set
sees everything, so nothing changes for a client until an admin picks a plan.
"""
from app.core.constants import PLAN_FEATURES
from app.models.client import Client


def plan_allows(client: Client, feature: str) -> bool:
    if client.plan is None:
        return True
    return PLAN_FEATURES.get(client.plan, {}).get(feature, True)
