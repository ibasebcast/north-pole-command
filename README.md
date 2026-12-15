# North Pole Command

![North Pole Command logo](custom_components/north_pole_command/frontend/icon.png)

A Home Assistant custom integration for planning creative holiday elf adventures, keeping a continuing story, and staging North Pole communications. Version **0.3.1** is a development preview tested in an active household installation. The built-in offline generator requires no account or external AI provider.

[![Tests](https://github.com/ibasebcast/north-pole-command/actions/workflows/tests.yml/badge.svg)](https://github.com/ibasebcast/north-pole-command/actions/workflows/tests.yml)

## Screenshots and real-world deployment

### Mission planner

![Mission planner with an approved sleigh inspection adventure](docs/screenshots/planner-preview.png)

*Current v0.3.0 frontend rendered in a local browser with a privacy-filtered, abbreviated copy of an actual saved mission. This is a reproduction of the active workflow, not a direct remote capture.*

### North Pole Terminal

![North Pole Terminal displaying the approved Santa transmission](docs/screenshots/terminal-preview.png)

*Current frontend rendered locally with an approved transmission retrieved from the running installation. Household location and family activity references have been removed for publication.*

### Actual mobile installation

![Cropped screenshot of the mission planner in an earlier mobile Home Assistant session](docs/screenshots/mobile-mission.png)

*Actual mobile screenshot from an earlier development build in the same installation, cropped and resized to omit private information. This shows the original offline mission workflow, rather than the current AI-enabled interface.*

### Field validation (December 2026)

The integration is running in an everyday Home Assistant OS installation, not just a test environment. Live diagnostics confirmed:

| Component | Verified deployment |
| --- | --- |
| Home Assistant Core | 2026.12.0 |
| Home Assistant OS | 18.5.rc1 |
| North Pole Command | 0.3.0 |
| Registered elf profiles | 4 |
| Family profiles | 3 |
| Mission journal entries | 4 |
| AI provider | Google Gemini via Home Assistant AI Tasks |
| Management interface | 16 registered administrator-only actions |

During field testing, the integration was updated through the Home Assistant update entity and loaded successfully after restart. Existing profiles and journal entries were retained. Structured Gemini generation, profile and history retrieval, profile creation/editing, historical debrief editing, mission generation in preview mode, saving and editing a custom draft, approval, and publication to the separate terminal were exercised against the running installation. The published title and message were read back successfully. This is a working deployment, not a claim that every feature or security scenario has undergone comprehensive testing.

One example storyline progressed from an elf arrival to a secret Santa communication and then a sleigh decoration repair adventure. The next approved mission, **The Sleigh Bureau of Licensing & Repairs**, extends the actual recorded story with a humorous sleigh inspection and printable touring permit. Previous suggestions remain in the journal and the next adventure is pending until a parent records what really happened.

No children's names, wish lists, account details, addresses or raw household journal exports are included in these screenshots.

## Install manually

1. Extract the source archive. Copy `custom_components/north_pole_command` into your Home Assistant `/config/custom_components/` directory. Do not nest the folder twice.
2. Restart Home Assistant.
3. Open Settings > Devices & services > Add integration > North Pole Command. Submit the setup form.
4. Open **North Pole Command** in the sidebar. **North Pole Terminal** is the separate approved-message display.

## Install using HACS

1. In HACS, open **Custom repositories**.
2. Add `https://github.com/ibasebcast/north-pole-command` with category **Integration**.
3. Download the desired tagged development release (or select `main` for the development branch).
4. Restart Home Assistant, then add the integration under **Settings > Devices & services**.

HACS metadata is included and installation/update from the GitHub development branch has been exercised on a live system. Development prereleases are published on the Releases page; enable prereleases in HACS if needed.

## Daily workflow

- Choose the **morning reveal date** in Mission planner.
- Generate a local idea, a five-minute emergency idea, or an optional AI task. Edit the draft and save it.
- Print the prop from your browser (choose Save as PDF to create a PDF file). Approve and publish only when you want the North Pole Terminal to show the message.
- Next day, answer **Did you use this idea?** Mark it used, modified, replaced, skipped, or pending. Record the actual setup and any reactions. Used ideas automatically copy the setup into the actual field if left blank.
- For earlier days, use Calendar & history, select any date, and choose Historical entry / before installation. Enter what happened, then save. No generated plan is required. The history stores the original suggestions separately from actual outcomes. Regenerating an idea does not overwrite the actual journal. Calendar dates persist across years.
- Set up optional reminders in Settings with a private `notify.mobile_app_...` service and a time. Reminders run December 1–25 and ask about yesterday's pending entry as well as tonight's plan.

## Profiles and privacy

Add elf names/personality notes, family interests and wish lists, supplies, events, and optional household labels. These are stored in Home Assistant's local `.storage/north_pole_command` file and included in normal HA backups. Treat backups as private. The parent panel and all write/read operations for the private journal require a Home Assistant admin. The terminal returns the approved title and message and explicitly published operations details to authenticated users. Use a non-admin account for the staged reveal. Don't put private information in a published message. Anyone with access to the terminal can read the current approved message.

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

Not included in this preview: scanned wish-list OCR, photo uploads, native PDF generation, live Santa chat, automated printer integration, automatic Family Hub synchronization, sleigh tracking, or a full multi-household scheduler. Home Assistant registration, structured AI generation and the management workflow have been exercised on a running installation; comprehensive runtime, browser compatibility, permission-denial and upgrade testing remain incomplete. Browser print supports a basic single-page prop, not a full document layout engine.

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

## Integration branding

Starting in 0.3.1, the native integration icon is bundled at `brand/icon.png` for Home Assistant 2026.3 and newer. The custom panels retain their original artwork. If the old missing image is cached, reload the frontend after upgrading. See [release notes](CHANGELOG.md).


## Traveling Field Office (Operation Ohana)

In the admin panel, choose **Field offices**. Create a private invitation for a date range of up to 31 days, and explicitly enter the recap and cast details to share. Copy the one-time-displayed link; use an externally reachable HTTPS URL. The recipient does not need a Home Assistant account. The link grants access to the selected story context and guest-only actions, not to other Home Assistant features. Revoke it at any time. It expires after the day following the selected end date. A remote reverse proxy or Home Assistant Cloud connection must allow the dedicated endpoint and static assets; no additional port forwarding is required if your existing remote access supports these paths.

Guests choose a quick offline idea or optional AI generation (only with host consent), edit and display a transmission, and log actual adventures with an optional resized JPEG. Photos are private Home Assistant storage files, not public web assets. Guest history imports into unoccupied host journal dates; occupied dates are retained separately and included in future story context. Guests cannot change host records or publish to the host terminal. Links are bearer secrets: share privately, not publicly. The recipient can reopen the original invitation; the secret is removed from the browser address bar after loading. A guest may record only within the authorized date range and cannot record future dates. Do not share sensitive personal information in the recap or guest journal.

### Separate kids' terminal (v0.4.1)

The guest planner now supports editing and explicitly publishing a child-facing message to an independent, read-only terminal. In **Field offices**, select **Create / replace kids’ link**, then share that link separately from the parent invitation. Guests can also create or replace the kids' link from their own planner. Rotating the kids' link invalidates the previous one without changing the parent invitation. The host can copy an existing mission's title and message to the guest terminal using **Copy host transmission**. The terminal refreshes every 15 seconds, displays a Christmas countdown and offers full-screen mode. It never returns private recaps, profiles, photos, notes, or planning operations. Publishing does not record an actual adventure, or alter the host's terminal. Existing v0.4.0 invitations are supported without re-creation; create a kids' link to enable the new reader. Share both links privately. Remote access still depends on the host's HTTPS configuration.


### Christmas Operations Center (v0.5.0)

The home terminal now includes fictional daily workshop progress, Christmas Eve readiness, reindeer training, cocoa breaks and dispatch updates. In the parent panel, open **Operations display** to publish a household label, elf crew, current mission and optional positive encouragement for individual family members. These fields are intentionally public to terminal readers; private family profiles, notes and actual journal entries are never automatically copied. Workshop percentages are seasonal storytelling, not actual gift tracking or a promise of gifts.

The traveling field office has separate public mission details that its invited parent can publish independently. Both terminals refresh every 15 seconds and offer full-screen mode. Existing messages and invitations continue to work. Update through HACS and restart Home Assistant to load the new version.
