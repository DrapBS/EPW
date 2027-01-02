<div align="center">

# Enhanced Party Window

A redesigned BombSquad party window with animated visuals, customizable themes, chat tools, player utilities, and an enhanced interface.

<img src="assets/party-window.jpg" alt="Enhanced Party Window preview" width="900">

<br>

<img src="https://img.shields.io/badge/VERSION-v3.67-00c8e8?style=for-the-badge" alt="Version 3.67">
<img src="https://img.shields.io/badge/BOMBSQUAD_API-9-orange?style=for-the-badge" alt="BombSquad API 9">
<img src="https://img.shields.io/badge/LICENSE-MIT-00d68f?style=for-the-badge" alt="MIT License">
<img src="https://img.shields.io/badge/PLATFORM-ANDROID%20%7C%20PC%20%7C%20MAC-lightgrey?style=for-the-badge" alt="Platforms">

<br>

[Download](https://raw.githubusercontent.com/DrapBS/EPW/main/Enhanced_PartyWindow.py) •
[Report a Bug](https://github.com/DrapBS/EPW/issues) •
[Quick Usage](#quick-usage)

</div>

---

## Overview

Enhanced Party Window (EPW) improves the standard BombSquad party interface with a customizable visual style and a collection of convenience features. It is designed for BombSquad API 9

[![Download](https://img.shields.io/badge/Download-EnhancedPartyWindow-blue?style=for-the-badge)](https://github.com/DrapBS/EPW/releases/latest/download/Enhanced_PartyWindow.py)

## Screenshots

### Party Window
<div align="center">
  <img src="assets/party-window.jpg" alt="Main party window" width="900">
</div>

### Themes and visual settings
<div align="center">
  <img src="assets/theme-settings.jpg" alt="Theme settings" width="900">
  <br>
  <img src="assets/theme-list.jpg" alt="Available themes" width="900">
</div>

### Player profile
<div align="center">
  <img src="assets/profile.jpg" alt="Player profile window" width="900">
</div>

## Features

- **Custom Party Window:** redesigned layout, player list, and chat area.
- **Animated interface:** visual particles, stars, orbs, glow, and other UI effects.
- **Seasonal UI effect:** optional snowfall on the main menu and Party Window, with an On/Off option.
- **Holiday theme:** festive red-and-green chat colors and symbol markers, animated lights, and Party Window garland. The Christmas-star BombSquad wordmark and icy main-menu scene are enabled automatically by default, independently of the Party Window color theme; both can be switched off from the style menu. Main-menu art uses the asset handles already loaded by BombSquad's menu module, including on Android, with the native scene preserved if an asset is unavailable.
- **Theme system:** selectable themes, random theme, automatic theme, and custom colors.
- **Effect controls:** Off, Low, and High effect levels, with adjustable animation speed.
- **Chat utilities:** reply, translate, save, copy, chat history, quick replies, and command shortcuts.
- **Chat search and filters:** search recent game-held chat and saved messages by text or player; locally mute and manage individual players.
- **Saved messages:** keep up to 50 saved chat messages.
- **Settings backup:** export and restore EPW preferences, custom colors, saved messages, muted-player IDs, and EPW server favorites.
- **Player tools:** player actions, nickname management, and convenient command shortcuts.
- **Server Hub:** server history and favorites, search, sorting, ping refresh, and server entry management.
- **Profile and friends integration:** profile access, friends interface, and inbox-related features.
- **Notifications:** update notices, mention alerts, and configurable auto-greet behavior.
- **Automatic updates:** checks GitHub at startup and every 10 seconds while BombSquad is open, using a cache-busted 8 KB version check; downloads, validates, installs, and hot-reloads the full script only when a newer version is available.

*Some features depend on the BombSquad version, server state, and available game APIs.*
*Automatic updates require EPW to be installed, BombSquad to be running, and an internet connection; offline clients check again when they return online.*

## Themes

The theme system includes:

Aurora, Neon Pink, Lava, Ocean, Toxic, Galaxy, Candy, Gold Rush, Frost, Holiday, Sunset, Matrix, Midnight, and Rainbow.

You can also use custom colors, random theme selection, and automatic theme switching.

## Installation

1. Download `Enhanced_PartyWindow.py` from the repository.
2. Copy it into your BombSquad mods directory.

**Android:**
```text
/storage/emulated/0/Android/data/net.froemling.bombsquad/files/mods/
```

3. Restart BombSquad or reload your mods.
4. Open the party window and access the EPW controls.

## Quick Usage

- Open the BombSquad party window to use the redesigned interface.
- The Christmas-star wordmark and icy main-menu scene are on by default. Open the party window’s style menu and choose Holiday main menu: On/Off to control them. Choose Themes → Holiday separately for festive chat colors and symbol markers.
- Open Options → Menu snowfall to toggle the effect on the main menu and Party Window.
- Open Options → Settings backup to copy or restore EPW settings. Backups include saved messages, favorite server addresses, and muted-player IDs; keep them private.
- Open Options → Search chat to search the current game chat buffer and saved messages; use Player filter to choose an account name. EPW does not create or retain a separate transcript.
- Use a player's context menu to mute them locally; manage or unmute players from Options → Muted players. This only filters chat on your device.
- Use the chat controls for saved messages, replies, translation, and quick actions.
- Open the relevant player or server controls to access their available tools.

## Compatibility

- **BombSquad API:** 9
- **Target versions:** BombSquad 1.7.61+ and 1.8+
- **Platforms:** Android, PC, and Mac

Compatibility may vary between game builds. If a feature behaves differently on your build, report the exact BombSquad version and include the relevant log.

## Discord release notifications

To enable release announcements, add a repository Actions secret named `DISCORD_WEBHOOK_URL`. The webhook value stays in GitHub Actions and is never included in the plugin or release files. Notifications are skipped when the secret is not configured.

## Troubleshooting

- Confirm that `Enhanced_PartyWindow.py` is inside the correct `mods` directory.
- Check that the file was downloaded completely and has the correct `.py` extension.
- Reload the mods or restart BombSquad after replacing the file.
- EPW writes a startup confirmation and failures to the game log and to a rotating `Enhanced_PartyWindow.log` in the user Python/mods directory; include either log when reporting a problem. Holiday compatibility messages are prefixed `EPW Holiday:`. Windows GUI builds do not have a visible terminal, so check the in-game log or this file instead.
- On Android, the Christmas main-menu logo and scene are on by default and do not depend on the Party Window color theme. EPW v3.67 resolves the star and winter backdrop through BombSquad's already loaded main-menu asset handles, avoiding package-root import failures. If they are missing, check `Enhanced_PartyWindow.log` for `main menu Holiday visuals: on`, `star scene texture loaded`, and `Lake Frigid menu backdrop loaded`; errors after those lines identify which asset failed.

## Credits

**Project:** Drap  
**Contributors:** Nizar

- [GitHub Repository](https://github.com/DrapBS/EPW)
- [Discord Community](https://discord.gg/V8KnB54fUF)

---

<div align="center">
  Made for the BombSquad community.
</div>
