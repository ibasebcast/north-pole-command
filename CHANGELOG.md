## 0.5.0

- Expanded home and traveling kids' terminals into a Christmas Operations Center with daily fictional workshop progress, sleigh readiness, reindeer training, cocoa breaks and dispatch updates.
- New parent Operations display tab with explicitly published household label, elf crew, current mission, and optional positive Christmas spirit missions.
- Traveling parent can publish independent field assignment details without granting access to the home journal.
- Fullscreen home terminal, responsive card layout and cache-busted assets.
- Existing transmissions, historic journal and invitation credentials retained. No private profiles or actual monitoring data are copied into operations.
- Added operations projection, seasonal progress and validation tests.

## 0.4.1

- Separate read-only traveling kids’ terminal with independent, rotatable credentials, Christmas countdown, full-screen mode and automatic 15-second refresh.
- Guest planner can edit and explicitly publish a transmission without changing the host terminal or recording an actual adventure.
- Host can seed the guest terminal from an existing mission and create or replace kids’ links without changing existing parent invitations.
- Strict child-facing response projection, expiry/revocation checks and new credential-isolation regression tests.
- Updated README, service descriptions and JavaScript CI checks.

## 0.4.0

- Invite-only traveling field office, limited date ranges, expiration and revocation.
- Shared story recap, offline ideas, optional scoped AI, editable guest transmission and private photo uploads.
- Guest debriefs merge into continuity without overwriting host records.
- New admin Field offices tab and scoped admin services.

# North Pole Command v0.3.1

First branding maintenance release, including the full v0.3 development-preview feature set.

## Fixed
- Added the existing 256 × 256 PNG icon to `custom_components/north_pole_command/brand/icon.png`, the native custom integration branding location introduced in Home Assistant 2026.3.
- Home Assistant can use this square icon for both icon and logo views; separate square logo files are unnecessary.
- Preserved the original SVG/PNG dashboard artwork and Material Design sidebar icons.
- Bumped the integration manifest and frontend cache-busting version to 0.3.1.
- Updated the release workflow to publish the manifest version with its corresponding changelog, rather than hardcoded release notes. Version changes trigger the workflow.

## Included features
- Local mission planner with offline scenarios, emergency ideas, and optional Home Assistant AI Tasks (including Gemini).
- Elf personalities, family interests and wish lists, supplies, events, and calendar history.
- Historical backfill and daily debriefs; actual outcomes stay separate from suggested drafts.
- Contextual creative missions, editable Santa messages, printable props, and an approved-message terminal.
- Parent reminders and Home Assistant automation events.
- Sixteen authenticated administrator actions for diagnostics, profile management, history, mission creation/editing/generation, debriefs, approval/publication, settings and AI testing.
- Public README with privacy-filtered screenshots and a verified household deployment example.

## Installation / upgrade
Add this repository to HACS as a custom Integration, select v0.3.1 (enable prereleases if needed), download it and restart Home Assistant. Existing data is retained; no migration or reconfiguration is required. Native local branding requires Home Assistant 2026.3 or later. Older supported versions can still show the existing custom panel artwork. If a previously missing icon is cached, reload the frontend or clear the app/browser cache.

## Validation and limitations
The release workflow checks the packaged branding PNG and runs the existing engine unit tests, Python compilation and frontend JavaScript syntax validation before publication. The v0.3 management interface and Gemini workflow were exercised on a live installation. Direct browser rendering of the new integration tile and comprehensive permission-denial/browser/upgrade tests are not part of the automated suite. This is a development prerelease. AI context sharing is opt-in; review provider privacy terms. No family information is included in the code or release.
