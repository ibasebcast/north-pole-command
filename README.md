# North Pole Command

Version 0.1.0, development preview. A local Home Assistant custom integration for planning fictional holiday elf adventures. No account or external AI is necessary for the built-in mission generator.

## Install manually

1. Copy `custom_components/north_pole_command` into your Home Assistant `/config/custom_components/` directory.
2. Restart Home Assistant.
3. Open Settings > Devices & services > Add integration > North Pole Command.
4. Open **North Pole Command** in the sidebar. **North Pole Terminal** is the separate approved-message display.

For HACS, add this repository as a custom repository of type Integration. This is a development preview, not a tagged release.

## Daily workflow

Choose a morning reveal date, generate or edit a mission, print props from the browser, and approve and publish the message when ready. After the reveal, record whether the suggestion was used, modified, replaced, or skipped, and describe what actually happened. Backfill earlier dates using Calendar & history. Actual outcomes are stored separately from suggestions and preserved during regeneration.

## Privacy

Profiles and the journal are stored in Home Assistant's local storage. Parent operations require an administrator account. The authenticated terminal only returns the approved title and message. Use a non-admin account for the staged reveal. Optional Home Assistant AI Tasks can send the prompt and supplies to the configured AI provider; profile and history sharing is opt-in. Review content before publishing.

## Development status

Local journal, mission generator, profiles, inventory, optional AI tasks, printable browser props, separate terminal, reminders and automation events are implemented. OCR, photo uploads, native PDF generation, live Santa chat, printer integration, Family Hub synchronization and a full multi-household scheduler are not included. Home Assistant runtime validation remains pending.

## Testing

Run `python -m unittest discover -s tests -v`, `python -m compileall -q custom_components`, and `node --check custom_components/north_pole_command/frontend/panel.js`.
