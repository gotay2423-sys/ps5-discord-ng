# ps5-discord-ng

Standalone PS5 (**FW 13.20 & 13.60**) payload that enables Discord Game Base UI and two-way DAVE E2EE voice chat **without PSN**, **without country restrictions**, and **without 13.60 age-assurance gating**.

![PS5 Game Base Discord](assets/discord-gamebase.jpg)

## User Flow (No PC / No DevTools)
1. Send or autoload `out/ps5-discord-ng.elf` on your PS5.
2. On first run (no saved credentials), the PS5 shows a notification:
   `Discord NG: Open http://<ps5-ip>:8099 to sign in`
3. Open that URL on your phone or browser:
   - Scan the **Discord QR code** (rendered locally as SVG on the PS5) or tap **Open in Discord App** on your phone and confirm login — powered by Discord Remote Auth v2 (`wss://remote-auth-gateway.discord.gg/?v=2`) with RSA-2048 OAEP-SHA256 running directly on the PS5 via `libSceLibreSsl3.sprx`.
   - Or use the collapsible **Manual token** fallback.
4. Your token is encrypted at rest in `/data/discord_ng/vault.bin` (`0600`) using **AES-256-GCM** with a console-bound key derived from the PS5's `OpenPsId` + random salt, and the setup HTTP server shuts down immediately.
5. `ps5-discord-ng.elf` hooks `SceShellUI` (`Sce.Vsh.DiscordAccessor.dll.sprx`) and `ScePartyDaemon` (`NPXS40109`), then stays resident watching `SceDiscordDaemon` to patch `libdiscord.sprx + 0xd6997` (`max_dave_protocol_version = 1`) whenever a voice call starts.

To re-authenticate later, create an empty `/data/discord_ng/reauth` file (or delete `/data/discord_ng/vault.bin`) and re-run `ps5-discord-ng.elf`.

## PC Companion (serve.py on :8000)

A Lonely-host-style PC companion ships with the repo (stdlib only, no pip installs):

```bat
python serve.py
```

Then open **http://localhost:8000** on your PC.

- **PS5 IP + status pills** — live reachability check of elfldr `:9021` and ftpsrv `:2121`.
- **Send Payload** — pushes `out/ps5-discord-ng.elf` to `<ps5-ip>:9021` in one click.
- **Manual Token / Switch Account** — uploads `/data/discord_ng/token.txt` (+ `mode.txt`) over FTP `:2121`, then re-sends the payload so `main.c` encrypts it into `vault.bin`, deletes the plaintext, and **hot-updates the live caves without rebooting**.
- **Re-open :8099 Setup** — creates `/data/discord_ng/reauth` via FTP and re-sends the payload, so the on-console QR/manual setup page (`:8099`) opens again.
- **Live Log Viewer** — fetches `/data/discord_ng/discord_ng.log` and `state.txt` over FTP `:2121` every 5 s.

The on-console `:8099` setup flow (`src/setup_http.c`) remains fully standalone and works with **no PC at all**; `serve.py` is an optional convenience layer. Routing is direct (no MITM proxy, no voice/WebRTC relay through the PC): Discord UI + voice traffic goes straight from the PS5 to Discord.

## Network Notes

- **nanoDNS**: must **only block Sony/PSN domains** while letting Discord resolve:
  `discord.com`, `gateway.discord.gg`, `*.discord.media` (and `remote-auth-gateway.discord.gg` for QR login) must pass through.
- **nexHEN**: requires a nexHEN build that does **not hijack Game Base in NPXS40003** (e.g. one falling back to PlayStation VR), otherwise the Discord Game Base UI is blocked.

## Build

Windows native (LLVM 18 + `C:\Users\gotay\ps5-payload-sdk\win\prospero-clang.cmd`), from the repo root:

```bat
"C:\Users\gotay\ps5-payload-sdk\win\prospero-clang.cmd" -Wall -Wextra -O2 -I src -o out\ps5-discord-ng.elf src\main.c src\libressl_dyn.c src\vault.c src\remote_auth.c src\qr_svg.c src\setup_http.c -lpthread -lkernel_sys
```

Or under WSL:

```bash
bash src/build_payload.sh
```

Re-running `ps5-discord-ng.elf` in the same boot is safe: if the caves are still active it logs `hot token update OK` instead of re-patching (no `SKIP/MISMATCH`).

## Credits
- Original project by [geodox](https://github.com/geodox/ps5-discord-ng).
