"""Pure invitation validation, offline scene generation, and journal merge."""
import hashlib
import hmac
import secrets
from datetime import date, timedelta
from uuid import uuid4

from .engine import clean, valid_day, record_outcome


def new_invite(payload, today):
    start, end = valid_day(payload["start"]), valid_day(payload["end"])
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    if last < first or (last - first).days > 30 or last < today or first < today - timedelta(days=7):
        raise ValueError("Choose a valid date range of at most 31 days")
    if first > today + timedelta(days=90):
        raise ValueError("Start date too far away")
    name, recap = clean(payload["name"], 120), clean(payload["recap"], 6000)
    if not name or not recap:
        raise ValueError("Name and explicit shared recap required")
    token = secrets.token_urlsafe(32)
    return token, {"id": uuid4().hex, "name": name, "start": start, "end": end,
                   "expires": (last + timedelta(days=1)).isoformat(),
                   "recap": recap, "cast": clean(payload.get("cast", ""), 6000),
                   "allow_ai": payload.get("allow_ai") is True,
                   "token_hash": hashlib.sha256(token.encode()).hexdigest(),
                   "revoked": False, "entries": {}}


def authorized(invites, token, today):
    if not isinstance(token, str) or len(token) != 43 or not token.isascii():
        return None
    digest = hashlib.sha256(token.encode()).hexdigest()
    for item in invites.values():
        if hmac.compare_digest(item["token_hash"], digest) and not item["revoked"] and today.isoformat() <= item["expires"]:
            return item
    return None


def new_terminal_token(item):
    """Rotate a read-only secret, independent of the guest planner secret."""
    token = secrets.token_urlsafe(32)
    item["terminal_token_hash"] = hashlib.sha256(token.encode()).hexdigest()
    return token


def authorized_terminal(invites, token, today):
    """A terminal token never grants access to any planner operation."""
    if not isinstance(token, str) or len(token) != 43 or not token.isascii():
        return None
    digest = hashlib.sha256(token.encode()).hexdigest()
    for item in invites.values():
        stored = item.get("terminal_token_hash", "")
        if stored and hmac.compare_digest(stored, digest) and not item["revoked"] and today.isoformat() <= item["expires"]:
            return item
    return None


def terminal_view(item):
    """Strict projection: never return recap, cast, entries, or secrets."""
    published = item.get("terminal", {})
    return {"title": published.get("title", "North Pole Terminal"),
            "message": published.get("message", "Awaiting holiday transmission."),
            "date": published.get("date", "")}


def publish_terminal(item, day, title, message, today):
    """Explicitly publish one child-facing message within the invitation scope."""
    day = guest_day(item, day, today)
    title, message = clean(title, 120), clean(message, 8000)
    if not title or not message:
        raise ValueError("Title and transmission are required")
    item["terminal"] = {"date": day, "title": title, "message": message}
    return terminal_view(item)


def public_invite(item, include_entries=False):
    result = {k: item[k] for k in ("id", "name", "start", "end", "expires", "recap", "cast", "allow_ai", "revoked")}
    result["operations"] = item.get("operations", {})
    result["terminal_enabled"] = bool(item.get("terminal_token_hash"))
    result["terminal"] = terminal_view(item)
    if include_entries:
        result["entries"] = list(item["entries"].values())
    return result


def guest_day(item, value, today, recording=False):
    day = valid_day(value)
    if not item["start"] <= day <= item["end"]:
        raise ValueError("Outside invitation dates")
    if recording and day > today.isoformat():
        raise ValueError("Cannot record a future adventure")
    return day


SCENES = [
    ("Luggage inspection", "Sit one named elf beside an open travel bag and arrange the others around it as if checking their belongings. Put a sock on the leader like a hat.", "Travel bag, clean sock", "Santa: Luggage inspection complete. Who put the inspector in a sock? All personnel present; carry on!"),
    ("Emergency movie night", "Arrange the crew facing the TV with one elf holding the remote upside down. Put the silent extras in the audience.", "Remote, couch", "Santa: Movie night approved. The remote is NOT a microphone. Please keep the popcorn imaginary until the grown-ups say otherwise."),
    ("Unauthorized shoe convoy", "Line up a few clean shoes like vehicles. Seat the elves in or beside them; one elf is clearly driving the wrong way.", "Clean shoes", "Santa: The transportation department has received a report of a shoe traffic jam. Please remember that the left shoe is not a passing lane."),
    ("Blanket headquarters", "Arrange a folded blanket over the back of a couch and seat the crew around it. One elf peeks out from beneath the edge.", "Blanket, couch", "Santa: Headquarters has officially been relocated to Blanket Base. Personnel are reminded that napping is not a classified operation."),
    ("Snack audit", "Put one elf next to an empty bowl and the others around it in a semicircle as witnesses. Turn the bowl upside down.", "Empty bowl", "Santa: The snack audit is complete. The evidence is missing. The bowl has declined to comment."),
    ("Concert rehearsal", "Seat a named elf on a small box as a stage and arrange the others as a silent audience. Use a spoon as a pretend microphone.", "Small box, spoon", "Santa: Rehearsal approved. One encore only! Please stop trying to charge the audience admission."),
    ("North Pole fitness test", "Arrange a few elves doing silly stretches on a folded towel. One elf rests while everybody else is exercising.", "Towel", "Santa: Training results: excellent Christmas spirit, questionable flexibility. The rest break is not supposed to be longer than the workout."),
    ("Cushion mountain expedition", "Stack two couch cushions securely on the couch and place elves around the base with one seated on top.", "Cushions", "Santa: Expedition successful. The summit is approximately two cushions above sea level. No climbing real furniture, crew!"),
    ("Remote-control investigation", "Put a TV remote between two named elves and surround them with silent witnesses. One elf holds it backwards.", "Remote", "Santa: The investigation concludes that the remote was not missing. It was being held backwards. Case closed."),
    ("Christmas photo day", "Arrange the entire crew in a group photo pose, with one elf facing the wrong direction.", "Existing elves", "Santa: Personnel photo approved, except for the elf who is looking at the wall. Please try again next Christmas."),
]


def offline_mission(item, day, minutes, prompt=""):
    used = {e["title"] for e in item["entries"].values()}
    # Rotate by reveal date and prefer unused scenes. Simple offline ideas require no printing.
    offset = (date.fromisoformat(day) - date.fromisoformat(item["start"])).days
    ranked = SCENES[offset % len(SCENES):] + SCENES[:offset % len(SCENES)]
    words = set(prompt.lower().split())
    choices = [s for s in ranked if s[0] not in used] or ranked
    title, setup, materials, message = max(choices, key=lambda s: len(words & set(s[0].lower().split())))
    return {"title": title, "setup": setup + " Stage the remaining unnamed characters as silent extras.",
            "materials": materials, "message": message, "minutes": minutes, "source": "offline"}


def merge_guest_outcome(state, invite, entry):
    """Import a guest outcome exactly once without replacing an existing host row."""
    day = entry["date"]
    entry["imported"] = day not in state["journal"]
    if entry["imported"]:
        record_outcome(state, day, "backfilled", entry["title"] + ": " + entry["actual"],
                       "", invite["name"])
        state["journal"][day]["field_office_id"] = invite["id"]
    invite["entries"][day] = entry
