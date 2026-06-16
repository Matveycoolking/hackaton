import asyncio
import html as html_lib
import re
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from learning_engine import (
    evaluate_answer,
    generate_questions as build_questions,
    generate_task as build_task,
    generate_track as build_track,
    suggest_platform_courses,
    validate_goal as check_goal,
)
from level import COURSES_BY_LEVEL
from stepik import search_stepik_courses

load_dotenv()

app = FastAPI(title="Прогрессоры API")

PLATFORM_SEARCH_URLS = {
    "Яндекс Практикум": "https://practicum.yandex.ru/catalog/?text={}",
    "Skillbox": "https://skillbox.ru/search/?q={}",
    "GeekBrains": "https://gb.ru/search?query={}",
    "Hexlet": "https://ru.hexlet.io/search?q={}",
}

PLAT_KEY = {
    "Яндекс Практикум": "practicum",
    "Skillbox": "skillbox",
    "GeekBrains": "gb",
    "Hexlet": "hexlet",
}

PLANETS = ["earth", "mars", "jupiter", "neptune"]


class GoalRequest(BaseModel):
    goal: str = Field(max_length=200)


class QuestionsRequest(BaseModel):
    goal: str = Field(max_length=200)


class TrackRequest(BaseModel):
    goal: str = Field(max_length=200)
    level: str = Field(max_length=50)
    hours: int = Field(ge=1, le=100)
    months: int = Field(ge=1, le=24)
    budget: int = Field(ge=0, le=50000)
    qa_text: str = Field(max_length=4000)


class TaskRequest(BaseModel):
    goal: str = Field(max_length=200)
    level: str = Field(max_length=50)
    stage_title: str = Field(max_length=200)
    stage_content: str = Field(max_length=2000)


class FeedbackRequest(BaseModel):
    goal: str = Field(max_length=200)
    level: str = Field(max_length=50)
    task: str = Field(max_length=2000)
    answer: str = Field(max_length=5000)


def parse_track_to_stages(track_text: str) -> list:
    track_text = re.sub(r"```[a-z]*\n?", "", track_text).strip()
    stages = []
    parts = re.split(r"\n(?=##\s)", "\n" + track_text.strip())

    for part in parts:
        if not re.match(r"##[^\n]*(?:Этап|Шаг)\s*\d+", part):
            continue

        idx = len(stages)
        title_match = re.match(r"##[^\n]*(?:Этап|Шаг)\s*\d+[:.]\s*(.+)", part)
        title = title_match.group(1).strip() if title_match else f"Этап {idx + 1}"

        weeks_match = re.search(r"\*\*Длительность:\*\*\s*(\d+)", part)
        weeks = int(weeks_match.group(1)) if weeks_match else 2

        topics_match = re.search(r"\*\*Что изучать:\*\*(.+?)(?=\*\*Результат:|\Z)", part, re.DOTALL)
        topics_text = topics_match.group(1).strip() if topics_match else ""

        topics = []
        for line in topics_text.splitlines():
            line = line.strip().lstrip("-•*·").strip()
            if len(line) > 5:
                topics.append({"html": html_lib.escape(line)})
        if not topics and topics_text:
            for item in re.split(r"[;,]", topics_text):
                item = item.strip()
                if len(item) > 5:
                    topics.append({"html": html_lib.escape(item)})

        outcome_match = re.search(r"\*\*Результат:\*\*\s*(.+?)(?=\n##|\Z)", part, re.DOTALL)
        outcome = html_lib.escape(outcome_match.group(1).strip().replace("\n", " ")) if outcome_match else ""
        summary = topics_text[:220].rstrip() + ("…" if len(topics_text) > 220 else "")

        stages.append({
            "id": idx + 1,
            "planet": PLANETS[idx % len(PLANETS)],
            "title": title,
            "weeks": weeks,
            "state": "locked" if idx > 0 else "current",
            "summary": summary,
            "topics": topics[:6],
            "outcome": outcome,
            "task": "",
        })

    if stages:
        stages[-1]["final"] = True
        stages[-1]["planet"] = "star"

    return stages


@app.post("/api/validate")
async def validate_goal(req: GoalRequest):
    status, message = check_goal(req.goal)
    return {"status": status, "message": message}


@app.post("/api/questions")
async def generate_questions(req: QuestionsRequest):
    questions = build_questions(req.goal)
    return {"questions": [{"q": q["question"]} for q in questions]}


@app.post("/api/track")
async def generate_track(req: TrackRequest):
    status, message = check_goal(req.goal)
    if status in {"invalid", "abstract", "unrealistic"}:
        raise HTTPException(422, message)

    limit = COURSES_BY_LEVEL.get(req.level, 3)
    track_text = build_track(req.goal, req.level, req.hours, req.months, req.budget, req.qa_text)
    stages = parse_track_to_stages(track_text)
    if not stages:
        raise HTTPException(500, "Не удалось распарсить трек. Попробуй ещё раз.")

    stepik_raw = await asyncio.to_thread(search_stepik_courses, req.goal, req.budget, limit)
    stepik_courses = [
        {"plat": "stepik", "name": "Stepik", "title": c["title"], "price": c["price"], "url": c["url"]}
        for c in stepik_raw
    ]

    platform_courses = []
    for line in suggest_platform_courses(req.goal).splitlines():
        if "|" not in line:
            continue
        platform, course_name = [part.strip() for part in line.split("|", 1)]
        for p_name, url_tpl in PLATFORM_SEARCH_URLS.items():
            if p_name.lower() in platform.lower():
                platform_courses.append({
                    "plat": PLAT_KEY.get(p_name, "stepik"),
                    "name": p_name,
                    "title": course_name,
                    "price": None,
                    "url": url_tpl.format(quote(course_name)),
                })
                break

    return {"stages": stages, "courses": {"stepik": stepik_courses, "platforms": platform_courses}}


@app.post("/api/task")
async def generate_task(req: TaskRequest):
    return {"task": build_task(req.goal, req.level, req.stage_title, req.stage_content)}


@app.post("/api/feedback")
async def check_feedback(req: FeedbackRequest):
    if not req.answer.strip():
        raise HTTPException(400, "Пустой ответ")

    fb = evaluate_answer(req.answer)
    first_line = fb.split("\n")[0].strip().strip("*").rstrip(".!").lower()
    if first_line == "верно":
        verdict = "good"
    elif first_line == "частично":
        verdict = "warn"
    else:
        verdict = "bad"

    return {"verdict": verdict, "text": fb}


STATIC_DIR = Path(__file__).parent / "static"
STATIC_DIR.mkdir(exist_ok=True)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def root():
    index = STATIC_DIR / "index.html"
    if not index.exists():
        raise HTTPException(404, "index.html not found in static/")
    return FileResponse(str(index))
