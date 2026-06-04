from __future__ import annotations

import json
import os
import sqlite3
import time
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from urllib import error, request

from flask import Flask, jsonify, request as flask_request


BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
DB_PATH = BASE_DIR / "aluminum_furnace_demo.sqlite3"
ENV_PATH = BASE_DIR / ".env.local"
DEEPSEEK_BASE_URL = "https://api.deepseek.com/chat/completions"
DEEPSEEK_MODEL = "deepseek-v4-flash"
CHART_INTERVAL_MINUTES = 20
CHART_POINTS = 6


def create_app() -> Flask:
    app = Flask(__name__)
    load_local_env()
    init_database()

    @app.after_request
    def add_cors_headers(response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
        return response

    @app.post("/api/login")
    def login():
        payload = flask_request.get_json(silent=True) or {}
        username = str(payload.get("username", "")).strip()
        password = str(payload.get("password", ""))

        with get_connection() as conn:
            user = conn.execute(
                "SELECT username FROM users WHERE username = ? AND password = ?",
                (username, password),
            ).fetchone()

        if not user:
            return jsonify({"ok": False, "message": "用户名或密码错误"}), 401

        return jsonify({"ok": True, "user": {"username": user["username"]}})

    @app.get("/api/dashboard")
    def dashboard():
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT payload FROM dashboard_snapshots ORDER BY frame_index ASC"
            ).fetchall()

        snapshots = [json.loads(row["payload"]) for row in rows]
        if not snapshots:
            return jsonify({"message": "No dashboard snapshots found"}), 500

        frame = int(time.time() / 2) % len(snapshots)
        return jsonify(attach_current_time(snapshots[frame]))

    @app.post("/api/chat")
    def chat():
        payload = flask_request.get_json(silent=True) or {}
        question = str(payload.get("message", "")).strip()

        if not question:
            return jsonify({"message": "请输入问题"}), 400

        api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
        if not api_key:
            return jsonify({"message": "DeepSeek API Key 未配置"}), 500

        try:
            answer = ask_deepseek(question, api_key)
        except RuntimeError as exc:
            return jsonify({"message": str(exc)}), 502

        return jsonify({"answer": answer})

    @app.route("/api/login", methods=["OPTIONS"])
    @app.route("/api/dashboard", methods=["OPTIONS"])
    @app.route("/api/chat", methods=["OPTIONS"])
    def options():
        return ("", 204)

    return app


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def load_local_env() -> None:
    if not ENV_PATH.exists():
        return

    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw or raw.startswith("#") or "=" not in raw:
            continue

        key, value = raw.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def init_database() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS dashboard_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                frame_index INTEGER NOT NULL UNIQUE,
                payload TEXT NOT NULL
            )
            """
        )

        user_count = conn.execute("SELECT COUNT(*) AS total FROM users").fetchone()["total"]
        if user_count == 0:
            conn.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                ("admin", "admin123"),
            )

        frame_count = conn.execute(
            "SELECT COUNT(*) AS total FROM dashboard_snapshots"
        ).fetchone()["total"]
        if frame_count == 0:
            for index, payload in enumerate(build_snapshot_templates()):
                conn.execute(
                    "INSERT INTO dashboard_snapshots (frame_index, payload) VALUES (?, ?)",
                    (index, json.dumps(payload, ensure_ascii=False)),
                )


def ask_deepseek(question: str, api_key: str) -> str:
    knowledge = build_project_knowledge()
    system_prompt = (
        "你是这个铝熔炼炉智能控制系统演示项目的前后端助手。"
        "请只基于给定项目知识和页面场景回答，优先回答页面结构、数据流、接口、样式、部署和功能实现。"
        "如果用户的问题超出当前项目知识，请明确说明你是根据现有代码推断。"
        "\n\n项目知识如下：\n"
        f"{knowledge}"
    )

    payload = {
        "model": DEEPSEEK_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
        "temperature": 0.2,
        "max_tokens": 700,
    }

    body = json.dumps(payload).encode("utf-8")
    req = request.Request(
        DEEPSEEK_BASE_URL,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )

    try:
        with request.urlopen(req, timeout=45) as response:
            result = json.loads(response.read().decode("utf-8"))
    except error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"DeepSeek 调用失败: HTTP {exc.code} {detail}") from exc
    except error.URLError as exc:
        raise RuntimeError(f"DeepSeek 网络连接失败: {exc.reason}") from exc

    choices = result.get("choices") or []
    if not choices:
        raise RuntimeError("DeepSeek 未返回可用回答")

    message = choices[0].get("message") or {}
    content = str(message.get("content", "")).strip()
    if not content:
        raise RuntimeError("DeepSeek 返回了空内容")

    return content


def build_project_knowledge() -> str:
    context_files = [
        ("后端入口", PROJECT_DIR / "backend" / "app.py"),
        ("前端页面", PROJECT_DIR / "frontend" / "src" / "App.vue"),
        ("前端接口层", PROJECT_DIR / "frontend" / "src" / "api.ts"),
        ("前端样式", PROJECT_DIR / "frontend" / "src" / "style.css"),
        ("演示数据", PROJECT_DIR / "frontend" / "src" / "demoData.ts"),
        ("类型定义", PROJECT_DIR / "frontend" / "src" / "types.ts"),
    ]

    chunks: list[str] = []
    for label, path in context_files:
        if not path.exists():
            continue

        text = path.read_text(encoding="utf-8", errors="ignore")
        if len(text) > 6000:
            text = text[:6000] + "\n...<truncated>"
        chunks.append(f"[{label}] {path.name}\n{text}")

    return "\n\n".join(chunks)


def build_snapshot_templates() -> list[dict[str, Any]]:
    base_frames = [
        {
            "melt": 738.82,
            "gas": 850.95,
            "exhaust": 565.46,
            "hold": 4000,
            "motor1": 2000,
            "motor2": 2000,
            "channel": 2000,
            "curveA": [704, 711, 718, 721, 726, 744],
            "curveB": [724, 681, 642, 604, 593, 569],
            "curveC": [704, 706, 708, 711, 713, 712],
        },
        {
            "melt": 730.0,
            "gas": 1050.0,
            "exhaust": 700.0,
            "hold": 4012,
            "motor1": 1996,
            "motor2": 2003,
            "channel": 1998,
            "curveA": [709, 716, 721, 724, 732, 741],
            "curveB": [728, 690, 655, 619, 601, 576],
            "curveC": [707, 708, 710, 713, 715, 713],
        },
        {
            "melt": 744.38,
            "gas": 936.2,
            "exhaust": 612.5,
            "hold": 3992,
            "motor1": 2004,
            "motor2": 1999,
            "channel": 2006,
            "curveA": [713, 719, 724, 729, 739, 752],
            "curveB": [716, 674, 641, 612, 588, 571],
            "curveC": [710, 711, 712, 714, 716, 715],
        },
        {
            "melt": 735.64,
            "gas": 912.74,
            "exhaust": 583.16,
            "hold": 4006,
            "motor1": 2001,
            "motor2": 2008,
            "channel": 1994,
            "curveA": [706, 712, 720, 725, 733, 747],
            "curveB": [721, 683, 651, 625, 604, 581],
            "curveC": [706, 707, 709, 712, 714, 713],
        },
    ]

    snapshots: list[dict[str, Any]] = []
    for frame in base_frames:
        snapshots.append(
            {
                "timestamp": "",
                "systemStatus": "自动运行",
                "temperatures": [
                    {"name": "熔炼温度", "value": frame["melt"], "unit": "℃", "level": "warning"},
                    {"name": "炉气温度", "value": frame["gas"], "unit": "℃", "level": "normal"},
                    {"name": "排气温度", "value": frame["exhaust"], "unit": "℃", "level": "cool"},
                    {"name": "保温温度", "value": frame["melt"] - 8.8, "unit": "℃", "level": "warning"},
                    {"name": "炉膛温度", "value": frame["gas"] + 18.3, "unit": "℃", "level": "normal"},
                    {"name": "排烟温度", "value": frame["exhaust"] + 5.2, "unit": "℃", "level": "cool"},
                ],
                "motorCurrents": [
                    {"name": "保持马达电流", "value": frame["hold"], "unit": "A"},
                    {"name": "熔化1号马达电流", "value": frame["motor1"], "unit": "A"},
                    {"name": "熔化2号马达电流", "value": frame["motor2"], "unit": "A"},
                    {"name": "通道马达电流", "value": frame["channel"], "unit": "A"},
                ],
                "controlActuals": [
                    {"name": "保持马达电流", "value": frame["hold"]},
                    {"name": "熔化1号马达电流", "value": frame["motor1"]},
                    {"name": "熔化2号马达电流", "value": frame["motor2"]},
                    {"name": "通道马达电流", "value": frame["channel"]},
                ],
                "controlSuggestions": [
                    {"name": "保持马达电流", "value": 4000},
                    {"name": "熔化1号马达电流", "value": 2000},
                    {"name": "熔化2号马达电流", "value": 2000},
                    {"name": "通道马达电流", "value": 2000},
                ],
                "charts": [
                    {
                        "title": "铝液温度",
                        "max": max(frame["curveA"]),
                        "min": min(frame["curveA"]),
                        "labels": [],
                        "values": frame["curveA"],
                    },
                    {
                        "title": "炉气温度",
                        "max": max(frame["curveB"]),
                        "min": min(frame["curveB"]),
                        "labels": [],
                        "values": frame["curveB"],
                    },
                    {
                        "title": "排气温度",
                        "max": max(frame["curveC"]),
                        "min": min(frame["curveC"]),
                        "labels": [],
                        "values": frame["curveC"],
                    },
                ],
            }
        )
    return snapshots


def attach_current_time(snapshot: dict[str, Any]) -> dict[str, Any]:
    now = datetime.now()
    labels = build_rolling_labels(now)
    payload = deepcopy(snapshot)
    payload["timestamp"] = now.strftime("%Y-%m-%d %H:%M:%S")

    for chart in payload.get("charts", []):
        chart["labels"] = labels

    return payload


def build_rolling_labels(now: datetime) -> list[str]:
    labels: list[str] = []

    for index in range(CHART_POINTS - 1, -1, -1):
        point = now - timedelta(minutes=CHART_INTERVAL_MINUTES * index)
        point = point.replace(second=0, microsecond=0)
        labels.append(point.strftime("%H:%M"))

    return labels


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
