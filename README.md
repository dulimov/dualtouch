# DualTouch

DualTouch is my companion project to [MineTouch](https://github.com/dulimov/minetouch), focused on using two touchscreen displays on one Linux computer. The goal is to make each screen a separate, comfortable Minecraft Bedrock play surface.

## Hardware and software

- ASRock BC-250.
- UPERFECT Delta Pro Touch: two 2560×1600 touchscreen panels.
- Bazzite Linux, GNOME Wayland, SDL3 and community MCPELauncher.

## Goals

- Keep each game window on its intended display.
- Handle fullscreen and per-display touch input reliably.
- Provide independent launch controls and audio handling.
- Preserve regular single-screen operation when a second display is unavailable.

Development and testing are ongoing. A configured window or a synthetic test alone does not establish that actual simultaneous gameplay works. Each player needs their own authorized game access.

## Scope

Only project-specific source, generic example configuration, documentation and tests intended for distribution belong here. Game binaries, world data, account information and device-specific private configuration are not included. This project is independent and is not affiliated with Mojang or Microsoft.

Upstream: [MCPELauncher](https://github.com/minecraft-linux/mcpelauncher-manifest). Third-party licenses and notices apply to their respective components.
