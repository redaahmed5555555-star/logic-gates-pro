"""Persistent statistics, high scores and project files (stored in the user's home folder)."""
import json
import os
from pathlib import Path

APP_DIR = Path.home() / ".logic_gates_pro"
PROJECTS_DIR = APP_DIR / "projects"
STATS_FILE = APP_DIR / "stats.json"

DEFAULTS = {
    "questions_answered": 0,
    "correct": 0,
    "best_streak": 0,
    "rounds_played": 0,
    "high_scores": {"Easy": 0, "Medium": 0, "Hard": 0, "Mixed": 0},
    "circuits_saved": 0,
    "gates_explored": [],
    "recent_projects": [],
    "exports": 0,
}


def ensure_dirs():
    try:
        PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass


class Store:
    def __init__(self):
        ensure_dirs()
        self.data = json.loads(json.dumps(DEFAULTS))
        self.load()

    def load(self):
        try:
            with open(STATS_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
            for k, v in saved.items():
                if k == "high_scores" and isinstance(v, dict):
                    self.data["high_scores"].update({a: int(b) for a, b in v.items()})
                elif k in self.data:
                    self.data[k] = v
        except (OSError, ValueError, TypeError):
            pass

    def save(self):
        try:
            tmp = str(STATS_FILE) + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
            os.replace(tmp, STATS_FILE)
        except OSError:
            pass

    def reset(self):
        recent = self.data.get("recent_projects", [])
        self.data = json.loads(json.dumps(DEFAULTS))
        self.data["recent_projects"] = recent
        self.save()

    # --- helpers
    @property
    def accuracy(self):
        q = self.data["questions_answered"]
        return round(100 * self.data["correct"] / q) if q else 0

    def record_answer(self, correct):
        self.data["questions_answered"] += 1
        if correct:
            self.data["correct"] += 1
        self.save()

    def finish_round(self, level, score, best_streak):
        self.data["rounds_played"] += 1
        self.data["best_streak"] = max(self.data["best_streak"], best_streak)
        record = score > self.data["high_scores"].get(level, 0)
        if record:
            self.data["high_scores"][level] = score
        self.save()
        return record

    def explore_gate(self, name):
        if name not in self.data["gates_explored"]:
            self.data["gates_explored"].append(name)
            self.save()

    def add_recent(self, path):
        path = str(path)
        rec = [p for p in self.data["recent_projects"] if p != path]
        rec.insert(0, path)
        self.data["recent_projects"] = rec[:6]
        self.save()

    def bump(self, key, n=1):
        self.data[key] = self.data.get(key, 0) + n
        self.save()


def save_project(path, circuit, name=None):
    payload = {"app": "LogicGatesPro", "name": name or Path(path).stem, "circuit": circuit.to_dict()}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)


def load_project(path):
    from .circuit import Circuit
    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)
    if not isinstance(payload, dict) or "circuit" not in payload:
        raise ValueError("This file is not a LOGIC GATES PRO project.")
    return Circuit.from_dict(payload["circuit"]), payload.get("name", Path(path).stem)