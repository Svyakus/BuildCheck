from itertools import product

from app.schemas import (
    Category,
    Component,
    RecommendationResult,
)
from app.compatibility import check_compatibility


def recommend_build(
    components: list[Component],
    budget: float
) -> RecommendationResult | None:

    categories = [
        Category.CPU,
        Category.MOTHERBOARD,
        Category.RAM,
        Category.GPU,
        Category.PSU,
        Category.CASE,
        Category.STORAGE,
    ]

    grouped = {
        category: []
        for category in categories
    }

    for component in components:
        if component.category in grouped:
            grouped[component.category].append(component)

    if any(not grouped[c] for c in categories):
        return None

    best_build = None
    best_result = None
    best_price = -1

    combinations = product(
        *(grouped[c] for c in categories)
    )

    for combination in combinations:
        selected = list(combination)

        total_price = sum(
            c.price for c in selected
        )

        if total_price > budget:
            continue

        if total_price <= best_price:
            continue

        result = check_compatibility(selected)

        if not result.compatible:
            continue

        if result.warnings:
            continue

        best_build = selected
        best_result = result
        best_price = total_price

    if best_build is None:
        return None

    return RecommendationResult(
        budget=budget,
        components=best_build,
        total_price=best_result.total_price,
        total_power=best_result.total_power,
        recommended_psu=best_result.recommended_psu,
        remaining_budget=round(
            budget - best_result.total_price, 2
        ),
    )
