from fastapi import APIRouter

from app.schemas import Category
from app.storage import get_components, get_builds


router = APIRouter(
    prefix="/analytics",
    tags=["Аналитика"]
)


@router.get("/stats")
def get_statistics():
    components = get_components()
    builds = get_builds()

    prices = [c.price for c in components]

    categories = {}

    for category in Category:
        items = [
            c for c in components
            if c.category == category
        ]

        categories[category.value] = {
            "count": len(items),
            "average_price": round(
                sum(c.price for c in items) / len(items), 2
            ) if items else 0
        }

    cheapest = min(
        components,
        key=lambda c: c.price,
        default=None
    )

    most_expensive = max(
        components,
        key=lambda c: c.price,
        default=None
    )

    return {
        "total_components": len(components),
        "total_builds": len(builds),
        "average_price": round(
            sum(prices) / len(prices), 2
        ) if prices else 0,
        "min_price": min(prices) if prices else 0,
        "max_price": max(prices) if prices else 0,
        "cheapest_component": cheapest,
        "most_expensive_component": most_expensive,
        "categories": categories
    }
