"""Pure mission and journal logic, independent of Home Assistant."""
from datetime import date
from uuid import uuid4

OUTCOMES = {"pending", "used", "modified", "replaced", "skipped", "backfilled"}
COLLECTIONS = {"elves", "family", "supplies", "events"}
TEMPLATES = [
    ("Evidence investigation", "Make an investigation board using handwritten clues and string.", "paper, pen, string", "Classified case file"),
    ("Miniature cafe", "Arrange the elves behind a paper menu and make tiny pretend meals.", "paper, cups", "Official cafe menu"),
    ("Training academy", "Stage an elf training session with a checklist and a tiny obstacle course on a table.", "paper, blocks", "Training certificate"),
    ("North Pole newsroom", "Arrange the elves at a paper news desk with a breaking-news bulletin.", "paper, pen", "Breaking news bulletin"),
    ("Holiday parade", "Line up the elves with paper flags and toy floats.", "paper, toys", "Parade route"),
    ("Cookie quality control", "Set out pretend cookies and a quality-control scorecard.", "paper, pen", "Inspection report"),
    ("Emergency transmission", "Sit the elves at a computer with a printed North Pole message.", "paper", "Confidential transmission"),
    ("Snow day", "Arrange paper snowflakes around the elves for an indoor winter scene.", "paper", "Snow day announcement"),
    ("Gift workshop", "Set out scrap paper and empty boxes for a pretend gift wrapping station.", "paper, boxes", "Workshop order"),
    ("Elf movie night", "Seat the elves around a paper screen with a pretend movie ticket.", "paper", "Movie ticket"),
    ("Lost luggage", "Give the elves paper suitcases and a humorous missing luggage report.", "paper", "Baggage claim"),
    ("Music rehearsal", "Arrange a miniature stage and make paper concert tickets.", "paper, toys", "Concert announcement"),
]

def initial_state():
    return {"elves": [], "family": [], "supplies": [], "events": [], "journal": {}, "terminal": {"title": "North Pole Terminal", "message": "Awaiting holiday transmission."}, "settings": {"ai_entity": "", "notify_service": "", "reminder_time": "21:00", "reminders": False, "share_context": False}}

def valid_day(value):
    return date.fromisoformat(value).isoformat()

def clean(value, limit=10000):
    if not isinstance(value, str):
        raise ValueError("Expected text")
    return value.strip()[:limit]

def save_profile(state, collection, payload):
    if collection not in COLLECTIONS:
        raise ValueError("Unknown collection")
    name = clean(payload.get("name", ""), 120)
    if not name:
        raise ValueError("Name required")
    ident = clean(payload.get("id", ""), 80) or uuid4().hex
    record = {"id": ident, "name": name, "notes": clean(payload.get("notes", "")), "date": clean(payload.get("date", ""), 10), "household": clean(payload.get("household", ""), 120)}
    if record["date"]:
        valid_day(record["date"])
    state[collection] = [x for x in state[collection] if x["id"] != ident] + [record]
    return record

def journal_entry(state, day):
    day = valid_day(day)
    return state["journal"].setdefault(day, {"date": day, "suggestion": None, "outcome": "pending", "actual": "", "notes": "", "household": "", "approved": False})

def record_outcome(state, day, outcome, actual="", notes="", household=""):
    if outcome not in OUTCOMES:
        raise ValueError("Invalid outcome")
    actual = clean(actual)
    row = journal_entry(state, day)
    if outcome == "used" and not actual and row["suggestion"]:
        actual = row["suggestion"]["title"] + ": " + row["suggestion"]["setup"]
    if outcome in {"used", "modified", "replaced", "backfilled"} and not actual:
        raise ValueError("Describe what actually happened")
    row.update(outcome=outcome, actual=actual, notes=clean(notes), household=clean(household, 120))
    # Keep the exact idea associated with a completed debrief even after regeneration.
    if outcome in {"used", "modified"} and row["suggestion"]:
        row["used_suggestion"] = dict(row["suggestion"])
    return row

def history(state, before):
    return [r for d, r in sorted(state["journal"].items()) if d < before and r["outcome"] not in {"pending", "skipped"} and r["actual"]]

def generate(state, day, emergency=False, prompt=""):
    day = valid_day(day)
    previous = history(state, day)
    used = " ".join(r["actual"].lower() for r in previous[-30:])
    candidates = [t for t in TEMPLATES if t[0].lower() not in used] or TEMPLATES
    available = " ".join(x["name"].lower() for x in state["supplies"])
    request = clean(prompt).lower()
    if request or available:
        candidates = sorted(candidates, key=lambda t: sum(word in request for word in t[0].lower().split()) * 3 + sum(word.strip() in available for word in t[2].split(",")), reverse=True)
    if emergency:
        candidates = [t for t in candidates if t[2] in {"paper", "paper, pen"}] or candidates
    title, setup, materials, prop = candidates[0]
    names = ", ".join(x["name"] for x in state["elves"]) or "Field crew"
    last = previous[-1]["actual"] if previous else "No earlier mission recorded."
    family = ", ".join(x["name"] for x in state["family"])
    return {"title": title, "setup": setup, "materials": materials, "prop": prop,
            "message": f"North Pole to {names}: Your next assignment is {title.lower()}. Keep the holiday fun going!" + (f" Send our best wishes to {family}." if family else ""),
            "continuity": last + ("\nParent request: " + clean(prompt) if prompt else ""), "minutes": 5 if emergency else 15, "source": "local"}

def christmas_countdown(today):
    target = date(today.year, 12, 25)
    if today > target:
        target = date(today.year + 1, 12, 25)
    return (target - today).days
