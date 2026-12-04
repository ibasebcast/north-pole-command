"""Administrator-only actions for the parent dashboard's MCP management API.

Expose explicit operations rather than arbitrary WebSocket commands, files or SQL.
Never return credentials, private data from other integrations, or raw storage paths.
All writes use the dashboard's shared transaction and preserve the existing store.
"""
from copy import deepcopy
from datetime import date

import voluptuous as vol
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError, Unauthorized
from homeassistant.helpers.service import async_register_admin_service

from .const import DOMAIN, VERSION
from .engine import COLLECTIONS, MISSION_FIELDS, OUTCOMES, initial_state, ai_context, ai_instructions, parse_ai_mission, valid_day

# Keep validation strict: reject unknown fields and cap untrusted text and page sizes.
def bounded_text(length=10000):
    return vol.All(str, vol.Length(max=length))


def day_value(value):
    try:
        return valid_day(value)
    except (TypeError, ValueError) as exc:
        raise vol.Invalid("Expected an ISO date (YYYY-MM-DD)") from exc


def ai_entity_value(value):
    if value and not value.startswith("ai_task."):
        raise vol.Invalid("Expected an ai_task entity ID or an empty string")
    return value


TEXT = bounded_text()
SHORT = bounded_text(120)
COLLECTION = vol.In(sorted(COLLECTIONS))
MISSION = {vol.Required(key): TEXT for key in MISSION_FIELDS}
EDIT_MISSION = {vol.Optional(key): TEXT for key in MISSION_FIELDS}
DATE = vol.Required("date")
PROFILE_FIELDS = {
    vol.Required("collection"): COLLECTION,
    vol.Required("name"): SHORT,
    vol.Optional("id"): bounded_text(80),
    vol.Optional("notes"): TEXT,
    vol.Optional("date"): vol.Any("", day_value),
    vol.Optional("household"): SHORT,
}
SETTING_FIELDS = {
    vol.Optional("ai_entity"): vol.All(SHORT, ai_entity_value),
    vol.Optional("notify_service"): SHORT,
    vol.Optional("reminder_time"): vol.Match(r"^(?:[01]\d|2[0-3]):[0-5]\d$"),
    vol.Optional("reminders"): bool,
    vol.Optional("share_context"): bool,
}
SCHEMAS = {
    "get_diagnostics": {},
    "get_settings": {},
    "update_settings": SETTING_FIELDS,
    "get_profiles": {vol.Required("collection"): COLLECTION},
    "save_profile": PROFILE_FIELDS,
    "delete_profile": {vol.Required("collection"): COLLECTION, vol.Required("id"): bounded_text(80)},
    "get_history": {vol.Optional("start_date"): day_value, vol.Optional("end_date"): day_value, vol.Optional("limit", default=30): vol.All(int, vol.Range(min=1, max=60)), vol.Optional("include_pending", default=False): bool},
    "get_mission": {DATE: day_value},
    "generate_mission": {DATE: day_value, vol.Optional("prompt", default=""): TEXT, vol.Optional("emergency", default=False): bool, vol.Optional("mode", default="auto"): vol.In(["auto", "ai", "offline"]), vol.Optional("preview", default=False): bool},
    "save_mission": {DATE: day_value, **MISSION, vol.Optional("minutes", default=15): vol.All(int, vol.Range(min=1, max=120))},
    "edit_mission": {DATE: day_value, **EDIT_MISSION},
    "record_outcome": {DATE: day_value, vol.Required("outcome"): vol.In(sorted(OUTCOMES)), vol.Optional("actual"): TEXT, vol.Optional("notes"): TEXT, vol.Optional("household"): SHORT},
    "approve_mission": {DATE: day_value},
    "publish_mission": {DATE: day_value},
    "get_terminal": {},
    "test_ai": {vol.Optional("entity_id"): vol.All(SHORT, ai_entity_value)},
}


def history_page(state, payload):
    """Newest first, limited to the requested date range and page size."""
    start = payload.get("start_date", "")
    end = payload.get("end_date", "9999-12-31")
    if start and start > end:
        raise ValueError("Start date must not follow end date")
    rows = [row for day, row in sorted(state["journal"].items(), reverse=True)
            if start <= day <= end and (payload.get("include_pending") or row["outcome"] != "pending")]
    limit = payload.get("limit", 30)
    return {"entries": rows[:limit], "total": len(rows), "truncated": len(rows) > limit}


def settings_view(state):
    """Only the integration's documented settings, never credentials."""
    return {key: state["settings"].get(key, default)
            for key, default in initial_state()["settings"].items()}


async def require_authenticated_admin(hass, call):
    """Require a real administrator identity even for services with no entity target.

    A context with no user is not sufficient for this private management interface.
    Ordinary non-admin users can still read the separate, approved terminal panel.
    """
    user_id = call.context.user_id
    user = await hass.auth.async_get_user(user_id) if user_id else None
    if user is None or not user.is_admin or not user.is_active:
        raise Unauthorized()


async def test_ai(hass, settings, entity_id):
    """Use a fictional prompt without any household context or persistent changes."""
    import asyncio

    entity = entity_id or settings.get("ai_entity", "")
    if not entity.startswith("ai_task."):
        raise ValueError("Select an AI Task entity first")
    if not hass.services.has_service("ai_task", "generate_data"):
        raise ValueError("AI Task service is unavailable")
    if hass.states.get(entity) is None:
        raise ValueError("The selected AI Task entity does not exist")
    context = ai_context(initial_state(), date.today().isoformat(),
                         "A fictional crew finds an upside-down inspection stamp.", True)
    try:
        response = await asyncio.wait_for(hass.services.async_call(
            "ai_task", "generate_data", {
                "entity_id": entity,
                "task_name": "North Pole Command anonymous connectivity test",
                "instructions": ai_instructions(context),
                "structure": {key: {"description": description, "selector": {"text": {"multiline": True}}, "required": True}
                              for key, description in MISSION_FIELDS.items()},
            }, blocking=True, return_response=True), timeout=90)
    except Exception as exc:
        raise ValueError("AI test failed; check the provider configuration and logs") from exc
    return {"ok": True, "entity_id": entity, "mission": parse_ai_mission(response, True)}


async def dispatch(hass, execute, service, payload):
    """Return only the requested slice of state, not the full parent journal."""
    state = await execute(hass, "get", {})
    if service == "get_diagnostics":
        settings = settings_view(state)
        entity = settings["ai_entity"]
        return {"version": VERSION, "loaded": True,
                "counts": {**{key: len(state[key]) for key in sorted(COLLECTIONS)},
                           "journal": len(state["journal"])},
                "ai_entity": entity, "ai_entity_exists": bool(entity and hass.states.get(entity) is not None),
                "ai_service_available": hass.services.has_service("ai_task", "generate_data"),
                "share_context": settings["share_context"], "actions": sorted(SCHEMAS)}
    if service == "get_settings":
        return settings_view(state)
    if service == "get_profiles":
        return {"collection": payload["collection"], "profiles": state[payload["collection"]]}
    if service == "get_history":
        return history_page(state, payload)
    if service == "get_mission":
        return {"date": payload["date"], "mission": state["journal"].get(payload["date"])}
    if service == "get_terminal":
        return {"terminal": state["terminal"]}
    if service == "test_ai":
        return await test_ai(hass, settings_view(state), payload.get("entity_id", ""))

    # Prepare and validate a single explicit mutation. Approval and publication
    # remain separate; generating or editing a draft cannot publish it.
    p = dict(payload)
    action = service
    preview = False
    if service == "update_settings":
        if p.get("ai_entity") and hass.states.get(p["ai_entity"]) is None:
            raise ValueError("The selected AI Task entity does not exist")
        action = "settings"
    elif service == "save_profile":
        action = "profile"
        if p.get("id"):
            previous = next((r for r in state[p["collection"]] if r["id"] == p["id"]), None)
            if previous is None:
                raise ValueError("Profile ID not found; omit ID to create a new profile")
            p = {**previous, **p}
    elif service == "delete_profile":
        if not any(r["id"] == p["id"] for r in state[p["collection"]]):
            raise ValueError("Profile ID not found")
    elif service == "generate_mission":
        mode = p.pop("mode", "auto")
        preview = p.pop("preview", False)
        p["ai"] = mode == "ai" or (mode == "auto" and bool(state["settings"].get("ai_entity")))
        action = "generate"
    elif service == "edit_mission":
        action = "edit_suggestion"
    elif service == "record_outcome":
        action = "outcome"
        row = state["journal"].get(p["date"], {})
        for key in ("actual", "notes", "household"):
            if key not in p and key in row:
                p[key] = row[key]
    elif service == "approve_mission":
        action = "approve"
    elif service == "publish_mission":
        action = "publish"
    elif service != "save_mission":
        raise ValueError("Unknown management action")

    result = await execute(hass, action, p, dry_run=preview)
    if service == "update_settings":
        return settings_view(result)
    if service in {"save_profile", "delete_profile"}:
        return {"ok": True, "collection": p["collection"], "profiles": result[p["collection"]]}
    if service == "publish_mission":
        return {"ok": True, "terminal": result["terminal"]}
    return {"ok": True, "preview": preview, "mission": result["journal"][p["date"]]}


def async_register_services(hass, execute):
    """Register strictly validated response-capable HA actions."""
    def handler_for(name):
        async def handle(call):
            await require_authenticated_admin(hass, call)
            try:
                return await dispatch(hass, execute, name, dict(call.data))
            except (ValueError, TypeError, KeyError) as exc:
                raise ServiceValidationError(str(exc)) from exc
            except HomeAssistantError:
                raise
            except Exception as exc:
                raise HomeAssistantError("North Pole Command action failed; check the system log") from exc
        return handle

    for name, fields in SCHEMAS.items():
        async_register_admin_service(
            hass, DOMAIN, name, handler_for(name),
            schema=vol.Schema(fields, extra=vol.PREVENT_EXTRA),
            supports_response=SupportsResponse.ONLY,
        )
