import json
import logging
from decimal import Decimal, InvalidOperation

from django.db import DatabaseError, transaction

from ..models import AIUsage


def count(value):
    return value if type(value) is int and 0 <= value < 2**63 else None


def estimate(env, usage):
    if None in (usage.input_tokens, usage.output_tokens, usage.model):
        return None
    try:
        rates = json.loads(env.get("AI_PRICES_JSON", "{}"))[usage.provider][usage.model]
        prices = [Decimal(str(rates[key])) for key in ("input", "output")]
        if not all(p.is_finite() and p >= 0 for p in prices):
            return None
        cost = (prices[0]*usage.input_tokens + prices[1]*usage.output_tokens) / 1_000_000
        return cost if cost < 10**12 else None
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return None


def record(env, usage):
    usage.cost_usd = estimate(env, usage)
    try:
        with transaction.atomic():
            usage.save()
    except (DatabaseError, InvalidOperation):
        logging.getLogger(__name__).warning("Could not store AI usage")
