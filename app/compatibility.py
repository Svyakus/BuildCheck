import math

from app.schemas import Category, Component, CheckResult


def check_compatibility(
    components: list[Component]
) -> CheckResult:

    errors = []
    warnings = []

    grouped = {}

    for component in components:
        grouped.setdefault(
            component.category, []
        ).append(component)

    required_categories = {
        Category.CPU: "Процессор",
        Category.MOTHERBOARD: "Материнская плата",
        Category.RAM: "Оперативная память",
        Category.GPU: "Видеокарта",
        Category.PSU: "Блок питания",
        Category.CASE: "Корпус",
        Category.STORAGE: "Накопитель",
    }

    for category, name in required_categories.items():
        if category not in grouped:
            errors.append(f"Отсутствует: {name}")

    single_categories = [
        Category.CPU,
        Category.MOTHERBOARD,
        Category.GPU,
        Category.PSU,
        Category.CASE,
    ]

    for category in single_categories:
        if len(grouped.get(category, [])) > 1:
            errors.append(
                f"Слишком много компонентов категории "
                f"{category.value}"
            )

    def first(category):
        items = grouped.get(category, [])
        return items[0] if items else None

    cpu = first(Category.CPU)
    motherboard = first(Category.MOTHERBOARD)
    gpu = first(Category.GPU)
    psu = first(Category.PSU)
    case = first(Category.CASE)

    # Проверка сокета
    if cpu and motherboard:
        if cpu.socket != motherboard.socket:
            errors.append(
                f"Несовместимые сокеты: "
                f"{cpu.socket} и {motherboard.socket}"
            )

    # Проверка оперативной памяти
    if motherboard:
        for ram in grouped.get(Category.RAM, []):
            if ram.memory_type != motherboard.memory_type:
                errors.append(
                    f"Несовместимый тип памяти: "
                    f"{ram.memory_type} и "
                    f"{motherboard.memory_type}"
                )

    # Проверка длины видеокарты
    if gpu and case:
        if gpu.length > case.max_gpu_length:
            errors.append(
                f"Видеокарта не помещается в корпус: "
                f"{gpu.length} мм > "
                f"{case.max_gpu_length} мм"
            )

    # Проверка форм-фактора
    supported_formats = {
        "ATX": ["ATX", "mATX", "Mini-ITX"],
        "mATX": ["mATX", "Mini-ITX"],
        "Mini-ITX": ["Mini-ITX"],
    }

    if motherboard and case:
        supported = supported_formats.get(
            case.form_factor,
            [case.form_factor]
        )

        if motherboard.form_factor not in supported:
            errors.append(
                f"Материнская плата "
                f"{motherboard.form_factor} "
                f"не подходит для корпуса "
                f"{case.form_factor}"
            )

    # Расчёт стоимости и энергопотребления
    total_price = sum(c.price for c in components)

    total_power = sum(
        c.power for c in components
        if c.category != Category.PSU
    )

    # Запас мощности 30%, округление вверх до 50 Вт
    recommended_psu = math.ceil(
        total_power * 1.3 / 50
    ) * 50

    # Проверка блока питания
    if psu:
        if psu.psu_power < total_power:
            errors.append(
                f"Недостаточная мощность блока питания: "
                f"{psu.psu_power} Вт"
            )

        elif psu.psu_power < recommended_psu:
            warnings.append(
                f"Рекомендуется блок питания "
                f"от {recommended_psu} Вт"
            )

    return CheckResult(
        compatible=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        total_price=round(total_price, 2),
        total_power=round(total_power, 2),
        recommended_psu=recommended_psu,
    )
