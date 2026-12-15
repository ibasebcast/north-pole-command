"""Child-facing fictional operations, independent of private planning data."""
from datetime import date
from .engine import clean

STATUSES = ("On mission", "Christmas spirit shining", "Kindness mission", "Ready for Christmas")


def days_until_christmas(today):
    target = date(today.year, 12, 25)
    if today > target:
        target = date(today.year + 1, 12, 25)
    return (target - today).days


def save_operations(payload):
    """Only explicitly entered public fields are accepted; never copy profiles."""
    members = payload.get("members", [])
    if not isinstance(members, list) or len(members) > 20:
        raise ValueError("Enter up to 20 household members")
    result = []
    for member in members:
        name = clean(member.get("name", ""), 80)
        if not name:
            continue
        status = member.get("status", STATUSES[0])
        if status not in STATUSES:
            raise ValueError("Invalid mission status")
        result.append({"name": name, "status": status,
                       "note": clean(member.get("note", ""), 240)})
    return {"household": clean(payload.get("household", ""), 100),
            "crew": clean(payload.get("crew", ""), 240),
            "mission": clean(payload.get("mission", ""), 240),
            "members": result}


def operations_view(today, published=None):
    """Daily deterministic story telemetry; no actual monitoring or gift promises."""
    days = days_until_christmas(today)
    progress = max(0, min(100, round((25 - days) * 100 / 25)))
    seasonal = today.month == 12 and today.day <= 25
    config = save_operations(published or {})
    return {
        **config,
        "days": days,
        "date": today.isoformat(),
        "workshop": [
            {"label": "Toy assembly", "progress": min(100, progress + 8) if seasonal else 0},
            {"label": "Wrapping station", "progress": progress},
            {"label": "Sleigh cargo loading", "progress": max(0, progress - 12) if days else 100},
        ],
        "readiness": [
            {"label": "Sleigh inspection", "status": "Cleared" if days <= 2 else "Scheduled"},
            {"label": "Reindeer training", "status": "Ready" if days <= 1 else "In training"},
            {"label": "Flight route", "status": "Flight plan filed" if days <= 1 else "Planning"},
            {"label": "Cookie lab", "status": "Quality control active"},
        ],
        "cocoa": 4 + today.toordinal() % 11,
        "dispatch": ["Snowflake sorting underway", "Reindeer practice complete",
                     "Cookie lab requests more sprinkles", "Wrapping crew on duty"][today.toordinal() % 4],
    }
