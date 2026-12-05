
from enum import Enum

from pydantic import BaseModel, Field, model_validator


class Category(str, Enum):
    CPU = "cpu"
    MOTHERBOARD = "motherboard"
    RAM = "ram"
    GPU = "gpu"
    PSU = "psu"
    CASE = "case"
    STORAGE = "storage"


class ComponentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    category: Category
    price: float = Field(ge=0, allow_inf_nan=False)
    power: float = Field(default=0, ge=0, allow_inf_nan=False)

    socket: str | None = None
    memory_type: str | None = None
    length: int | None = Field(default=None, gt=0)
    max_gpu_length: int | None = Field(default=None, gt=0)
    psu_power: int | None = Field(default=None, gt=0)
    form_factor: str | None = None

    @model_validator(mode="after")
    def validate_characteristics(self):
        required = {
            Category.CPU: ["socket"],
            Category.MOTHERBOARD: [
                "socket", "memory_type", "form_factor"
            ],
            Category.RAM: ["memory_type"],
            Category.GPU: ["length"],
            Category.PSU: ["psu_power"],
            Category.CASE: [
                "max_gpu_length", "form_factor"
            ],
        }

        for field in required.get(self.category, []):
            value = getattr(self, field)
            if value is None or (
                isinstance(value, str) and not value.strip()
            ):
                raise ValueError(f"Required field: {field}")

        return self


class Component(ComponentCreate):
    id: int


class BuildCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    component_ids: list[int] = Field(min_length=1)


class Build(BuildCreate):
    id: int


class CheckRequest(BaseModel):
    component_ids: list[int] = Field(min_length=1)


class CheckResult(BaseModel):
    compatible: bool
    errors: list[str]
    warnings: list[str]
    total_price: float
    total_power: float
    recommended_psu: int

class RecommendationRequest(BaseModel):
    budget: float = Field(gt=0, allow_inf_nan=False)


class RecommendationResult(BaseModel):
    budget: float
    components: list[Component]
    total_price: float
    total_power: float
    recommended_psu: int
    remaining_budget: float