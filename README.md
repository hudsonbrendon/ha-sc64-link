<p align="center">
  <img src="custom_components/sc64_link/brand/logo@2x.png" alt="SummerCart64 Link" height="128">
</p>

# SummerCart64 Link for Home Assistant

> **Retired.** The SC64 Link now speaks MQTT (firmware 0.9.0 and later), and with MQTT
> discovery Home Assistant finds it through its own MQTT integration, with nothing to
> install: see [MQTT in the SC64 Link's README](https://github.com/hudsonbrendon/sc64-link#mqtt).
> This integration is no longer maintained and does not know about the Link's optional
> password (firmware 0.10.0). The repository is kept, read-only, for reference.

[![Tests](https://github.com/hudsonbrendon/ha-sc64-link/actions/workflows/tests.yml/badge.svg)](https://github.com/hudsonbrendon/ha-sc64-link/actions/workflows/tests.yml)
[![Hassfest](https://github.com/hudsonbrendon/ha-sc64-link/actions/workflows/hassfest.yml/badge.svg)](https://github.com/hudsonbrendon/ha-sc64-link/actions/workflows/hassfest.yml)
[![HACS](https://github.com/hudsonbrendon/ha-sc64-link/actions/workflows/validate.yml/badge.svg)](https://github.com/hudsonbrendon/ha-sc64-link/actions/workflows/validate.yml)
[![Release](https://img.shields.io/github/v/release/hudsonbrendon/ha-sc64-link?sort=semver)](https://github.com/hudsonbrendon/ha-sc64-link/releases)
[![Downloads](https://img.shields.io/github/downloads/hudsonbrendon/ha-sc64-link/total)](https://github.com/hudsonbrendon/ha-sc64-link/releases)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.10.0%2B-18BCF2?logo=homeassistant&logoColor=white)](https://www.home-assistant.io/)
[![License](https://img.shields.io/github/license/hudsonbrendon/ha-sc64-link)](LICENSE)

The **SC64 Link** is an ESP32-S3 Wi-Fi dongle for the USB port of a
[SummerCart64](https://summercart64.dev), the Nintendo 64 flash cartridge. It
puts the cartridge on the network and brings
[RetroAchievements](https://retroachievements.org) to real hardware. This
integration talks to its local HTTP API (no cloud, no account in Home
Assistant) and gives you:

- **Game** being played and what the player is doing in it (**Activity**, the
  RetroAchievements rich presence: "Karting as Mario on 50cc Luigi Raceway").
- **Achievements** unlocked, total, remaining (with the list as attributes),
  **progress** in % and **points**.
- An **event entity** fired on every unlock, with title, description, points,
  badge and game, plus a **Last achievement** sensor that survives restarts.
- **Images**: the icon of the game and the badge of the last achievement.
- **Playing** (a game is running and being tracked) and **Cartridge**
  (connected to the Link) binary sensors.
- A **notify entity** and a test button that draw a box on the TV, over the
  running game.
- Controls: achievements on/off, the headline of the box, restart.
- Diagnostics: cartridge firmware, Wi-Fi signal, free memory, uptime, last
  restart reason, RetroAchievements account.

The Link is found by itself on the network (zeroconf).

## Installation

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=hudsonbrendon&repository=ha-sc64-link&category=integration)

1. Add this repository to HACS as a custom integration and install it.
2. Restart Home Assistant.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=sc64_link)

## Configuration

A Link on the same network shows up under **Settings → Devices & services**
as discovered: confirm and it is done. To add it by hand, the only field is
its address:

| Field | Notes |
|---|---|
| Host | `sc64link.local` (the default) or the IP address of the Link. |

The Wi-Fi network and the RetroAchievements account are set on the Link's own
page (`http://sc64link.local/`); the password never goes through Home
Assistant. When the address changes, discovery updates the entry.

## Entities

| Entity | Type | Notes |
|---|---|---|
| Game | sensor | Keeps the last game after it closes; `game_id` and `icon` as attributes. |
| Activity | sensor | Rich presence, when the game has one. |
| Achievements unlocked / total | sensor | Of the game above. |
| Achievements remaining | sensor | Attribute `achievements`: title, points and unlocked of each one. |
| Progress | sensor | % of the achievements unlocked. |
| Points | sensor | Points earned in the game. |
| Last achievement | sensor | Title; description, points, badge, game and time as attributes. |
| Achievement | event | `unlocked`, with `title`, `description`, `points`, `badge`, `game`. |
| Game icon, Last achievement badge | image | |
| Playing | binary sensor | A game is running and its achievements are being evaluated. |
| Cartridge | binary sensor | The SummerCart64 answers on the USB port. |
| TV box | notify | Draws the message in a box over the running game. |
| Achievements | switch | RetroAchievements on/off. |
| Box headline | text | First line of the "achievement unlocked" box. |
| Show test box on TV, Restart | button | |
| Cartridge firmware, Wi-Fi signal, Free memory, Uptime, Last restart reason, RetroAchievements account | sensor | Diagnostic. |

### Automation examples

Flash a light on every achievement:

```yaml
triggers:
  - trigger: state
    entity_id: event.sc64_link_achievement
actions:
  - action: light.turn_on
    target:
      entity_id: light.living_room
    data:
      flash: short
```

Show a message on the TV while playing:

```yaml
actions:
  - action: notify.send_message
    target:
      entity_id: notify.sc64_link_tv_box
    data:
      message: Dinner is ready
```

## Notes

- The box (test button, notify) is only drawn while a game is running.
- Polling is local, every 5 seconds. The Link serves one request at a time
  and is busy while a game loads, so entities only become unavailable after
  three polls in a row went unanswered.
- More than one achievement between two polls still fires one event each.
- No authentication: the Link belongs on a trusted network.

## Tested with

SC64 Link firmware **0.8.0** on a SummerCart64 with firmware 2.20.2.

## Credits

The logo is the [SummerCart64](https://github.com/Polprzewodnikowy/SummerCart64)
logo by Mateusz Faderewski (GPL-3.0) with "LINK" added.

## License

[MIT](LICENSE)
