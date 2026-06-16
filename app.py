import re
import time
from urllib.parse import quote

import streamlit as st
from dotenv import load_dotenv

from learning_engine import (
    evaluate_answer,
    generate_questions,
    generate_task,
    generate_track,
    suggest_platform_courses,
    validate_goal,
)
from level import COURSES_BY_LEVEL, FIXED_OPTIONS, calculate_level
from stepik import search_stepik_courses

load_dotenv()

DEFAULT_STATE = [
    ("step", "input"), ("goal", ""), ("hours", 10),
    ("months", 3), ("budget", 0), ("questions", []),
    ("level", ""), ("qa_text", ""), ("realism_warning", ""),
    ("institutional_warning", ""), ("hours_blocked", False),
    ("track_result", ""), ("stepik_cache", []), ("stages", []),
    ("last_submit_time", 0.0), ("current_stage", 0), ("abstract_warning", ""),
    ("platform_courses_cache", []),
]

COOLDOWN = 15

BUDGET_INFO = {
    0: "**Бесплатно** — Rutube, бесплатные курсы на Stepik, открытая документация и GitHub. Прогресс возможен, но медленнее: меньше структуры и обратной связи.",
    2500: "**До 2 500 ₽/мес** — отдельные курсы на Stepik, электронные книги, недорогие подписки. Хватит на 1–2 полноценных курса в месяц.",
    5000: "**До 5 000 ₽/мес** — большинство курсов на российских платформах, 1–2 сессии с ментором, профессиональные инструменты и подписки.",
    10000: "**До 10 000 ₽/мес** — полноценные программы Skillbox, GeekBrains, Яндекс Практикум, регулярный менторинг, онлайн-конференции и интенсивы.",
}

PLATFORM_SEARCH_URLS = {
    "Яндекс Практикум": "https://practicum.yandex.ru/catalog/?text={}",
    "Skillbox": "https://skillbox.ru/search/?q={}",
    "GeekBrains": "https://gb.ru/search?query={}",
    "Hexlet": "https://ru.hexlet.io/search?q={}",
}

BADGES = {
    "Полный новичок": ("🔰", "Новичок", "Ты в начале пути — самое интересное впереди!"),
    "Базовые знания": ("📚", "Изучающий", "Есть база — теперь время её закрепить."),
    "Средний уровень": ("⚡", "Практик", "Уже есть опыт — пора выходить на новый уровень."),
    "Продвинутый": ("🏆", "Эксперт", "Ты в топе — время делиться знаниями с другими."),
}


def start_quiz() -> None:
    st.session_state.questions = generate_questions(st.session_state.goal)
    st.session_state.step = "quiz"
    st.rerun()


for key, default in DEFAULT_STATE:
    if key not in st.session_state:
        st.session_state[key] = default

st.set_page_config(page_title="Прогрессоры", page_icon="🚀", layout="centered")
st.title("🚀 Прогрессоры")
st.subheader("Персональный трек онлайн-обучения")

if st.session_state.step == "input":
    with st.form("user_profile"):
        st.markdown("### Расскажи о себе")
        goal = st.text_input("Чему хочешь научиться?", placeholder="Например: Python-разработка, аналитика данных, веб-дизайн", max_chars=100)
        hours = st.slider("Сколько часов в неделю готов учиться?", 1, 40, 10)
        months = st.slider("За сколько месяцев хочешь достичь цели?", 1, 12, 3)
        budget = st.select_slider(
            "Бюджет на обучение в месяц",
            options=[0, 2500, 5000, 10000],
            value=0,
            format_func=lambda x: "Бесплатно" if x == 0 else f"{x} ₽",
        )
        submitted = st.form_submit_button("Пройти диагностику 🎯")

    if submitted:
        now = time.time()
        elapsed = now - st.session_state.last_submit_time
        clean_goal = " ".join(goal.strip().split())
        status, message = validate_goal(clean_goal)
        total_hours = hours * months * 4

        if elapsed < COOLDOWN:
            st.warning(f"⏳ Подожди ещё {int(COOLDOWN - elapsed)} сек. перед следующим запросом.")
        elif status != "ok":
            st.warning(message)
        elif total_hours < 8:
            st.warning("Слишком мало времени для заметного результата. Увеличь срок или часы в неделю.")
        else:
            st.session_state.last_submit_time = now
            st.session_state.goal = clean_goal
            st.session_state.hours = hours
            st.session_state.months = months
            st.session_state.budget = budget
            st.session_state.track_result = ""
            st.session_state.stepik_cache = []
            st.session_state.platform_courses_cache = []
            st.info(f"💰 {BUDGET_INFO[budget]}")
            start_quiz()

elif st.session_state.step == "quiz":
    st.markdown("### 🎯 Диагностика уровня")
    st.markdown(f"**Тема:** {st.session_state.goal}")
    st.markdown("Ответь на вопросы — система определит твой уровень автоматически.")
    st.markdown("---")

    if st.button("← Назад"):
        st.session_state.step = "input"
        st.rerun()

    for i, q in enumerate(st.session_state.questions):
        st.radio(f"**{i + 1}. {q['question']}**", FIXED_OPTIONS, key=f"q_{i}")

    if st.button("Показать результат и построить трек 🚀"):
        answers = [st.session_state.get(f"q_{i}", FIXED_OPTIONS[0]) for i in range(len(st.session_state.questions))]
        st.session_state.qa_text = "\n".join(
            f"Вопрос: {q['question']}\nОтвет: {a}" for q, a in zip(st.session_state.questions, answers)
        )
        st.session_state.level = calculate_level(answers)
        st.session_state.step = "result"
        st.rerun()

else:
    goal = st.session_state.goal
    level = st.session_state.level
    hours = st.session_state.hours
    months = st.session_state.months
    budget = st.session_state.budget
    limit = COURSES_BY_LEVEL[level]

    icon, short, desc = BADGES[level]
    st.success(f"{icon} Твой уровень: **{short}**")
    st.caption(desc)

    if not st.session_state.track_result:
        with st.spinner("Строим персональный маршрут..."):
            result = generate_track(goal, level, hours, months, budget, st.session_state.qa_text)
            st.session_state.track_result = result
            st.session_state.stages = re.findall(r"##[^\n]*Этап \d+: (.+)", result)

    result = st.session_state.track_result
    stages = st.session_state.stages

    if not st.session_state.stepik_cache:
        with st.spinner("Ищем курсы на Stepik..."):
            st.session_state.stepik_cache = search_stepik_courses(goal, budget, limit)
    stepik_courses = st.session_state.stepik_cache

    if not st.session_state.platform_courses_cache:
        courses = []
        for line in suggest_platform_courses(goal).splitlines():
            if "|" not in line:
                continue
            platform, course_name = [part.strip() for part in line.split("|", 1)]
            for p_name, url_template in PLATFORM_SEARCH_URLS.items():
                if p_name.lower() in platform.lower():
                    courses.append({
                        "platform": p_name,
                        "course": course_name,
                        "url": url_template.format(quote(course_name)),
                    })
                    break
        st.session_state.platform_courses_cache = courses
    platform_courses = st.session_state.platform_courses_cache

    st.markdown("---")
    st.markdown("## Твой персональный трек")

    done = sum(1 for i in range(len(stages)) if st.session_state.get(f"stage_{i}", False))
    if stages:
        st.progress(done / len(stages))
        st.caption(f"{done} из {len(stages)} этапов пройдено")

    parts = [p.strip() for p in re.split(r"\n(?=## )", "\n" + result.strip()) if p.strip()]
    stage_index = 0
    for part in parts:
        if re.match(r"##[^\n]*Этап \d+", part):
            title_match = re.match(r"##[^\n]*Этап \d+: (.+)", part)
            title = title_match.group(1).strip() if title_match else f"Этап {stage_index + 1}"
            content = part[part.index("\n"):].strip() if "\n" in part else ""
            is_done = st.session_state.get(f"stage_{stage_index}", False)

            with st.expander(f"Этап {stage_index + 1}: {title}", expanded=not is_done):
                st.markdown(content)
                st.checkbox("Отметить как пройденный", key=f"stage_{stage_index}")

                if not is_done:
                    st.markdown("---")
                    task_key = f"task_{stage_index}"
                    feedback_key = f"task_feedback_{stage_index}"
                    answer_key = f"task_answer_{stage_index}"

                    if not st.session_state.get(task_key):
                        if st.button("🎯 Получить задание", key=f"get_task_{stage_index}"):
                            st.session_state[task_key] = generate_task(goal, level, title, content)
                            st.rerun()

                    if st.session_state.get(task_key):
                        st.markdown("**📝 Задание:**")
                        st.info(st.session_state[task_key])
                        st.text_area("Твой ответ:", key=answer_key, height=120)
                        if st.button("✅ Проверить ответ", key=f"check_{stage_index}"):
                            answer = st.session_state.get(answer_key, "").strip()
                            if answer:
                                st.session_state[feedback_key] = evaluate_answer(answer)
                                st.rerun()
                            else:
                                st.warning("Введи ответ перед проверкой.")

                        if st.session_state.get(feedback_key):
                            fb = st.session_state[feedback_key]
                            verdict = fb.split("\n")[0].strip().strip("*").rstrip(".!").lower()
                            if verdict == "верно":
                                st.success(fb)
                            elif verdict == "частично":
                                st.warning(fb)
                            else:
                                st.error(fb)
            stage_index += 1
        else:
            st.markdown(part)

    if stages and done == len(stages):
        st.success("🎉 Поздравляем! Ты прошёл весь трек. Время двигаться дальше!")

    if stepik_courses:
        st.markdown("---")
        st.markdown("## 📚 Курсы на Stepik по твоей теме")
        for course in stepik_courses:
            price_text = "бесплатно" if course["price"] == 0 else f"{course['price']} руб"
            st.markdown(f"- [{course['title']}]({course['url']}) — {price_text}")

    if platform_courses:
        st.markdown("## 🏫 Курсы на образовательных платформах")
        for course in platform_courses:
            st.markdown(f"- **{course['platform']}**: [{course['course']}]({course['url']})")

    if st.button("Начать заново"):
        for key, default in DEFAULT_STATE:
            st.session_state[key] = default
        st.rerun()
