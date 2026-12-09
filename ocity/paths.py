"""A project's path: its goal and the steps to it, one after another, read from a short text.

    #مسیر: کار تکنسینی
    #هدف: ۵ دندانپزشکی مشتری ثابت تا آخر دی
    ۱. لیست ۲۰ کلینیک اطراف
    ۲. به ۵ تاشون زنگ بزن
    - ...

Several paths can come in one message: each starts at its own «#مسیر:» line.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import capture
from .buildings import BUILDINGS

GUIDE = "هی او"  # the guide who lives in City Hall and speaks for the paths
STALL_DAYS = 3  # a path that hasn't moved this long gets a follow-up

HEAD = re.compile(r"^\s*#\s*(مسیر|path)\s*[:：]\s*(.+)$", re.I | re.M)
STEP = re.compile(r"^\s*(?:[-•*▫️✅⬜️]+|[0-9۰-۹٠-٩]+\s*[.)\-:،]|قدم\s*[0-9۰-۹٠-٩]+\s*[.):\-]?)\s*(.+)$")


@dataclass
class PathPlan:
    name: str  # the building as written
    building: str
    goal: str = ""
    steps: list[str] = field(default_factory=list)


def is_path_plan(text: str) -> bool:
    return bool(HEAD.search(text))


def find_building(name: str) -> str:
    """A building from how the Mayor wrote it: its key, its name, or a word that points to it."""
    low = name.strip().lower().replace("‌", " ")
    for key, b in BUILDINGS.items():
        if low == key or low == b.name.lower().replace("‌", " "):
            return key
    for key, b in BUILDINGS.items():
        bname = b.name.lower().replace("‌", " ")
        if bname in low or (len(low) > 2 and low in bname):
            return key
    return capture.guess_building(name) or "cityhall"


def parse(text: str) -> list[PathPlan]:
    plans: list[PathPlan] = []
    plan: PathPlan | None = None
    for raw in text.splitlines():
        line = raw.strip().strip("*").strip()
        if not line:
            continue
        if m := HEAD.match(line):
            name = m[2].strip()
            plan = PathPlan(name, find_building(name))
            plans.append(plan)
            continue
        if plan is None:
            continue
        if m := re.match(r"^#\s*(هدف|goal)\s*[:：]\s*(.+)$", line, re.I):
            plan.goal = m[2].strip()
        elif m := STEP.match(line):
            step = m[1].strip().strip("*").strip()
            if step:
                plan.steps.append(step[:300])
        elif not line.startswith("#"):
            plan.steps.append(line[:300])  # a plain line under the goal is a step too
    return [p for p in plans if p.steps]


TEMPLATE = (
    "🧭 مسیر هر پروژه رو اینطوری برام بفرست (چندتا با هم هم می‌شه):\n\n"
    "#مسیر: کار تکنسینی\n"
    "#هدف: ۵ دندانپزشکی مشتری ثابت تا آخر دی\n"
    "۱. لیست ۲۰ کلینیک اطراف\n"
    "۲. به ۵ تاشون زنگ بزن\n"
    "۳. ...\n\n"
    "هر قدم یه کار کوچیکه. هر بار فقط قدم بعدی میاد توی کارهای امروز؛ تیکش که بزنی، بعدی خودش میاد."
)
