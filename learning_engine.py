import re


PLATFORM_SUGGESTIONS = [
    ("Яндекс Практикум", "Профессия по теме: {goal}"),
    ("Skillbox", "Практический курс: {goal}"),
    ("Hexlet", "Основы и практика: {goal}"),
]


def normalize_goal(goal: str) -> str:
    return " ".join(goal.strip().split())


def validate_goal(goal: str) -> tuple[str, str]:
    goal = normalize_goal(goal)
    if not goal or not any(c.isalpha() for c in goal):
        return "invalid", "Цель должна содержать буквы."

    lower = goal.lower()
    abstract = ("стать лучше", "быть успешным", "развиваться", "жить счастливо", "стать богатым")
    impossible = ("летать без", "телепорт", "жить вечно", "стать суперменом")

    if any(marker in lower for marker in abstract):
        return "abstract", "Уточни цель: укажи конкретный навык, профессию или предметную область."
    if any(marker in lower for marker in impossible):
        return "unrealistic", "Эту цель нельзя достичь через учебный трек. Переформулируй её как конкретный навык."
    return "ok", ""


def generate_questions(goal: str) -> list[dict[str, str]]:
    goal = normalize_goal(goal)
    return [
        {"question": f"Насколько ты знаком с базовыми понятиями по теме «{goal}»?"},
        {"question": f"Как часто ты применял «{goal}» в практических задачах?"},
        {"question": f"В какой мере ты умеешь самостоятельно разбирать ошибки и сложные места в теме «{goal}»?"},
        {"question": f"Насколько уверенно ты можешь объяснить или показать другому человеку основы темы «{goal}»?"},
    ]


def generate_track(goal: str, level: str, hours: int, months: int, budget: int, qa_text: str = "") -> str:
    goal = normalize_goal(goal)
    weeks = max(1, months * 4)
    stage_weeks = max(1, round(weeks / 4))
    budget_note = "бесплатные материалы" if budget == 0 else f"материалы до {budget} руб/мес"
    qa_note = "с учётом ответов диагностики" if qa_text.strip() else "по базовой траектории"

    stages = [
        (
            "Карта темы и базовые понятия",
            f"ключевые термины по теме «{goal}», типовые задачи, частые ошибки, рабочий словарь новичка",
            "Пользователь понимает структуру темы и может объяснить, с чего начинается практика.",
        ),
        (
            "Практика на небольших задачах",
            f"короткие упражнения по теме «{goal}», разбор примеров, повторяемый алгоритм решения, самопроверка",
            "Пользователь выполняет небольшие задания и видит, где ему нужна дополнительная практика.",
        ),
        (
            "Проектная работа",
            f"мини-проект по теме «{goal}», планирование результата, сбор материалов, проверка качества",
            "Пользователь собирает законченный учебный результат, который можно показать или обсудить.",
        ),
        (
            "Закрепление и следующий уровень",
            f"разбор сложных случаев, повторение слабых мест, портфолио/конспект, план продолжения обучения",
            "Пользователь закрепляет навык и понимает, какие шаги делать после этого трека.",
        ),
    ]

    parts = []
    for index, (title, topics, outcome) in enumerate(stages, 1):
        parts.append(
            f"## 📍 Этап {index}: {title}\n"
            f"**Длительность:** {stage_weeks} недель\n"
            f"**Что изучать:** {topics}. Формат: {budget_note}, нагрузка {hours} ч/нед, {qa_note}.\n"
            f"**Результат:** {outcome}"
        )

    parts.append(
        "## 🎯 Итог\n"
        f"После прохождения трека по теме «{goal}» пользователь сможет увереннее учиться дальше, "
        "выбирать подходящие курсы и собирать практические результаты без хаотичного поиска."
    )
    return "\n\n".join(parts)


def suggest_platform_courses(goal: str) -> str:
    goal = normalize_goal(goal)
    return "\n".join(f"{platform} | {template.format(goal=goal)}" for platform, template in PLATFORM_SUGGESTIONS)


def generate_task(goal: str, level: str, stage_title: str, stage_content: str = "") -> str:
    goal = normalize_goal(goal)
    clean_stage = normalize_goal(stage_title) or "текущий этап"
    return (
        f"Составь короткий план практики по теме «{goal}» для этапа «{clean_stage}»: "
        "выбери одну конкретную задачу, опиши ожидаемый результат, перечисли 3 критерия проверки "
        "и укажи, какой следующий шаг сделаешь после выполнения."
    )


def evaluate_answer(answer: str) -> str:
    clean = normalize_goal(answer)
    if not clean:
        return "Неверно\nОтвет пустой. Напиши хотя бы краткий план решения и ожидаемый результат."

    words = re.findall(r"[A-Za-zА-Яа-яЁё0-9]+", clean)
    if len(words) < 8:
        return "Частично\nОтвет слишком короткий. Добавь шаги решения, критерии проверки и ожидаемый результат."
    if len(words) < 20:
        return "Частично\nЕсть основа ответа. Чтобы усилить решение, добавь конкретные действия, критерии качества и пример результата."
    return "Верно\nОтвет достаточно подробный: есть структура, действия и понятный результат. Можно переходить к следующему шагу практики."
