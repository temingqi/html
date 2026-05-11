from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, request


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "aluminum_furnace_demo.sqlite3"


def create_app() -> Flask:
    app = Flask(__name__)
    init_database()

    @app.after_request
    def add_cors_headers(response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
        return response

    @app.post("/api/login")
    def login():
        payload = request.get_json(silent=True) or {}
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
        return jsonify(snapshots[frame])

    @app.route("/api/login", methods=["OPTIONS"])
    @app.route("/api/dashboard", methods=["OPTIONS"])
    def options():
        return ("", 204)

    return app


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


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
            for index, payload in enumerate(build_snapshots()):
                conn.execute(
                    "INSERT INTO dashboard_snapshots (frame_index, payload) VALUES (?, ?)",
                    (index, json.dumps(payload, ensure_ascii=False)),
                )


def build_snapshots() -> list[dict[str, Any]]:
    times = ["20:25", "20:45", "21:05", "21:25", "21:45", "22:05"]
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
    for index, frame in enumerate(base_frames):
        snapshots.append(
            {
                "timestamp": f"2026-05-11 21:{25 + index * 2:02d}:00",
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
                        "max": 744 + index * 2,
                        "min": 710 + index,
                        "labels": times,
                        "values": frame["curveA"],
                    },
                    {
                        "title": "炉气温度",
                        "max": 729 - index,
                        "min": 534 + index * 4,
                        "labels": times,
                        "values": frame["curveB"],
                    },
                    {
                        "title": "排气温度",
                        "max": 719 + index,
                        "min": 713 - index,
                        "labels": times,
                        "values": frame["curveC"],
                    },
                ],
            }
        )
    return snapshots


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
