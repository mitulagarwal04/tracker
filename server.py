#!/usr/bin/env python3
"""
AI/ML Roadmap Tracker — Backend
Run: uvicorn server:app --reload --port 8000
Or:  ./run.sh
"""
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel
from pathlib import Path
from typing import Optional
import yaml
import uuid
from datetime import datetime

app = FastAPI(title="Roadmap Tracker")

BASE_DIR  = Path(__file__).parent
DATA_FILE = BASE_DIR / "topics.yaml"
HTML_FILE = BASE_DIR / "index.html"


# ── helpers ──────────────────────────────────────────────────────────────────

def load() -> dict:
    with open(DATA_FILE, encoding="utf-8") as f:
        return yaml.safe_load(f)

def save(data: dict) -> None:
    data.setdefault("meta", {})["last_updated"] = datetime.now().strftime("%Y-%m-%d")
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        yaml.dump(data, f, default_flow_style=False,
                  allow_unicode=True, sort_keys=False)

def new_id(prefix: str) -> str:
    return f"{prefix}{uuid.uuid4().hex[:8]}"

def find_task(data, task_id):
    for topic in data["topics"]:
        for sub in topic.get("subtopics", []):
            for task in sub.get("tasks", []):
                if task["id"] == task_id:
                    return topic, sub, task
    return None, None, None


# ── models ───────────────────────────────────────────────────────────────────

class TaskToggle(BaseModel):
    done: bool

class TaskTextUpdate(BaseModel):
    text: str

class NewTask(BaseModel):
    text: str
    tags: list[str] = []

class NewSubtopic(BaseModel):
    title: str

class NewTopic(BaseModel):
    title: str
    phase: Optional[int] = None
    color: Optional[str] = "#888780"


# ── routes ───────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
def index():
    return FileResponse(HTML_FILE)

@app.get("/api/topics")
def get_topics():
    return load()


# ── task endpoints ───────────────────────────────────────────────────────────

@app.patch("/api/task/{task_id}")
def toggle_task(task_id: str, body: TaskToggle):
    data = load()
    _, _, task = find_task(data, task_id)
    if task is None:
        raise HTTPException(404, "Task not found")
    task["done"] = body.done
    save(data)
    return {"ok": True, "done": task["done"]}

@app.patch("/api/task/{task_id}/text")
def update_task_text(task_id: str, body: TaskTextUpdate):
    if not body.text.strip():
        raise HTTPException(400, "Text cannot be empty")
    data = load()
    _, _, task = find_task(data, task_id)
    if task is None:
        raise HTTPException(404, "Task not found")
    task["text"] = body.text.strip()
    save(data)
    return {"ok": True}

@app.patch("/api/task/{task_id}/tags")
def update_task_tags(task_id: str, body: dict):
    data = load()
    _, _, task = find_task(data, task_id)
    if task is None:
        raise HTTPException(404, "Task not found")
    task["tags"] = body.get("tags", [])
    save(data)
    return {"ok": True}

@app.delete("/api/task/{task_id}")
def delete_task(task_id: str):
    data = load()
    for topic in data["topics"]:
        for sub in topic.get("subtopics", []):
            sub["tasks"] = [t for t in sub.get("tasks", []) if t["id"] != task_id]
    save(data)
    return {"ok": True}


# ── subtopic endpoints ────────────────────────────────────────────────────────

@app.post("/api/topic/{topic_id}/subtopic/{sub_id}/task")
def add_task(topic_id: str, sub_id: str, body: NewTask):
    if not body.text.strip():
        raise HTTPException(400, "Task text cannot be empty")
    data = load()
    for topic in data["topics"]:
        if topic["id"] == topic_id:
            for sub in topic.get("subtopics", []):
                if sub["id"] == sub_id:
                    task = {
                        "id": new_id("t"),
                        "text": body.text.strip(),
                        "tags": body.tags,
                        "done": False,
                    }
                    sub.setdefault("tasks", []).append(task)
                    save(data)
                    return task
    raise HTTPException(404, "Topic or subtopic not found")

@app.post("/api/topic/{topic_id}/subtopic")
def add_subtopic(topic_id: str, body: NewSubtopic):
    if not body.title.strip():
        raise HTTPException(400, "Subtopic title cannot be empty")
    data = load()
    for topic in data["topics"]:
        if topic["id"] == topic_id:
            sub = {"id": new_id("s"), "title": body.title.strip(), "tasks": []}
            topic.setdefault("subtopics", []).append(sub)
            save(data)
            return sub
    raise HTTPException(404, "Topic not found")

@app.patch("/api/subtopic/{sub_id}")
def rename_subtopic(sub_id: str, body: NewSubtopic):
    data = load()
    for topic in data["topics"]:
        for sub in topic.get("subtopics", []):
            if sub["id"] == sub_id:
                sub["title"] = body.title.strip()
                save(data)
                return {"ok": True}
    raise HTTPException(404, "Subtopic not found")

@app.delete("/api/subtopic/{sub_id}")
def delete_subtopic(sub_id: str):
    data = load()
    for topic in data["topics"]:
        topic["subtopics"] = [s for s in topic.get("subtopics", []) if s["id"] != sub_id]
    save(data)
    return {"ok": True}


# ── topic endpoints ───────────────────────────────────────────────────────────

@app.post("/api/topic")
def add_topic(body: NewTopic):
    if not body.title.strip():
        raise HTTPException(400, "Topic title cannot be empty")
    data = load()
    topic = {
        "id": new_id("p"),
        "title": body.title.strip(),
        "phase": body.phase,
        "color": body.color or "#888780",
        "subtopics": [],
    }
    data["topics"].append(topic)
    save(data)
    return topic

@app.patch("/api/topic/{topic_id}")
def rename_topic(topic_id: str, body: NewTopic):
    data = load()
    for topic in data["topics"]:
        if topic["id"] == topic_id:
            if body.title.strip():
                topic["title"] = body.title.strip()
            if body.phase is not None:
                topic["phase"] = body.phase
            if body.color:
                topic["color"] = body.color
            save(data)
            return {"ok": True}
    raise HTTPException(404, "Topic not found")

@app.delete("/api/topic/{topic_id}")
def delete_topic(topic_id: str):
    data = load()
    data["topics"] = [t for t in data["topics"] if t["id"] != topic_id]
    save(data)
    return {"ok": True}
