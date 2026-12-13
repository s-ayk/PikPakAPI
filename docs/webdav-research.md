# PikPak WebDAV key-management API — public-source research

Research date: 2026-12-13 · Worker R · Cross-check only (see `TASKS.md` decision 2: exact
endpoint paths/payload keys MUST come from the owner's HAR capture; public research is never
a substitute). No real PikPak API was called and no credentials were used. All quotes below
are verbatim from the cited public sources; guesses are labelled as guesses.

## Summary verdict

**Public sources document PikPak WebDAV *connection* using a manually created credential, and
UI-level create/list/remove actions — but NO public source found in this research publishes the
programmatic create/list/revoke HTTP endpoints (no method, path, request/response field names)
for WebDAV credentials.**

- Official PikPak help (current) describes a manual flow only: enable WebDAV, "Create a WebDAV
  credential", PikPak "displays the server address, username, and password"; each credential
  later appears under Account & Security > Connected Apps where it can be reviewed and removed.
  That proves create/list/remove *actions exist in the web UI* — therefore *some* HTTP requests
  must implement them — but the help pages name no endpoints or fields. [S1][S2]
- No GitHub PikPak client, AList/OpenList driver, rclone backend, or guide found implements
  WebDAV-credential creation/listing/revocation programmatically. The one repo advertising
  "WebDAV management / generate WebDAV access tokens" (`bharathganji/pikpak-plus`) generates
  tokens for **its own** self-hosted WebDAV server, not PikPak API calls (ruled out in §B).
- Specific questions from the dispatch, answered:
  - *Does PikPak expose create/list/revoke endpoints?* **Not found in public sources** (UI
    actions exist per [S1][S2]; endpoint details unpublished).
  - *Do they require `captcha_init` / a captcha token like `get_download_url`?* **Not found in
    public sources** — no public source mentions any captcha step for WebDAV credential
    management. (In this codebase `get_download_url` does `captcha_init(action="GET:/drive/v1/files/{file_id}")`
    then sends `X-Captcha-Token`; `pikpakapi/__init__.py:762-778`, `:159-160`.) The owner's
    capture must check for a preceding `POST /v1/shield/captcha/init` (see §C).
  - *Does listing return the secret, or is it shown only once at creation?* **Unknown publicly
    for WebDAV.** Official help says the secret fields are displayed when the credential is
    created ("Create a WebDAV credential. PikPak displays the server address, username, and
    password…" [S1]) and describes the later Connected Apps listing only in terms of
    permissions/quota/last-activity ("Open a group to see each connection, what it can access,
    how much transfer quota it has used, and when it was last active." [S2]) — no password
    re-display is mentioned. *Inference (labelled): the list likely does not carry the password*
    — this is exactly the `ensure_webdav_key` open point in `TASKS.md` and must be settled by
    the capture, not assumed. Note: the well-documented "shows the token only once" rule in
    PikPak help is about **Personal Access Tokens**, a different credential type [S3] — do not
    transfer it to WebDAV without capture evidence.
  - *What fields does a creation response carry (id/name/secret/timestamps)?* **Not found in
    public sources.** The only field-level evidence is UI-level: server address, username,
    password [S1], plus one 2024 tutorial reporting a copyable "Bearer token" string under
    advanced options in the WebDAV settings page [S10] (low confidence, §A). No `id`, name/label,
    or timestamp field names are published anywhere found.
  - *Is WebDAV key creation VIP-gated?* **Yes, per official sources (high confidence).**
    Current help: "PikPak Premium members can use WebDAV…" and the create step is nested inside
    that Premium-gated enablement [S1]; launch blog: "the WebDAV features are now exclusively
    available to our premium members" [S4].

**Consequence:** implementation remains blocked on the owner's capture (choice 3a in `TASKS.md`).
§C is the exact validation checklist for that capture. There are **no candidate endpoints to
implement against** — inventing paths such as `…/webdav…` or `…/connected_apps…` would be
guessing and is explicitly not done here.

## A) Connection facts (context only — how a manually created key is *used*)

These support understanding the credential shape; none of them drives implementation.

### A.1 Server host

- `dav.mypikpak.com` — **High confidence** (many independent guides; also the host in a
  Cyberduck bug report: "dav.mypikpak.com responds with a 400 Bad Request response to a HEAD
  request" [S11]).
  - "PikPak 提供了 WebDAV 服务，地址是 `dav.mypikpak.com`" ("PikPak provides a WebDAV service,
    address is `dav.mypikpak.com`") — [S5](https://github.com/cazoy1/pikpak-external-players)
  - "地址：https://dav.mypikpak.com" in an AList-WebDAV mounting guide — [S6](https://wordupr.com/post/pikpak-alist/)
  - "統一連接點的網址」(http://dav.mypikpak.com)" ("unified connection point URL") — [S10](https://forum.gamer.com.tw/Co.php?bsn=60606&sn=11956)
- Mirror host `dav.mypikpak.net` also appears in client code: `new WebDAVFS('https://dav.mypikpak.net', …)`
  — [S12](https://github.com/yjl9903/BreadFS/commit/f6d11fb) (2023). PikPak `.com`/`.net` host
  mirroring is normal (this codebase's hosts are `api-drive.mypikpak.com` / `user.mypikpak.com`,
  `pikpakapi/__init__.py:45-46`); the capture's displayed address settles which mirror the
  owner's account uses.
- The exact displayed address/format (scheme, port, path suffix) is shown by the UI at creation
  time [S1]; do not hardcode beyond what the capture/response returns.

### A.2 Username/password semantics — CONFLICTED in secondary sources

Official current help is the strongest source but does not spell out whether the displayed
username is the account identity or a generated sub-username:

> "Create a WebDAV credential. PikPak displays the server address, username, and password
> required by your WebDAV client." — [S1](https://mypikpak.net/en-US/help-center/connected_apps/webdav/how_to)

> "You will find a unified WebDAV connection address, along with your unique username and
> password—these credentials are essential for connecting to PikPak securely." — [S4](https://mypikpak.com/blog/webdav-is-coming)

Secondary sources conflict:

| Claim | Source |
|---|---|
| Generated/dedicated credentials, **not** the login password: "专属的用户名和密码（与登录账号不同）" ("dedicated username and password (different from the login account)"); "a username, and a generated password… (not your regular login password)" | [S5](https://github.com/cazoy1/pikpak-external-players); [S13](https://www.ricedrive.com/static/en/migrate-pikpak-to-dropbox-without-downloading.html) |
| Use the PikPak **account** username + **login** password: "用戶名 (User)：你的 PikPak 帳號 / 密碼 (Password)：你的 PikPak 登入密碼" ("Username: your PikPak account / Password: your PikPak login password") | [S14](https://www.ptt.cc/bbs/VR/M.1765786291.A.A47.html) (2025-12-15; post notes AI-assisted content — lower weight) |
| Client code passes env vars named `PIKPAK_USERNAME` / `PIKPAK_PASSWORD` to `https://dav.mypikpak.net` (values unknown — could be either) | [S12](https://github.com/yjl9903/BreadFS/commit/f6d11fb) |

**Assessment:** Medium confidence that the current UI issues a generated password (official
"Create a WebDAV credential… displays… username, and password" + two independent guides saying
generated/not-login-password). The username format is **unknown publicly** — one 2024 bug report
shows an example URL `http://fgqt:cqtwcjaq@dav.mypikpak.com/1/2.mkv` [S15], i.e. a short
username-shaped string, but it may be anonymised. The capture must record the username *shape*
(not the value) and whether it equals the account email/username. Older (2023) behaviour may
have accepted account credentials directly; the product has since moved WebDAV under
"Connected Apps" with per-credential entries [S1][S2], which favours the generated-credential
model now.

### A.3 Optional Bearer token shown in the WebDAV settings page (low confidence)

A 2024 rclone tutorial instructs: "展開高級選項-> 複製Bearer token字串" ("expand Advanced
options → copy the Bearer token string") on the WebDAV settings page, then configures rclone
with that string as `bearer_token` against `http://dav.mypikpak.com` [S10]. If accurate, the
creation/settings response may carry a token field besides username/password. Single-source,
2024, forum tutorial — treat only as a capture watch-item: look for a token-shaped field name
in the create/settings responses (§C Q3). Do not build on it.

### A.4 Permissions/capabilities (evolved over time; context only)

- 2023 launch: "only **[read]** functionality is supported now, with **[write, copy, move]**
  features in the pipeline" [S4].
- Current help: "WebDAV connections use the Manage files permission. They can view and download
  files, upload files, copy, move, rename, create folders, move items to Trash, and restore
  items from Trash. WebDAV cannot permanently delete files or empty Trash." [S1]
- This suggests a credential carries a fixed permission level (`files:manage`-style naming is
  used across Connected Apps help) rather than a user-chosen scope — but whether the create
  request sends a permission field is **unknown publicly** (§C Q2).

### A.5 What existing clients actually do (no key management anywhere)

- **AList/OpenList PikPak driver** authenticates with the PikPak **account** username/password
  against the drive API (`/drive/v1/files`, `/drive/v1/tasks`, …) and refreshes a captcha token
  for `GET /drive/v1/files` at login (`RefreshCaptchaTokenAtLogin(GetAction(http.MethodGet, d.apiURL("/drive/v1/files")), …)`)
  — no WebDAV credential endpoints. [S16](https://raw.githubusercontent.com/AlistGo/alist/main/drivers/pikpak/driver.go)
- **rclone native PikPak backend** is likewise account username/password (`--pikpak-user`,
  `--pikpak-pass`, stored `token` with `access_token`/`refresh_token`) [S17](https://rclone.org/pikpak/) —
  entirely separate from PikPak's native WebDAV server (usable via rclone's generic `webdav`
  backend with a manually-created credential [S10]).
- Third-party wrappers take a manually-created WebDAV credential via their own config/env
  (e.g. `PIKPAK_WEBDAV_URL` / `PIKPAK_WEBDAV_USERNAME` / `PIKPAK_WEBDAV_PASSWORD`, noting
  "PikPak uses username/password authentication (no API key)" for its own account API) —
  [S18](https://github.com/moderniselife/schrodrive/blob/5f22d400da54c2baf4e457191d0bcc95a45649df/README.md).
  All assume the key already exists.

## B) Key-management endpoint candidates

### B.1 Result: none found in public sources

Searched (2026-12-13): `pikpak webdav api key create`, `mypikpak webdav`,
`webdav.mypikpak.com`, `pikpak "webdav" github`, `site:github.com pikpak webdav`,
`api-drive.mypikpak.com webdav`, `"user.mypikpak.com" webdav`, `"connected_apps" pikpak api`,
`"personal_access_token" pikpak api github`, `github pikpak webdav credential create api`,
`pikpak webdav credential revoke delete`, plus Chinese/Korean/Thai-language variants of the
same. Fetched in full: official WebDAV help [S1], Connected Apps
manage/remove help [S2], Personal Access Token help [S3], PikPak launch blog [S4], AList driver
source [S16], rclone PikPak docs [S17], `uvn964/pikpak-webdav-integration` README [S19],
`bharathganji/pikpak-plus` readme [S20], and the web-drive shell
(`https://mypikpak.com/drive/all` returned only a loading image via fetch — no JS bundle URLs
were exposed to inspect; direct shell fetch from this sandbox also failed).

**No source states an HTTP method + path + payload for creating, listing, or revoking/removing
a PikPak WebDAV credential. Confidence: high that this is unpublished (not merely unsearched).**
Accordingly there are no "best candidate endpoints" to hand to implementation — only the
capture watch-list in §C.

### B.2 Nearest UI-level evidence (actions exist; wire format unpublished)

From official help [S1] (verbatim):

> "Go to Settings > Access & Integrations > WebDAV and enable WebDAV."
> "Create a WebDAV credential. PikPak displays the server address, username, and password
> required by your WebDAV client."
> "Each WebDAV credential appears in Account & Security > Connected Apps, where you can review
> its activity and remove it at any time."

From official Connected Apps help [S2] (verbatim):

> "You will see everything connected to your account, grouped by type, such as PikPak CLI,
> PikPak MCP, Personal Access Tokens, and WebDAV."
> "Open a group to see each connection, what it can access, how much transfer quota it has used,
> and when it was last active."
> "To disconnect one, select **Remove**. For AI tools connected through PikPak MCP, select
> **Revoke** instead. Access is revoked immediately…"
> "Removed connections remain visible with a Removed label until the end of the current month."

What this establishes (UI level only): multiple credentials can exist ("Each WebDAV
credential…"); a listing surface exists (Connected Apps, grouped by type); removal exists and
its UI verb for WebDAV is **Remove** (Revoke is reserved for MCP). Field names for the
underlying API remain unpublished — the listing description names displayed *concepts*
(permissions, quota used, last active), not JSON keys.

### B.3 False leads ruled out (do not use)

1. **`bharathganji/pikpak-plus` "WebDAV management"** [S20] — **Not PikPak endpoints.** It is a
   self-hosted sharing platform ("share their single PikPak Premium subscription… without
   disclosing master account credentials") whose backend stores its own credentials in a
   Supabase table `webdav_clients` and serves its own WebDAV at `http://<host>:<port>/webdav/`:
   > "Automated WebDAV Provisioning: Auto-generates rotating WebDAV clients every 24 hours…"
   > "Navigate to the **WebDAV** tab to retrieve your dynamically generated credentials (URL,
   > username, and password). New credentials are automatically provisioned every 24 hours."
   Its "generate WebDAV access tokens" are tokens for *its* server. Zero PikPak key-management
   calls. (Its companion SDK modules wrap the ordinary drive API like this codebase's.)
2. **Personal Access Tokens (PAT)** [S3] — a **separate** Connected Apps credential type
   (label + expiry 30d–1y + selectable permissions; "shows the token only once"). PAT endpoints,
   even if captured elsewhere, must not be assumed to be the WebDAV endpoints; different
   credential type, different UI. The PAT help is useful only as a pattern hint that Connected
   Apps credentials are managed per-type.
3. **AList/rclone native PikPak backends** [S16][S17] — account login to `/drive/v1/*`; they
   never touch WebDAV credentials. Their captcha usage is for drive file access, mirroring
   `get_download_url` in this codebase, and says nothing about WebDAV management requests.

### B.4 Confidence table

| Question | Answer from public sources | Confidence |
|---|---|---|
| WebDAV server host | `dav.mypikpak.com` (`.net` mirror also seen) | High |
| Premium/VIP-gated | Yes — official current help + launch blog | High |
| Manual UI create exists | Yes — Settings > Access & Integrations > WebDAV → Create a WebDAV credential | High |
| UI list exists | Yes — Account & Security > Connected Apps (WebDAV group) | High |
| UI remove exists | Yes — verb "Remove" for WebDAV | High |
| Multiple credentials allowed | Implied ("Each WebDAV credential…") | Medium |
| Generated password (≠ login password) | Two guides + official "create credential… displays password" | Medium |
| Username format (account vs generated) | Conflicted (§A.2) | Low — capture decides |
| Bearer token also displayed | One 2024 tutorial | Low |
| Create/list/remove **HTTP endpoints** | **Not found anywhere public** | High (as a negative result) |
| Captcha required for mgmt calls | Not mentioned in any public source | Unknown (§C Q1) |
| List returns secret? | Not documented; listing described via permissions/quota/activity only | Unknown (§C Q4–Q5) |
| Creation response fields (id/name/timestamps…) | Not published | Unknown (§C Q3) |

## C) Open questions the owner's capture must answer

Capture from the PikPak **web** UI on a disposable credential: (i) Settings > Access &
Integrations > WebDAV → create a credential; (ii) Account & Security > Connected Apps → open
the WebDAV group (list); (iii) remove that credential. For each network request triggered,
keep method, host, path, header **names**, and JSON **key names/structure** (redact values of
Authorization, tokens, and the generated password). Watch-list substrings to grep the HAR for:
`webdav`, `credential`, `connected`, `token`, `captcha/init`, `shield`.

1. **Create request:** HTTP method, host (`user.mypikpak.com` vs `api-drive.mypikpak.com` vs
   `.net` mirror), and exact path? Is enabling WebDAV (toggle) a separate call from credential
   creation? Request JSON keys — is there a name/label field? a permission/scope field
   (fixed `files:manage`?)? an expiry? Or an empty/minimal body?
2. **Captcha:** does a `POST …/v1/shield/captcha/init` precede create/list/remove, and if so
   what is its `action` string (pattern in this codebase: `POST:<absolute-url>` for login,
   `GET:/drive/v1/files/{id}` for download — `pikpakapi/__init__.py:319-322`, `:770-772`)?
   Is `X-Captcha-Token` (or a body `captcha_token`) sent on the management calls themselves?
3. **Create response fields (verbatim keys):** does it carry an id (for later revoke)? the
   secret under what key (`password`? `key`? `secret`? `token`?)? username? server
   url/address/host? a separate Bearer-token field (§A.3)? name/label echoed? timestamps
   (`created_at`, …)? status/permission fields?
4. **List endpoint:** does opening Settings > WebDAV or the Connected Apps WebDAV group issue
   a list request? Method/path? Per-item verbatim keys — id, name/label, permissions, quota
   used, last-active/last-used, created-at, removed/status? Pagination shape?
5. **Secret re-display:** does any list/response carry the password/secret value (keep key name,
   redact value), or is it present **only** in the create response? After reloading the page,
   is the password shown again (eye/copy) or masked/absent? — *This decides whether
   `ensure_webdav_key` can reconstruct credentials for a pre-existing key (`TASKS.md` open point).*
6. **Remove/revoke request:** method and path; is the credential id in the URL path, query, or
   JSON body, and under what key? Any confirmation payload? Response status/body shape on
   success? (UI verb is "Remove" [S2].)
7. **Headers (names only):** `Authorization`, `X-Captcha-Token`, `X-Device-Id`, others?
   Content-Type of each call?
8. **Username shape:** after creation, is the displayed WebDAV username the account
   email/username or a generated short id (§A.2 conflict)? Record only the *shape* (e.g.
   email vs opaque id), redact the value. Same for the displayed server address (host/scheme/port/path).
9. **Non-Premium behaviour (optional, if a free account is handy):** error JSON keys/values —
   does it follow this codebase's error shape (`error`, `error_code`, `error_description`;
   cf. `_handle_response`, `pikpakapi/__init__.py:223-233`)?
10. **Multiple credentials:** can a second credential be created while the first exists?
    Any per-account limit surfaced in UI/API? (Affects whether `ensure_*` create-new is safe.)

## Sources list

- [S1] PikPak Help — "Does PikPak support the WebDAV protocol?" (current; Premium gating, create
  flow, Connected Apps pointer):
  https://mypikpak.net/en-US/help-center/connected_apps/webdav/how_to
- [S2] PikPak Help — "How do I view, manage, or remove a Connected App?" (grouped listing;
  Remove vs Revoke; Removed label retained to month-end):
  https://mypikpak.net/en-US/help-center/connected_apps/managing_connected_apps/manage_or_remove_connected_app
- [S3] PikPak Help — "How do I create a Personal Access Token?" (PAT ≠ WebDAV; shown-once rule
  applies to PATs):
  https://mypikpak.net/en-US/help-center/connected_apps/personal_access_tokens/create_personal_access_token
- [S4] PikPak Blog — "WebDAV is Coming!" (2023-12-13; unified address + unique username/password;
  premium-only; read-only at launch):
  https://mypikpak.com/blog/webdav-is-coming
- [S5] cazoy1/pikpak-external-players (GitHub guide; `dav.mypikpak.com`; generated credentials
  "不同于登录账号"):
  https://github.com/cazoy1/pikpak-external-players
- [S6] wordupr.com — "PikPak 搭配 Alist 实现免翻墙下载资源" (`https://dav.mypikpak.com`, AList WebDAV mount):
  https://wordupr.com/post/pikpak-alist/
- [S7] rykgpll/pikpak-vidhub-webdav (GitHub guide; Premium prerequisite; Settings → Experimental
  Features → WebDAV):
  https://github.com/rykgpll/pikpak-vidhub-webdav
- [S8] App Inn forum topic (aggregated host list incl. `https://dav.mypikpak.com`):
  https://meta-edge.appinn.com/t/topic/75126/2
- [S9] skillhub.360.com / clawhub.ai — `pikpak-webdav-guide` skill (derived from official help
  pages; manage-files permission; remove via Connected Apps):
  https://skillhub.360.com/skills/pipiguai87-alt/pikpak-webdav-guide
- [S10] Gamer.com.tw forum tutorial (2024; `http://dav.mypikpak.com`; advanced-options Bearer token):
  https://forum.gamer.com.tw/Co.php?bsn=60606&sn=11956
- [S11] iterate-ch/cyberduck Discussion #16167 (`dav.mypikpak.com` HEAD 400):
  https://github.com/iterate-ch/cyberduck/discussions/16167
- [S12] yjl9903/BreadFS commit f6d11fb (`https://dav.mypikpak.net` client example):
  https://github.com/yjl9903/BreadFS/commit/f6d11fb
- [S13] ricedrive.com migration guide (generated password, "not your regular login password"):
  https://www.ricedrive.com/static/en/migrate-pikpak-to-dropbox-without-downloading.html
- [S14] PTT VR board post (2025-12-15; account username + login password claim):
  https://www.ptt.cc/bbs/VR/M.1765786291.A.A47.html
- [S15] mpv-player/mpv Issue #13965 (example `dav.mypikpak.com` URL with short username shape):
  https://github.com/mpv-player/mpv/issues/13965
- [S16] AlistGo/alist `drivers/pikpak/driver.go` (account login, `/drive/v1/*`, captcha at login;
  no WebDAV mgmt):
  https://raw.githubusercontent.com/AlistGo/alist/main/drivers/pikpak/driver.go
- [S17] rclone PikPak backend documentation (account username/password + token; no WebDAV mgmt):
  https://rclone.org/pikpak/
- [S18] moderniselife/schrodrive README (`PIKPAK_WEBDAV_*` env config for a manually-created key):
  https://github.com/moderniselife/schrodrive/blob/5f22d400da54c2baf4e457191d0bcc95a45649df/README.md
- [S19] uvn964/pikpak-webdav-integration README (manual enable-only guide; Premium-only note):
  https://github.com/uvn964/pikpak-webdav-integration/blob/main/README.md
- [S20] bharathganji/pikpak-plus `readme.md` (own-server WebDAV token generation — ruled out, §B.3):
  https://github.com/bharathganji/pikpak-plus/blob/main/readme.md

Local codebase conventions referenced: `PikPakAPI/pikpakapi/__init__.py` — hosts `:45-46`,
`X-Captcha-Token` header `:159-160`, `error_code 16` refresh `:229-231`,
`_request_get/post/patch/delete` `:235-263`, `captcha_init` `:286-303`,
login action `:319-322`, `get_download_url` captcha pattern `:770-778`.
