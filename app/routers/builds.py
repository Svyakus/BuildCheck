from app.recommendations import recommend_build
from app.schemas import (
    RecommendationRequest,
    RecommendationResult,
)
from app.compatibility import check_compatibility
from app.schemas import CheckRequest, CheckResult
from fastapi import APIRouter, HTTPException

from app.schemas import Build, BuildCreate
from app.storage import (
    get_builds,
    save_builds,
    get_components,
    next_id,
    storage_lock,
)


router = APIRouter(
    prefix="/builds",
    tags=["Сборки ПК"]
)


def validate_component_ids(component_ids):
    existing_ids = {
        component.id for component in get_components()
    }

    missing_ids = [
        component_id
        for component_id in component_ids
        if component_id not in existing_ids
    ]

    if missing_ids:
        raise HTTPException(
            status_code=404,
            detail=f"Комплектующие не найдены: {missing_ids}"
        )

    if len(component_ids) != len(set(component_ids)):
        raise HTTPException(
            status_code=400,
            detail="В сборке есть повторяющиеся комплектующие"
        )


@router.get("", response_model=list[Build])
def list_builds():
    return get_builds()


@router.get("/{build_id}", response_model=Build)
def get_build(build_id: int):
    for build in get_builds():
        if build.id == build_id:
            return build

    raise HTTPException(
        status_code=404,
        detail="Сборка не найдена"
    )


@router.post("", response_model=Build, status_code=201)
def create_build(data: BuildCreate):
    with storage_lock:
        validate_component_ids(data.component_ids)

        builds = get_builds()

        build = Build(
            id=next_id(builds),
            **data.model_dump()
        )

        builds.append(build)
        save_builds(builds)

        return build


@router.put("/{build_id}", response_model=Build)
def update_build(build_id: int, data: BuildCreate):
    with storage_lock:
        builds = get_builds()

        for index, build in enumerate(builds):
            if build.id == build_id:
                validate_component_ids(data.component_ids)

                updated = Build(
                    id=build_id,
                    **data.model_dump()
                )

                builds[index] = updated
                save_builds(builds)

                return updated

        raise HTTPException(
            status_code=404,
            detail="Сборка не найдена"
        )


@router.delete("/{build_id}")
def delete_build(build_id: int):
    with storage_lock:
        builds = get_builds()

        if not any(b.id == build_id for b in builds):
            raise HTTPException(
                status_code=404,
                detail="Сборка не найдена"
            )

        builds = [
            b for b in builds if b.id != build_id
        ]

        save_builds(builds)

        return {
            "message": "Сборка удалена",
            "id": build_id
        }
    
@router.post("/check", response_model=CheckResult)
def check_build(data: CheckRequest):
    with storage_lock:
        validate_component_ids(data.component_ids)

        catalog = {
            c.id: c for c in get_components()
        }

        selected = [
            catalog[component_id]
            for component_id in data.component_ids
        ]

        return check_compatibility(selected)

@router.post(
    "/recommend",
    response_model=RecommendationResult
)
def recommend(data: RecommendationRequest):
    result = recommend_build(
        get_components(),
        data.budget
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail=(
                "Не удалось подобрать совместимую "
                "сборку под заданный бюджет"
            )
        )

    return result