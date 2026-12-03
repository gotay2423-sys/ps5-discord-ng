# Bearer / Client Fingerprint Research (raw_mode=1 401-revocation)

**Branch-only.** Do not merge into `main`; `v1.1.0-working` stays the deployable rollback point.

## Symptom
On some accounts (e.g. `gotaypr23`), a token captured via QR/remote-auth (`raw_mode=1`,
sent as the plain `authorization` value through `Sce.Vsh.DiscordAccessor.dll.sprx`
SendText JSON-RPC) gets **401 / token revoked** shortly after a voice join. Browser
tokens from an already-signed-in session appear to survive. No client fingerprint
spoofing should be added (alt-account-safe posture) — the goal is only to understand
what Discord validates.

## Things to inspect
1. **Sce.Vsh.DiscordAccessor.dll.sprx — SendText JSON-RPC path**
   - Which HTTP endpoint + headers it sends (`discord.com/api/v9/...`).
   - Whether the token is sent as `authorization: <token>` (raw) or
     `authorization: Bearer <token>` — compare against `raw_mode` in the shellui cave
     (`cave+0x78` raw_mode, `+0x80` token, `+0x180` type).
   - Any `X-Super-Properties` / User-Agent string the sprx builds, and whether it
     differs from a desktop browser client.
2. **libdiscord.sprx**
   - User-Agent + `X-Super-Properties` in Gateway Identify / REST calls
     (strings dump: `llvm-strings out/*libdiscord*` or search the decoded sprx).
   - Whether the QR/remote-auth token (session-scoped) is treated differently from
     a long-lived user token (e.g. missing `session_id` / device binding fields).
3. **Hypotheses to test on the alt account first**
   - H1: fresh remote-auth tokens are session-bound and revoked when the same session
     is re-used from a second IP/client (the PS5) — browser tokens are not.
   - H2: raw vs Bearer prefix handling is wrong for accounts that migrated to the new
     token format (`raw_mode=1` sends without `Bearer ` and Discord rejects).
   - H3: rate/presence flags in `da_get_csus_st`/`da_get_link_st` keep-alive hooks
     cause Discord to see an inconsistent session and kill the token.

## Method
- Test each hypothesis on the **alt account** via `serve.py` Set Token (browser token)
  vs QR flow, watching `discord_ng.log` + Discord's own sessions page
  (Settings → Devices) to see which session gets revoked.
- No changes to `main.c` fingerprinting until a root cause is confirmed.
