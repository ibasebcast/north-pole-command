"""Register authenticated panels and a persistent mission journal."""
import asyncio
import logging
from pathlib import Path
from copy import deepcopy
import voluptuous as vol
from homeassistant.components import websocket_api, panel_custom, frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.helpers.storage import Store
from homeassistant.helpers.event import async_track_time_change
from .const import DOMAIN, VERSION
from .operations import operations_view, save_operations
from homeassistant.util import dt as dt_util
from .services import async_register_services
from .field_office import register as register_field_office, admin as field_office_admin
from .engine import (initial_state, save_profile, journal_entry, record_outcome, generate, history, valid_day, clean, COLLECTIONS, MISSION_FIELDS, ai_context, ai_instructions, parse_ai_mission)

_LOGGER = logging.getLogger(__name__)

async def async_setup(hass, config):
    hass.data.setdefault(DOMAIN, {})
    websocket_api.async_register_command(hass, admin_command)
    websocket_api.async_register_command(hass, terminal_command)
    async_register_services(hass, async_execute_admin_action)
    register_field_office(hass)
    await hass.http.async_register_static_paths([StaticPathConfig(f"/north_pole_command_static", str(Path(__file__).parent / "frontend"), False)])
    return True

async def async_setup_entry(hass, entry):
    store = Store(hass, 1, DOMAIN)
    state = initial_state()
    state.update(await store.async_load() or {})
    runtime = {"store": store, "state": state, "lock": asyncio.Lock()}
    hass.data[DOMAIN]["runtime"] = runtime
    for path, name, icon, admin, element in [("north-pole-command", "North Pole Command", "mdi:home-snowflake", True, "npc-parent-panel"), ("north-pole-terminal", "North Pole Terminal", "mdi:pine-tree", False, "npc-terminal-panel")]:
        await panel_custom.async_register_panel(hass, frontend_url_path=path, webcomponent_name=element, sidebar_title=name, sidebar_icon=icon, module_url=f"/north_pole_command_static/panel.js?v={VERSION}", embed_iframe=False, require_admin=admin)

    async def reminder(now):
        settings = state["settings"]
        if not settings.get("reminders") or now.strftime("%H:%M") != settings.get("reminder_time"):
            return
        if now.month != 12 or now.day > 25:
            return
        service = settings.get("notify_service", "")
        if not service.startswith("notify."):
            return
        # Ask about yesterday's plan as well as tonight's setup, without child-facing details.
        from datetime import timedelta
        yesterday = (now.date() - timedelta(days=1)).isoformat()
        pending = state["journal"].get(yesterday, {}).get("outcome") == "pending"
        message = "Time to plan tonight's elf adventure." + (" Did you use yesterday's idea? Record what actually happened in North Pole Command." if pending else "")
        await hass.services.async_call("notify", service.split(".", 1)[1], {"message": message, "title": "North Pole Command"})
    entry.async_on_unload(async_track_time_change(hass, reminder, second=0))
    return True

async def async_unload_entry(hass, entry):
    for path in ("north-pole-command", "north-pole-terminal"):
        frontend.async_remove_panel(hass, path)
    hass.data[DOMAIN].pop("runtime", None)
    return True

@websocket_api.websocket_command({vol.Required("type"): DOMAIN + "/terminal"})
@websocket_api.async_response
async def terminal_command(hass, connection, msg):
    runtime = hass.data.get(DOMAIN, {}).get("runtime")
    if not runtime:
        connection.send_error(msg["id"], "not_loaded", "Integration not loaded")
        return
    state = runtime["state"]
    connection.send_result(msg["id"], {**deepcopy(state["terminal"]),
        "operations": operations_view(dt_util.now().date(), state.get("operations"))})

@websocket_api.websocket_command({vol.Required("type"): DOMAIN + "/admin", vol.Required("action"): str, vol.Optional("payload", default={}): dict})
@websocket_api.require_admin
@websocket_api.async_response
async def admin_command(hass, connection, msg):
    try:
        if msg["action"].startswith("field_office_"):
            result = await field_office_admin(hass, msg["action"].removeprefix("field_office_"), msg["payload"])
        else:
            result = await async_execute_admin_action(hass, msg["action"], msg["payload"])
        connection.send_result(msg["id"], result)
    except (ValueError, KeyError, TypeError) as exc:
        connection.send_error(msg["id"], "invalid_request", str(exc))
    except Exception as exc:
        _LOGGER.warning("North Pole operation failed (%s)", type(exc).__name__)
        connection.send_error(msg["id"], "operation_failed", "Operation failed. Check the AI configuration or Home Assistant logs.")


async def async_execute_admin_action(hass, action, p, *, dry_run=False):
    """Shared transaction for authenticated parent panel and scoped service actions.

    The service layer validates permissions and payloads before calling this function.
    A dry run never changes the journal, publishes a message or emits events.
    """
    runtime = hass.data.get(DOMAIN, {}).get("runtime")
    if not runtime:
        raise ValueError("North Pole Command is not loaded")
    async with runtime["lock"]:
        state = deepcopy(runtime["state"])
        if action == "get":
            return state
        if action == "profile":
            save_profile(state, p["collection"], p)
        elif action == "delete_profile":
            c = p["collection"]
            if c not in COLLECTIONS:
                raise ValueError("Unknown collection")
            state[c] = [r for r in state[c] if r["id"] != p["id"]]
        elif action == "generate":
            day = valid_day(p["date"])
            row = journal_entry(state, day)
            suggestion = generate(state, day, bool(p.get("emergency")), p.get("prompt", ""))
            if p.get("ai"):
                settings = state["settings"]
                entity = settings.get("ai_entity", "")
                if not entity.startswith("ai_task."):
                    raise ValueError("Configure an AI task entity first")
                if not hass.services.has_service("ai_task", "generate_data"):
                    raise ValueError("AI Task service unavailable; check your Home Assistant AI integration")
                emergency = bool(p.get("emergency"))
                context = ai_context(state, day, p.get("prompt", ""), emergency)
                try:
                    response = await asyncio.wait_for(hass.services.async_call(
                        "ai_task", "generate_data", {
                            "entity_id": entity,
                            "task_name": "North Pole Command creative mission",
                            "structure": {k: {"description": description, "selector": {"text": {"multiline": True}}, "required": True} for k, description in MISSION_FIELDS.items()},
                            "instructions": ai_instructions(context),
                        }, blocking=True, return_response=True), timeout=90)
                except TimeoutError as exc:
                    raise ValueError("AI generation timed out. Try again or choose an offline idea.") from exc
                except Exception as exc:
                    _LOGGER.warning("North Pole AI provider request failed (%s)", type(exc).__name__)
                    raise ValueError("AI provider failed. Check the selected AI Task entity, model, and provider configuration. Your existing draft is unchanged.") from exc
                suggestion = parse_ai_mission(response, emergency)
            # Never overwrite the actual history when regenerating a suggestion.
            row.setdefault("previous_suggestions", [])
            if row["suggestion"]:
                row["previous_suggestions"].append(row["suggestion"])
            row.update(suggestion=suggestion, approved=False)
        elif action == "outcome":
            record_outcome(state, p["date"], p["outcome"], p.get("actual", ""), p.get("notes", ""), p.get("household", ""))
        elif action == "save_mission":
            row = journal_entry(state, p["date"])
            suggestion = {key: clean(p[key]) for key in MISSION_FIELDS}
            if not all(suggestion.values()):
                raise ValueError("All mission fields must contain text")
            suggestion.update(source="manual", minutes=p.get("minutes", 15))
            if row["suggestion"]:
                row.setdefault("previous_suggestions", []).append(row["suggestion"])
            row.update(suggestion=suggestion, approved=False)
        elif action == "edit_suggestion":
            row = journal_entry(state, p["date"])
            if not row["suggestion"]:
                raise ValueError("Generate a suggestion first")
            for key in MISSION_FIELDS:
                if key in p:
                    row["suggestion"][key] = clean(p[key])
            row["approved"] = False
        elif action == "approve":
            row = journal_entry(state, p["date"])
            if not row["suggestion"]:
                raise ValueError("No suggestion to approve")
            row["approved"] = True
        elif action == "publish":
            row = journal_entry(state, p["date"])
            if not row["approved"]:
                raise ValueError("Approve the mission first")
            state["terminal"] = {"title": row["suggestion"]["title"], "message": row["suggestion"]["message"]}
        elif action == "operations":
            state["operations"] = save_operations(p)
        elif action == "settings":
            for key in ("ai_entity", "notify_service", "reminder_time"):
                if key in p:
                    state["settings"][key] = clean(p[key], 120)
            for key in ("reminders", "share_context"):
                if key in p:
                    state["settings"][key] = bool(p[key])
        else:
            raise ValueError("Unknown action")
        if dry_run:
            return state
        await runtime["store"].async_save(state)
        runtime["state"].clear()
        runtime["state"].update(state)
        if action == "publish":
            hass.bus.async_fire(DOMAIN + "_published", {"date": p["date"]})
        elif action == "outcome":
            hass.bus.async_fire(DOMAIN + "_debriefed", {"date": p["date"], "outcome": p["outcome"]})
        return state
