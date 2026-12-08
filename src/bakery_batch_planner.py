"""Choose an integer bakery batch against a set of weighted demand scenarios."""

import argparse
import json
import re
from decimal import Decimal
from pathlib import Path


def quantity(value, label, maximum):
    """Validate an integer quantity against the supported range."""
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f"{label} must be an integer between 0 and {maximum}")
    return value


def fixed_decimal(value, label, places):
    """Parse a bounded decimal whose calculations fit the standard context."""
    if not re.fullmatch(rf"-?[0-9]{{1,9}}(?:\.[0-9]{{1,{places}}})?", str(value)):
        raise ValueError(f"{label} needs at most nine integer digits and {places} decimal places")
    return Decimal(str(value))


def plan(data, minimum):
    """Maximize expected profit subject to a floor in every demand scenario."""
    capacity = quantity(data["capacity"], "capacity", 10_000)
    price = fixed_decimal(data["price"], "price", 2)
    cost = fixed_decimal(data["unit_cost"], "unit cost", 2)
    if min(price, cost) < 0:
        raise ValueError("price and unit cost must be nonnegative")
    demand_rows = data["scenarios"]
    if not isinstance(demand_rows, list) or not 1 <= len(demand_rows) <= 100:
        raise ValueError("expected an array with between 1 and 100 demand scenarios")
    scenarios = [
        (quantity(row["demand"], "demand", 1_000_000_000),
         fixed_decimal(row["probability"], "probability", 6))
        for row in demand_rows
    ]
    if any(probability <= 0 for _, probability in scenarios) or sum(p for _, p in scenarios) != 1:
        raise ValueError("scenario probabilities must be positive and sum exactly to one")

    best = None
    for batch in range(capacity + 1):
        batch_cost = cost * batch
        profits = [price * min(batch, demand) - batch_cost for demand, _ in scenarios]
        worst = min(profits)
        if minimum is not None and worst < minimum:
            continue
        expected = sum(profit * probability for profit, (_, probability) in zip(profits, scenarios))
        if best is None or expected > best[1]:
            best = (batch, expected, worst, profits)
    if best is None:
        return {"status": "infeasible"}

    batch, expected, worst, profits = best
    outcomes = [
        dict(demand=demand, probability=format(probability, "f"), profit=format(profit, "f"))
        for (demand, probability), profit in zip(scenarios, profits)
    ]
    return dict(status="optimal", batch=batch, expected_profit=format(expected, "f"),
                worst_profit=format(worst, "f"), scenarios=outcomes)


def main():
    """Print a batch plan or report that the requested floor is infeasible."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("--minimum-profit", help="minimum profit required in every scenario")
    args = parser.parse_args()
    try:
        minimum = None if args.minimum_profit is None else fixed_decimal(args.minimum_profit, "profit floor", 2)
        data = json.loads(args.data.read_text(encoding="utf-8"), parse_float=Decimal)
        result = plan(data, minimum)
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
    return int(result["status"] == "infeasible")
