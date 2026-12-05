from fastapi import APIRouter, HTTPException, Query

from app.schemas import Category, Component, ComponentCreate
from app.storage import (
    get_components,
    save_components,
    get_builds,
    next_id,
    storage_lock,
)


router = APIRouter(
    prefix="/components",
    tags=["Комплектующие"]
)


@router.get("", response_model=list[Component])
def list_components(
    category: Category | None = None,
    search: str | None = None,
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
):
    components = get_components()

    if category is not None:
        components = [
            c for c in components if c.category == category
        ]

    if search:
        components = [
            c for c in components
            if search.lower() in c.name.lower()
        ]

    if min_price is not None:
        components = [
            c for c in components if c.price >= min_price
        ]

    if max_price is not None:
        components = [
            c for c in components if c.price <= max_price
        ]

    return components


@router.get("/{component_id}", response_model=Component)
def get_component(component_id: int):
    for component in get_components():
        if component.id == component_id:
            return component

    raise HTTPException(
        status_code=404,
        detail="Комплектующее не найдено"
    )


@router.post("", response_model=Component, status_code=201)
def create_component(data: ComponentCreate):
    with storage_lock:
        components = get_components()

        component = Component(
            id=next_id(components),
            **data.model_dump()
        )

        components.append(component)
        save_components(components)

        return component


@router.put("/{component_id}", response_model=Component)
def update_component(
    component_id: int,
    data: ComponentCreate
):
    with storage_lock:
        components = get_components()

        for index, component in enumerate(components):
            if component.id == component_id:
                updated = Component(
                    id=component_id,
                    **data.model_dump()
                )

                components[index] = updated
                save_components(components)

                return updated

        raise HTTPException(
            status_code=404,
            detail="Комплектующее не найдено"
        )


@router.delete("/{component_id}")
def delete_component(component_id: int):
    with storage_lock:
        components = get_components()

        if not any(
            c.id == component_id for c in components
        ):
            raise HTTPException(
                status_code=404,
                detail="Комплектующее не найдено"
            )

        for build in get_builds():
            if component_id in build.component_ids:
                raise HTTPException(
                    status_code=409,
                    detail="Комплектующее используется в сборке"
                )

        components = [
            c for c in components if c.id != component_id
        ]

        save_components(components)

        return {
            "message": "Комплектующее удалено",
            "id": component_id
        }
