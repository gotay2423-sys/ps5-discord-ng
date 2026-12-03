<div align="center">

<img src="assets/readme-banner.png" alt="ps5-discord-ng" width="100%" />

# ps5-discord-ng

**Single-ELF PS5 Homebrew Payload for Native Discord Game Base Voice & Hardware-Accelerated 1080p60 Go Live Streaming (DAVE E2EE)**

*No PSN · No Region Locks · No 13.60 Age-Assurance Gate · 100% In-Memory*

![Platform](https://img.shields.io/badge/Platform-PlayStation%205%20(x86__64)-174B91?style=for-the-badge)
![Firmware](https://img.shields.io/badge/Firmware-11.20%20%7C%2011.60%20%7C%2012.xx%20%7C%2013.xx-168E78?style=for-the-badge)
![DAVE E2EE](https://img.shields.io/badge/Voice%20%26%20Stream-DAVE%20E2EE-5865F2?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-556477?style=for-the-badge)

</div>

---

## Overview

`ps5-discord-ng` is a standalone PlayStation 5 ELF payload (`out/ps5-discord-ng.elf`) that unlocks Sony's native Discord Game Base voice UI and adds hardware-encoded **1080p60 Go Live** streaming with full **DAVE End-to-End Encryption (MLS)** — without requiring PSN sign-in, external capture hardware, or disk modifications. All hooks and code caves reside strictly in memory; rebooting returns the console to stock.

This fork extends upstream [`geodox/ps5-discord-ng`](https://github.com/geodox/ps5-discord-ng) with:
- **Idempotent Hot-Update Path** — re-deploying the payload in the same boot updates credentials inside live `SceShellUI` and `ScePartyDaemon` code caves without remapping caves or rebooting.
- **Zero-Dependency PC Companion (`serve.py` on `:8000`)** — browser dashboard for one-click payload delivery (`:9021`), FTP credential management (`:2121`), live log tailing, and a guided 3-step browser-token fallback for accounts affected by Discord QR token revocation.
- **Full Windows-Native Cross-Build Toolchain** — builds all four x86-64 code caves (`scripts/build_caves.py`), cross-compiles `BoringSSL`, `mlspp`, `libdave`, and `libopus` for `x86_64-sie-ps5`, and links the unified ELF natively on Windows (`scripts/build_windows.cmd`).
- **Legacy `/data/discord_ng/` Storage Layout** — preserves compatibility with existing `/data/discord_ng/` deployments (`vault.bin`, `state.txt`, `discord_ng.log`).

---

## Key Engineering Highlights

| Subsystem | Implementation Details |
| :--- | :--- |
| **In-Memory Process Hooking** | Position-independent x86-64 code caves (`shellui_cave`, `party_cave`, `discord_cave`, `hermes_cave`) injected via `ptrace` + `mdbg` into `SceShellUI`, `ScePartyDaemon` (`NPXS40109`), and `SceDiscordDaemon` (`libdiscord.sprx`). |
| **Hardware A/V Capture & Streaming** | Direct `libSceAvcap2` + `ResourceArbitrator` capture for hardware-encoded H.264 (720p30/60, 1080p30/60 up to 10 Mbps) and 48 kHz stereo float32 PCM encoded via `libopus`, streamed over `aead_aes256_gcm_rtpsize` UDP with RTCP PLI/FIR keyframe recovery. |
| **DAVE E2EE & Gateway Bridging** | Full MLS session encryption via `libdave` + `mlspp` + `BoringSSL`, paired with an in-process `SceDiscordDaemon` gateway bridge (`OP 18/19/21/22`) so PS5 Game Base voice stays connected while streaming. |
| **Dynamic Hermes UI Injection** | On-console `NPXS40036.hbc` (Hermes v89) bytecode patcher (`src/hbc_patch.c`, `src/hermes_ui.c`) adds native **Go Live / Stop**, live viewer status, and **Stream Quality** controls directly inside the PS5 Voice Chat panel (coexists cleanly with `ps5-wh-widgets`). |
| **Console-Bound Encrypted Vault** | Credentials stored at `/data/discord_ng/vault.bin` (`0600`) encrypted with **AES-256-GCM** (`libSceLibreSsl3.sprx`), using a key derived from the console's hardware `OpenPsId` + per-file random salt. |
| **Resilience & Kernel Safety** | Linker-wrapped (`--wrap`) serialized kernel R/W (`src/kmem_lock.c`), single-instance handoff via memory-verified PID markers, `SceShellUI`/`ScePartyDaemon` crash/respawn auto-reinstall with crash-loop guard, Home-screen auto-pause + audio retry (`40889b5`), and automatic `4004` revoked-token detection (`d661c57`). |
| **Privacy-Safe Diagnostics** | `[pd]` and `[dd]` in-memory syslog mirroring (`src/syslog_pump.c`) routed through `log_redact()` to strip tokens, snowflakes, and usernames before writing `/data/discord_ng/discord_ng.log`. |

---

## Screenshots

<div align="center">
<table>
<tr>
<td align="center" width="50%"><img src="assets/discord-gamebase.jpg" alt="Game Base Discord UI" /><br/><sub>Native Discord Game Base UI (No PSN)</sub></td>
<td align="center" width="50%"><img src="assets/voice-panel-go-live.png" alt="Voice Chat Go Live Panel" /><br/><sub>Injected Go Live &amp; Stream Quality Controls</sub></td>
</tr>
</table>
</div>

---

## Quick Start

### Option A: Standalone On-Console Setup (No PC Required)
1. Send or autoload `out/ps5-discord-ng.elf` via `elfldr` (port `9021`).
2. On first launch, the PS5 displays a notification:
   `Discord NG: Open http://<ps5-ip>:8099 to sign in`
3. Open `http://<ps5-ip>:8099` on any phone or browser:
   - Scan the locally rendered SVG QR code (Discord Remote Auth v2 over `libSceLibreSsl3.sprx`), or use the **Manual Token** fallback.
4. Credentials are encrypted into `/data/discord_ng/vault.bin` and the setup page transitions to the Go Live control panel on `:8099`.

> **Note:** On `4004` (revoked/expired token), the payload automatically writes `/data/discord_ng/reauth`, halts retry spam, and prompts you via PS5 notification to re-authenticate on next launch.

### Option B: PC Companion (`serve.py` on `:8000`)
A zero-dependency Python companion (`stdlib` only) is included for rapid iteration, hot token updates, and log inspection:

```bat
python serve.py
```

Open **`http://localhost:8000`** in your browser:
- **Probe (`:9021` / `:2121`)** — live reachability status for `elfldr` and `ftpsrv`.
- **Send Payload** — deploys `out/ps5-discord-ng.elf` to `<ps5-ip>:9021`.
- **Manual Token / Switch Account** — uploads `/data/discord_ng/token.txt` + `mode.txt` via FTP and re-sends the payload to encrypt into `vault.bin` and **hot-update live caves without rebooting**. Includes a collapsible **3-step browser token helper** (`discord.com/app` -> DevTools `api/v9` -> `authorization` header) for accounts whose QR tokens are revoked by Discord.
- **Re-open `:8099` Setup** — creates `/data/discord_ng/reauth` via FTP and re-deploys.
- **Live Log Viewer** — polls `/data/discord_ng/discord_ng.log` and `state.txt` every 5 seconds.

---

## Supported Firmware & Network Requirements

- **Verified Firmware Profiles:** `11.20`, `11.60`, `12.00`, `12.20`, `12.40`, `12.70`, `13.00`, `13.20`, `13.60`.
- **DNS / `nanoDNS` (`127.0.0.1`):** Must block **only Sony/PSN domains** while allowing Discord traffic (`discord.com`, `gateway.discord.gg`, `*.discord.gg`, `*.discord.media`, and `remote-auth-gateway.discord.gg` for QR login) to resolve directly.
- **`nexHEN` (`nexHENv1.elf`):** Requires a `nexHEN` build that does **not** hijack Game Base in `NPXS40003` (e.g., falling back to PlayStation VR), otherwise the native Discord Game Base entry point is suppressed.

---

## Building from Source

### Windows Native (LLVM 18 + `ps5-payload-sdk`)
1. Cross-compile the PS5 DAVE/stream dependencies (`nlohmann_json`, `BoringSSL`, `mlspp`, `libdave`, `opus`) into `%USERPROFILE%\dave-ps5-test\prefix` using `prospero-cmake.cmd`.
2. Build all four code caves (`src/caves_embed.h`) and link `out/ps5-discord-ng.elf`:
   ```bat
   scripts\build_windows.cmd
   ```

### Linux / WSL
```bash
bash src/build_payload.sh
```

> Both build scripts automatically detect `libdave.a` in `DAVE_PREFIX`; if absent, they fall back to `-DDNG_NO_STREAM` (core Game Base UI + voice only).

---

## Repository Layout

```text
src/            Payload entry, ptrace/mdbg process hooks, AES-256-GCM vault, Remote Auth v2,
                Hermes UI/HBC dynamic patcher, kmem_lock (--wrap), syslog pump, HTTP setup
caves/          Position-independent x86-64 code caves (shellui, party, discord, hermes)
stream/         Native Go Live engine (Avcap2 H.264/Opus, BoringSSL WS, DAVE E2EE, RTP/RTCP, :8099 API)
native_ui/      Hermes HBC v89 bytecode delta builder for Voice Chat panel controls
scripts/        Windows cave/ELF build scripts (build_caves.py, build_windows.cmd) & ctl.py
web/            Frontend for the :8000 PC companion (serve.py)
assets/         Banner and on-console screenshots
```

---

## Credits

- **Original Project & Architecture:** [geodox/ps5-discord-ng](https://github.com/geodox/ps5-discord-ng)
- **Toolchain & Libraries:** [ps5-payload-sdk](https://github.com/ps5-payload-dev/ps5-payload-sdk), Discord [libdave](https://github.com/discord/libdave), Cisco [mlspp](https://github.com/cisco/mlspp), BoringSSL, and Opus.

*Independent community homebrew project; not affiliated with or endorsed by Sony Interactive Entertainment or Discord.*
