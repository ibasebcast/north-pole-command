# North Pole Command

Version 0.3.0, development preview. A local Home Assistant custom integration for planning fictional holiday elf adventures. No account or external AI is necessary for the built-in mission generator.

## Install manually

1. Extract the source archive. Copy `custom_components/north_pole_command` into your Home Assistant `/config/custom_components/` directory. Do not nest the folder twice.
2. Restart Home Assistant.
3. Open Settings > Devices & services > Add integration > North Pole Command. Submit the setup form.
4. Open **North Pole Command** in the sidebar. **North Pole Terminal** is the separate approved-message display.

HACS repository metadata is included. Once the source is hosted in an accessible GitHub repository, add its URL in HACS > Custom repositories as an Integration. This archive is not a published HACS release.

## Daily workflow

- Choose the **morning reveal date** in Mission planner.
- Generate a local idea, a five-minute emergency idea, or an optional AI task. Edit the draft and save it.
- Print the prop from your browser (choose Save as PDF to create a PDF file). Approve and publish only when you want the North Pole Terminal to show the message.
- Next day, answer **Did you use this idea?** Mark it used, modified, replaced, skipped, or pending. Record the actual setup and any reactions. Used ideas automatically copy the setup into the actual field if left blank.
- For earlier days, use Calendar & history, select any date, and choose Historical entry / before installation. Enter what happened, then save. No generated plan is required. The history stores the original suggestions separately from actual outcomes. Regenerating an idea does not overwrite the actual journal. Calendar dates persist across years.
- Set up optional reminders in Settings with a private `notify.mobile_app_...` service and a time. Reminders run December 1–25 and ask about yesterday's pending entry as well as tonight's plan.

## Profiles and privacy

Add elf names/personality notes, family interests and wish lists, supplies, events, and optional household labels. These are stored in Home Assistant's local `.storage/north_pole_command` file and included in normal HA backups. Treat backups as private. The parent panel and all write/read operations for the private journal require a Home Assistant admin. The terminal returns only the approved title and message to authenticated users. Use a non-admin account for the staged reveal. Don't put private information in a published message. Anyone with access to the terminal can read the current approved message.

The generator runs locally until an AI Task entity is selected. AI becomes the default for mission generation after setup. AI uses a configured HA `ai_task` entity via `ai_task.generate_data`. It sends supplies and the prompt to that provider when you generate a mission. Offline generation remains available. If you enable profile/history sharing, it also sends the prior actual adventures and elf, family, and event profiles. Review the draft before publication. AI providers may incur costs. No API credentials are stored by this integration. Use a local AI provider if desired.

## Automations

The following Home Assistant events can trigger existing automations, e.g., lights, speakers or notifications. No devices are operated by the integration itself.

```yaml
triggers:
  - trigger: event
    event_type: north_pole_command_published
actions:
  - action: light.turn_on
    target:
      entity_id: light.example
```

`north_pole_command_published` includes `date`. `north_pole_command_debriefed` includes `date` and `outcome`. Replace the sample light with your own entity. No personal information is included in the events.

## Development status

Implemented: local persistent journal, editable drafts and preserved suggestion history, historical entries, debrief prompts, profiles, inventory keywords, events, optional AI tasks, approved-only terminal, browser printing, reminder settings and automation events. The offline generator uses contextual scenario matching, avoids prior drafts and assigns active elves. It is not a language model. AI uses a detailed creative brief, recent actual adventures (opt-in), profile roles, relevant events and earlier draft titles. It produces complete printable prop text separately from Santa communications. Household labels are not separate access-control partitions. One adventure per reveal date is supported.

Not included in this preview: scanned wish-list OCR, photo uploads, native PDF generation, live Santa chat, automated printer integration, automatic Family Hub synchronization, sleigh tracking, or a full multi-household scheduler. The AI, HA registration and UI are not validated in a running Home Assistant instance yet. Browser print supports a basic single-page prop, not a full document layout engine.

## Tests

Run `python -m unittest discover -s tests -v`, `python -m compileall -q custom_components`, and `node --check custom_components/north_pole_command/frontend/panel.js`.

## Administrator management actions (0.3.0)

North Pole Command registers explicit, response-capable Home Assistant actions.
They are discoverable by compatible MCP connections and Developer Tools > Actions.
Each requires an authenticated, active administrator, including reads. No
filesystem, shell, raw database, generic WebSocket or arbitrary service proxy
is exposed. Automations without an authenticated administrator context cannot
invoke these private management actions.

Actions in the `north_pole_command` domain:

- `get_diagnostics`, `get_settings`, `update_settings`
- `get_profiles`, `save_profile`, `delete_profile`
- `get_history`, `get_mission`
- `generate_mission` (auto/AI/offline; optional preview), `save_mission`, `edit_mission`
- `record_outcome`, `approve_mission`, `publish_mission`, `get_terminal`, `test_ai`

The dashboard and management actions share the same storage lock and save path.
Generation does not publish. Manual drafts require all seven mission fields and
approval before publishing. The AI test uses invented details and does not write
anything. Existing data is retained without a storage migration. AI profile and
history sharing remains opt-in. Only grant MCP access to a trusted administrator.

Example diagnostic action (response only):

```yaml
action: north_pole_command.get_diagnostics
data: {}
```
