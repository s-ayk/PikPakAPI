# TASKS.md — PikPakAPI WebDAV API keys

Project subfolder: `./PikPakAPI/` (repo: https://github.com/s-ayk/PikPakAPI.git, v0.1.11, `main`)
Coordinator: lead (DSH Mode A — workers get disjoint files; coordinator owns this file + integration)

## Locked spec (Phase 0, confirmed by owner 2026-12-13)

Goal: add ability to **create and revoke PikPak WebDAV API keys automatically, and hand the
resulting WebDAV URL + credentials to the caller**.

Confirmed decisions:
1. **Lifecycle (default):** explicit methods + an `ensure_*` helper (protocol details below).
   Revoke is explicit only — never auto-revoke on close/shutdown/login.
2. **Endpoint source (3a):** owner supplies a captured request/response (HAR or DevTools
   copy) for create + revoke. Exact endpoint paths/payload keys MUST come from that capture.
   Public-source research is a cross-check only, never a substitute for the capture.
3. **Storage (default):** caller-managed return value; may also be kept on the instance
   (e.g. `self.webdav_credentials`). NOT baked into `encoded_token` — existing saved
   sessions/tokens keep working unchanged.
4. **Compatibility:** 100% backward-compatible with 0.1.11. Additive only: no existing
   method signatures change, no `encoded_token` format change, no new required deps
   (httpx only), no breaking renames.
5. **Delivery:** local fork in `./PikPakAPI/` for now. No push/publish without owner's
   separate explicit approval.
6. **Verification:** mocked httpx tests only. No real PikPak credentials in chat/code/tests.
   Live testing, if ever, via owner's local `.env` only.

Out of scope (unless owner adds): upload, search, trash listing, sync facade, typed
models rewrite, fixing pre-existing `X | Y` annotation in `get_share_info`, version
bump/publish (coordinator proposes at integration).

## CAPTURE-VERIFIED contract (supersedes provisional below — from owner's HAR, 2026-12-13)

Source: `C:\Users\ayk\Downloads\mypikpak.com.har` (8 selected entries, coordinator-parsed
with values redacted; delete the HAR after extraction — it contains live tokens).
Management host: `https://api-dav.mypikpak.com`. OPTIONS preflights ignored (browser CORS).

| Op | Wire (verified) | Notes |
|----|-----------------|-------|
| List | `GET /webdav/v1/applications` → `200 {is_premium, webdav_enable, applications:[{id:int, user_id, application_name, username, password, max_entries_in_response, optimized_for_media_play, read_only, enable, created_at, updated_at, last_active_at, last_active_ip}]}` | **List DOES return username+password** → `ensure` can reconstruct credentials for an existing key. |
| Create | `POST /webdav/v1/application` body `{"application_name": "Client-3"}` only → `200` single application object (same fields; server defaults: `max_entries_in_response=10000`, `optimized_for_media_play=1`, `read_only=0`, `enable=1`) | Advanced UI params are NOT sent on create in captured flow — read-only exposure via response fields. No `url` field in response. |
| Revoke | `DELETE /webdav/v1/application` body `{"username": …, "password": …}` → `200 {"success": true}` | **Identifier is the username+password pair, NOT `id`** (provisional `key_id` signature superseded). |
| Auth/captcha | every call sent `x-captcha-token` (652 chars) + `x-device-id`; `Authorization`/cookies were stripped by Chrome's HAR export (empty cookie arrays) — library uses existing `Bearer` via `get_headers()` | **BLOCKER:** no `shield/captcha/init` entry in HAR (selected export) → per-method captcha `action` strings still unknown. JS-bundle forensics (worker R2) +/or a captcha-segment capture must supply them before worker A. |
| Caller URL | owner-reported UI display: universal `dav.pikpak.ai` for HTTP+HTTPS; legacy `dav.mypikpak.com` alternative (upload not supported there) | Normalized `url` = `https://dav.pikpak.ai` (library constant, owner-reported — API response carries no url). Distinct from management host `api-dav.mypikpak.com`. |

Locked method signatures (revised):
```python
async def list_webdav_keys(self) -> List[Dict[str, Any]]:
    # GET applications; returns the applications array, each dict augmented with "url".
async def create_webdav_key(self, name: Optional[str] = None) -> Dict[str, Any]:
    # POST {"application_name": name}; name=None -> auto "Client-{len(existing)+1}"
    # via list first (mimics UI). Returns normalized application dict incl. "url",
    # "username", "password", "id", "application_name"/"name", raw fields.
    # Sets self.webdav_credentials.
async def revoke_webdav_key(self, username: str, password: str) -> Dict[str, Any]:
    # DELETE {"username": username, "password": password}; returns raw {"success": true}
async def ensure_webdav_key(self, name: Optional[str] = None) -> Dict[str, Any]:
    # name given -> return existing application with that application_name, else create.
    # name=None -> return first existing application if any, else create auto-named.
```
Out of scope (present in UI, NOT captured): regenerate-password button, updating
advanced params (`max_entries_in_response`/`optimized_for_media_play`/`read_only`),
enable/disable toggle. Each needs its own capture if wanted later.

## FINAL implementation contract (locked 2026-12-13 after R2b — workers A/B/C follow this)

Evidence: owner HAR (list/create/delete wire bodies) + JS call sites in
`8005.89b65d2d.js` (all 6 ops) + captcha SDK derivation in `684.4f48028c.js`
(default action = `method + ":" + URL pathname`, no caller override anywhere in chain;
see `docs/webdav-lazy-chunks.md`). Management host `https://api-dav.mypikpak.com`
(JS: `"https://"+ "api-dav."+root` in `3960.420fbced.js`). Caller-facing URL constant
`https://dav.pikpak.ai` is owner-reported UI display (literal not in any fetched bundle).

Class attributes to add on `PikPakApi`:
`PIKPAK_DAV_HOST = "api-dav.mypikpak.com"`, `WEBDAV_SERVER_URL = "https://dav.pikpak.ai"`,
instance attr `self.webdav_credentials = None` in `__init__` (NOT in `encoded_token`).

Private helpers (worker A):
- `_webdav_url(path)` → `f"https://{PIKPAK_DAV_HOST}{path}"`.
- `_normalize_webdav_application(app)` → `{**app, "url": WEBDAV_SERVER_URL,
  "name": app.get("application_name"), "key_id": app.get("id"), "raw": dict(app)}`.
- `async _webdav_request(method, path, data=None, params=None)`: derive
  `action = f"{method}:{path}"`; `captcha_init(action=action)` (existing default meta /
  existing `utils.captcha_sign` — do NOT reverse a new sign algorithm); if no
  `captcha_token` in result raise `PikpakException("captcha_token get failed")`;
  set `self.captcha_token`, dispatch via `_request_get/post/patch/delete`
  (DELETE sends `data=` body), `finally: self.captcha_token = None`.

Public methods (all async; POST/PATCH/DELETE bodies are JSON `data=`, GET uses `params=`):
1. `list_webdav_keys() -> List[Dict]` — GET `/webdav/v1/applications`,
   action `GET:/webdav/v1/applications`; returns normalized `applications` list
   (missing key → `[]`).
2. `create_webdav_key(name=None) -> Dict` — POST `/webdav/v1/application`
   `{"application_name": name}`, action `POST:/webdav/v1/application`;
   `name=None` → list first, generate `Client-{len(existing)+1}` (mimics UI).
   Returns normalized application; sets `self.webdav_credentials`.
3. `revoke_webdav_key(username, password) -> Dict` — DELETE `/webdav/v1/application`
   `{"username","password"}`, action `DELETE:/webdav/v1/application`; returns raw
   result (`{"success": true}`); clears `self.webdav_credentials` if it matches.
4. `ensure_webdav_key(name=None) -> Dict` — list once; `name` given → matching
   `application_name` else create with that name; `name=None` → first existing else
   create `Client-{len+1}`. Exactly one list call per ensure; sets credentials.
5. `toggle_webdav_enable(enable: bool) -> Dict` — POST `/webdav/v1/toggle-enable`
   `{"enable": enable}`, action `POST:/webdav/v1/toggle-enable`; returns raw result.
   (Account-level switch: body carries no credential id — inferred from call site +
   `webdav_enable` flag in list response.)
6. `renew_webdav_key_password(username, password) -> Dict` — POST
   `/webdav/v1/renew-password` `{"username","password"}`, action
   `POST:/webdav/v1/renew-password`; if result is application-shaped return normalized
   (and update `self.webdav_credentials` if it matched the old pair), else raw result.
7. `update_webdav_key(username, password, application_name=None,
   max_entries_in_response=None, optimized_for_media_play=None, read_only=None) -> Dict`
   — PATCH `/webdav/v1/application`
   `{"username","password","modify_props":{only non-None fields}}`, action
   `PATCH:/webdav/v1/application`; all-None → `PikpakException` before any request;
   bool values for the two flag fields normalized via `int(v)`; application-shaped
   result → normalized, else raw result.

Python ≥3.8 syntax (no `X | Y`, no `match`), stdlib+httpx only, no existing signature
or `encoded_token` changes. Live-validation caveat (document in docstrings): shield
acceptance of this client's `captcha_sign` meta is unproven until a live trial;
mocked tests are the verification for this change.

## Provisional interface contract (endpoint internals adapt to capture)

All new methods live on `PikPakApi` in `pikpakapi/__init__.py`, are `async`, use the
existing `_request_get/_request_post/_request_delete` plumbing (so token-refresh-on-
`error_code 16` retry in `_handle_response` applies), and follow the capture re:
captcha (`captcha_init`) if the captured endpoints require it.

```python
async def create_webdav_key(self, name: Optional[str] = None) -> Dict[str, Any]:
    """Create a WebDAV API key. Returns normalized credentials dict:
    {"url": str, "username": str, "password": str,   # password = generated key/secret
     "key_id": Optional[str], "name": Optional[str], "raw": Dict[str, Any]}
    Also stores the same dict on self.webdav_credentials.
    Raises PikpakException on API error (never returns an exception object)."""

async def list_webdav_keys(self) -> List[Dict[str, Any]]:
    """List existing WebDAV keys as returned/normalized by the API.
    If the capture shows no list endpoint, this task is re-scoped by coordinator
    before implementation (do not invent an endpoint)."""

async def revoke_webdav_key(self, key_id: str) -> Dict[str, Any]:
    """Revoke one WebDAV key by id. Returns raw API result dict.
    Position-only required arg is key_id; name-based revoke is out of scope."""

async def ensure_webdav_key(self, name: Optional[str] = None) -> Dict[str, Any]:
    """Idempotent helper: if a matching key already exists AND the list response
    actually carries the secret needed to build credentials, return those;
    otherwise create a new key and return its credentials.
    OPEN POINT (resolve from capture/research before coding): if PikPak only
    shows the secret once at creation, ensure cannot reconstruct credentials
    for a pre-existing key — then ensure = create-new unless list carries secret.
    Document whichever behaviour the capture proves; do not guess."""
```

Helpers: a private `_normalize_webdav_credentials(raw, name=None)` may be added inside
the same file to map capture field names -> the normalized dict above. Field-name
mapping must be citeable to the capture (file/line in research notes).

Consumer need (for integration check): `tg-pikpak-monitor` pins `pikpakapi==0.1.11`;
nothing in this change may alter its current call patterns.

## Capture still needed from owner (blocks implementation dispatch)

Drop a redacted capture in chat or as a file under `PikPakAPI/captures/` (not committed
with real secrets; coordinator will gitignore raw captures at integration):
- Create-key and revoke-key actions on a *disposable* key, from PikPak web DevTools
  Network: method, URL path, request JSON keys/values (redact token/key values),
  response JSON keys/values (redact the real secret), status codes.
- Whether listing keys exists in the same settings UI, and its response shape.
- The WebDAV URL/username the UI displays after creation (redact password only).
Keep: field names, structure, headers *names* (values redacted). Remove: Authorization,
access/refresh tokens, real generated secret.

Status: RECEIVED 2026-12-13 (`C:\Users\ayk\Downloads\mypikpak.com.har`, 8 entries:
GET list x1, POST create x1, DELETE x2 — matching owner's delete→create→delete
sequence; OPTIONS preflights omitted). Coordinator-extracted redacted structure is in
the CAPTURE-VERIFIED contract above. Remaining gap: captcha `action` strings (worker R2).

## Subtasks (strictly disjoint file ownership)

| ID | Subtask | Owner file(s) — ONLY these | Depends on | Status |
|----|---------|---------------------------|------------|--------|
| R | Research public PikPak WebDAV-key endpoints (other clients, AList driver, web JS refs) as cross-check; write evidence-cited notes (URLs, field names verbatim). No code edits, no guessed endpoints presented as fact. | `docs/webdav-research.md` (new) | Spec locked | DONE 2026-12-13 — verdict: no public create/list/revoke endpoints exist; UI actions + host `dav.mypikpak.com` + Premium gating only. See `docs/webdav-research.md` §B/§C |
| R2 | JS-bundle forensics: download the public bundles named in HAR initiator frames (`mypikpak.com/drive/308.c7391422.js`, `4545.2bc9ea2a.js`, `3478.3a15a3e9.js`), grep context around `webdav/v1/application`, `dav.pikpak.ai`, captcha/`X-Captcha-Token` construction to recover per-method captcha `action` strings. Temp-download only, delete bundles after; notes file is the only kept output. | `docs/webdav-js-forensics.md` (new) | Owner HAR | DONE 2026-12-13 — negative: 3 bundles are Sentry/core-js/bridge, 0 hits for all WebDAV/captcha/shield terms. Coordinator full-stack re-parse found 2 more candidate bundles (below) |
| R2b | Same forensics on `7991.2d5d74f2.js` + `684.4f48028c.js` (full HAR initiator stack, missed by R2's first-3-frames); if still absent, resolve webpack chunk-id→hash from entry chunk and fetch `connect-apps` (module 48543) / `api-key-manage` lazy chunks registered in `4545`. | `docs/webdav-lazy-chunks.md` (new) | R2 DONE + full HAR stack | DONE 2026-12-13 — actions FOUND (runtime-derived `METHOD:path`, no overrides); call sites in `8005.89b65d2d.js`; bonus toggle/renew/PATCH verbatim. See FINAL contract above |
| A | Implement 7 WebDAV methods + helpers per FINAL contract above. Stdlib+httpx only; Python ≥3.8-compatible syntax (no `X \| Y`). | `pikpakapi/__init__.py` | FINAL contract | DONE 2026-12-13 — coordinator code-reviewed (lines 1003–1254): +256 lines additive, 0 deletions, `py_compile` OK. Final test run pending B/integration |
| B | Mocked tests (httpx MockTransport via `httpx_client_args`, stdlib unittest): list/create/revoke/ensure both branches/toggle/renew/update, captcha action+token plumbing, error paths, unchanged token round-trip. No network, no creds. | `tests/test_webdav.py` (new) | FINAL contract (parallel with A) | DONE 2026-12-13 — 21 tests, coordinator re-ran: `py -3.10 -m unittest discover -s tests -v` → Ran 21, OK. (Default python 3.13 lacks `httpx` in this env — pre-existing, unrelated.) |
| C | README WebDAV section: ensure/create/use/revoke/renew/update/toggle example, secret-handling + Premium + legacy-host notes, compat note. Method names exactly per FINAL contract. | `README.md` | FINAL contract (parallel with A) | DONE 2026-12-13 — coordinator-verified: purely additive (+58 lines, 0 deletions), all 7 method names match FINAL contract, example flow correctly re-keys `creds` after renew |
| — | Integration: review diffs, merge, run verification, version-bump proposal, gitignore captures, mark DONE below. | `TASKS.md`, `.gitignore` (coordinator only; `pyproject.toml` intentionally untouched — see proposal below) | R+A+B+C | DONE 2026-12-13 — diffs reviewed (tracked: README +58/-0, `__init__.py` +256/-0; new: `tests/test_webdav.py`, `docs/*.md`, this file), suite re-run green, scratch `captures/` parsers deleted, `.gitignore` += `captures/`, `*.har`. Nothing committed/pushed/published. |

Worker rules (all): stay strictly inside `./PikPakAPI/`; modify ONLY your assigned
file(s); no network calls to PikPak with real credentials; no new dependencies.

## Verification commands (coordinator, at integration)

```powershell
cd PikPakAPI
python -m py_compile pikpakapi/__init__.py
python -m pytest tests/test_webdav.py -q
git diff --stat   # confirm only assigned files changed per worker
```

(`pip install pytest` reminder if pytest missing — do not add it as a runtime dep.)

## Next steps (owner decisions, not done)
- **Live trial: DONE 2026-12-13 — PASS.** Disposable-key cycle against the owner's
  real Premium account (creds read in-process from `tg-pikpak-monitor/.env`, nothing
  printed/committed): password login OK → list (2 existing: Client-1, Client-2) →
  `ensure_webdav_key("LiveTrial-<ts>")` created id 237784 (`dav.pikpak.ai`,
  username_len=4, password_len=8, defaults 10000/1/0) → present in list → revoke
  `{"success": true}` → absent in list. Shield accepted this client's existing
  `captcha_sign` meta with derived `METHOD:path` actions for GET/POST/DELETE.
  Trial script deleted after the run; toggle/renew/PATCH were not live-trialled
  (mocked only — same host/action pattern).
- **Version/publish:** bumped `0.1.11 → 0.2.0` in `pyproject.toml` and pushed to
  `s-ayk/PikPakAPI` `main` on owner approval (2026-12-13). PyPI publish remains a
  separate step — the publish workflow triggers only on GitHub release, not push.
- Delete `C:\Users\ayk\Downloads\mypikpak.com.har` (contains live tokens; structure
  already extracted into this file + `docs/`).
- `docs/webdav-research.md`, `docs/webdav-js-forensics.md`,
  `docs/webdav-lazy-chunks.md` are provenance notes for every endpoint above —
  keep in repo or drop before commit, owner's call.

## Progress log
- 2026-12-13: Cloned `s-ayk/PikPakAPI` to `./PikPakAPI/` (git schannel failed; cloned via
  `-c http.sslBackend=openssl`). Inspected v0.1.11: single-module client, no tests/useful
  HANDOFF. Phase 0 spec confirmed by owner (see above). No capture present yet.
- 2026-12-13: Worker R2 done — negative result on first 3 initiator bundles
  (`docs/webdav-js-forensics.md`): 308=Sentry, 3478=core-js, 4545=bridge/router; zero
  hits for webdav/captcha-token/shield/action templates. Bonus lead: `connect-apps`
  (binds module 48543) and `api-key-manage` are lazy routes in 4545. Coordinator then
  re-parsed the FULL HAR initiator stacks (86+142 frames): two further bundles appear —
  `7991.2d5d74f2.js` (immediate frames) and `684.4f48028c.js` (parent-stack bottom) —
  not checked by R2. Worker R2b dispatched on those two first, lazy-chunk resolution
  as fallback. Implementation A stays BLOCKED on captcha action strings.
- 2026-12-13: Owner approved push. Version bumped to 0.2.0; secret scan of all files
  to be committed clean (no HAR token/user-id/credential values; tests use fakes only).
  Committed and pushed to `origin/main` (s-ayk/PikPakAPI).
- 2026-12-13: Live trial PASS (see Next steps). Disposable key created and revoked;
  account left with original 2 keys. Trial scratch script removed.
- 2026-12-13: Workers A/B/C done; coordinator integration complete. A: `__init__.py`
  +256/-0 (7 methods, reviewed line-by-line). B: `tests/test_webdav.py` 21 tests —
  coordinator re-run `py -3.10 -m unittest discover -s tests -v` → OK (21 tests);
  default `python` (3.13) has no `httpx` module in this env (pre-existing; use a
  venv/poetry env or py3.10 to run). C: `README.md` +58/-0 WebDAV section (verified).
  Hygiene: scratch HAR parsers under `captures/` deleted, `__pycache__` cleaned,
  `.gitignore` now ignores `captures/` + `*.har`. No commit/push/publish performed.
- 2026-12-13: Worker R2b done (`docs/webdav-lazy-chunks.md`, coordinator-verified) —
  captcha actions FOUND as runtime-derived `METHOD:path` (evidence chain in notes);
  bonus endpoints toggle-enable/renew-password/PATCH-update verbatim in
  `8005.89b65d2d.js`. Coordinator locked FINAL contract above (core 4 + bonus 3,
  additive) and dispatched workers A/B/C in parallel on disjoint files.
- 2026-12-13: Owner HAR received + parsed (redacted). Verified wire contract above
  (supersedes provisional signatures). `x-captcha-token` on all calls, no captcha/init
  in export → worker R2 dispatched for JS-bundle forensics. Owner also reported:
  caller URL `dav.pikpak.ai` (HTTP+HTTPS; legacy `dav.mypikpak.com` = no upload),
  password masked in UI with copy/show/regenerate buttons, advanced params
  (max entries default 10000, optimized-for-media, read-only, bearer token field).
- 2026-12-13: Worker R done (`docs/webdav-research.md`, 325 lines, coordinator-verified;
  git status shows only `?? TASKS.md` + `?? docs/`). No public programmatic
  create/list/revoke endpoints are published anywhere — only manual UI flow
  (Settings > Access & Integrations > WebDAV → Create a WebDAV credential; list/remove
  under Account & Security > Connected Apps, UI verb "Remove"), host
  `dav.mypikpak.com`, Premium-gated. Captcha need and list-returns-secret both unknown
  publicly (research §C Q1–Q10 is the capture checklist). Implementation (A/B/C) stays
  BLOCKED on owner's redacted capture; nothing was invented.
