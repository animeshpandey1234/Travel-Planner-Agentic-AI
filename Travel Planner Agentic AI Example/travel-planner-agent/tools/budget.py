"""
tools/budget.py — The calculate_budget tool
============================================

Not every tool needs an external API! This one is pure Python: it adds up the
costs the agent has gathered (flights, hotel, food, activities) and compares
the total against the traveler's budget.

This is a great example of a "computation tool". Why not let the LLM just add
the numbers itself? Because LLMs are unreliable at arithmetic, especially with
many figures. Offloading exact math to real code makes the agent trustworthy.
The model decides WHAT to add; Python guarantees the sum is correct.
"""

from __future__ import annotations

from typing import Any


def calculate_budget(items: list[dict[str, Any]], total_budget: float) -> str:
    """Sum a list of cost items and compare the total to the traveler's budget.

    Args:
        items: A list of cost entries. Each entry is a dict with:
            - "name": str  — what the cost is for (e.g. "Round-trip flights").
            - "cost": number — the amount in the same currency as total_budget.
            Example:
                [
                    {"name": "Flights", "cost": 650},
                    {"name": "Hotel (4 nights)", "cost": 480},
                    {"name": "Food", "cost": 200},
                    {"name": "Activities", "cost": 150},
                ]
        total_budget: The traveler's total budget to compare against.

    Returns:
        A human-readable breakdown: each line item, the grand total, and whether
        the trip is UNDER or OVER budget (and by how much).
    """
    # --- Validate / normalize input -------------------------------------------
    # The model produces these arguments from text, so it might send a cost as a
    # string ("650") or omit a field. We defend against that here so the tool
    # never crashes the agent; instead it returns a clear message the model can
    # read and react to.
    if not items:
        return (
            "calculate_budget received no items to total. Provide a list of "
            '{"name": ..., "cost": ...} entries first.'
        )

    lines: list[str] = ["Budget breakdown:"]
    running_total = 0.0

    for item in items:
        name = str(item.get("name", "Unnamed item"))
        raw_cost = item.get("cost", 0)
        try:
            # float() handles both 650 and "650"; commas would break it, so we
            # strip them just in case the model writes "1,200".
            cost = float(str(raw_cost).replace(",", "").strip())
        except (ValueError, TypeError):
            # One bad number should not sink the whole calculation. We flag it
            # and treat it as 0 so the rest still totals correctly.
            lines.append(f"  - {name}: ⚠ could not read cost '{raw_cost}', using 0")
            cost = 0.0

        running_total += cost
        lines.append(f"  - {name}: {cost:,.2f}")

    # --- Compare to budget ----------------------------------------------------
    lines.append(f"TOTAL: {running_total:,.2f}")
    lines.append(f"BUDGET: {float(total_budget):,.2f}")

    difference = float(total_budget) - running_total
    if difference >= 0:
        lines.append(f"STATUS: UNDER budget by {difference:,.2f} ✅")
    else:
        # abs() because difference is negative when over budget.
        lines.append(f"STATUS: OVER budget by {abs(difference):,.2f} ❌")

    return "\n".join(lines)
