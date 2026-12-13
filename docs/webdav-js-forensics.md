# PikPak WebDAV JS-bundle forensics — captcha `action` strings (worker R2)

Date: 2026-12-13 · Worker R2 (JS forensics) · Spec-locked follow-up to `TASKS.md`
"CAPTURE-VERIFIED contract" (blocker: per-method captcha `action` strings unknown —
no `shield/captcha/init` entry in the owner's HAR export).
Scope obeyed: public static bundles only, downloaded to a temp folder inside the project,
searched locally as text, **no JavaScript executed, no PikPak API endpoint called**,
bundles and scratch scripts deleted before handoff. This file is the only kept output.
Every factual claim below cites a bundle filename + verbatim snippet (all snippets
≤600 chars, contiguous excerpts; `...` marks truncation). **No action string is guessed
anywhere in this file.**

## Verdict (captcha action per method)

| Op (from HAR, TASKS.md) | Captcha `action` string | Call site in these bundles |
|---|---|---|
| `GET /webdav/v1/applications` (list) | **Not found in these bundles** | **Not present** — 0 hits (see table) |
| `POST /webdav/v1/application` (create) | **Not found in these bundles** | **Not present** — 0 hits |
| `DELETE /webdav/v1/application` (revoke) | **Not found in these bundles** | **Not present** — 0 hits |

Supporting negatives (all three bundles):

- No `METHOD:/…` action template of any kind: search `(GET|POST|PUT|PATCH|DELETE):/`
  = **0 hits** in `308.c7391422.js`, `3478.3a15a3e9.js`, `4545.2bc9ea2a.js`.
- No captcha-token plumbing: `X-Captcha-Token` / `x-captcha-token` = **0**, `shield` = **0**
  in all three. (`captcha` appears only in `4545.2bc9ea2a.js`, 3 hits — §Captcha below.)
- No WebDAV addressing at all: `webdav` (case-insensitive) = **0**, substring `dav`
  (case-insensitive) = **0**, `api-dav` = **0**, `/v1/` = **0** in all three; the single
  `/v1` substring anywhere is an unrelated feedback URL in `4545.2bc9ea2a.js`:
  `s="https://api-drive.pikpak.site/feedback/v1",d="".concat(_,"/xpan")`

Obfuscation sanity checks (all negative, `4545.2bc9ea2a.js` unless noted): quoted split
strings `"web"`/`"dav"` — the only `"web"` hits are platform detection
(`A=function(){return d?"android":s()?"ios":f()&&p()?"mac":"web"}`, `4545.2bc9ea2a.js`),
`"dav"` = 0; hex/unicode escapes `\x77` / `u0077` = 0 in all three; `fromCharCode` = 0
in `308`/`4545` (1 hit in `3478` is a core-js JSON helper); `atob` = 1 hit in `4545`
(base64→Blob file helper, not path decoding); `sourceMappingURL` present in all three
tails (e.g. `//# sourceMappingURL=4545.2bc9ea2a.js.map`, `4545.2bc9ea2a.js`) — maps were
not fetched (out of the dispatched scope; they would describe these same chunks).

## What was fetched (all three URLs succeeded — no 404/hash change)

Downloaded 2026-12-13 from `https://mypikpak.com/drive/<file>` (sandbox note: PowerShell
`Invoke-WebRequest` and `curl.exe`/Schannel failed with `SEC_E_NO_CREDENTIALS`; Python
`urllib` succeeded. No retries against any PikPak API — static files only.)

| Bundle | Bytes | SHA-256 | Actually contains |
|---|---|---|---|
| `308.c7391422.js` | 161487 | `164f110a42a63405fcdb497bc22ab7de60b6ede019cbe4b1d01b90920a7ed302` | Sentry browser SDK chunk |
| `3478.3a15a3e9.js` | 51215 | `ac0199e938625d19c55f465fdc37ed272e68706c054f405b0472a41487d3c1ed` | core-js polyfill chunk |
| `4545.2bc9ea2a.js` | 133805 | `ece375a39aab1cd3e8f6b7229e541ca205876ed641ac04ddccc9a0b3ad62b703` | App bridge/router + generic transport helpers |

Bundle identities (verbatim):

- `308.c7391422.js` — Sentry: `_global.SENTRY_RELEASE={id:"v2.41.1-6-ga6006ef7"},(self.webpackChunkpikpak_web=self.webpackChunkpikpak_web||[]).push([[308],{61221:function(t,e,n){n.d(e,{i:function(){return d}});`
  Its `action` hits (105) are Sentry interaction tracing (`interactionId` etc.), not
  captcha actions.
- `3478.3a15a3e9.js` — core-js: `{version:"3.49.0",mode:n?"pure":"global",copyright:"© 2013–2025 Denis Pushkarev (zloirock.ru), 2025–2026 CoreJS Company (core-js.io). All rights reserved.",license:"https://github.com/zloirock/core-js/blob/v3.49.0/LICENSE"`
  No network code at all (`fetch(` = 0, `XMLHttpRequest` = 0).
- `4545.2bc9ea2a.js` — app chunk (bridge id `PikPak_JS_BRIDGE_…`, router, shared utils);
  described in the next sections. It contains **no** `/v1/…` API path strings (above).

## Search results (hit counts per bundle; method = local case-insensitive text search)

| Search | `308.c7391422.js` | `3478.3a15a3e9.js` | `4545.2bc9ea2a.js` |
|---|---|---|---|
| `webdav/v1/application` | 0 | 0 | 0 |
| `webdav/v1/applications` | 0 | 0 | 0 |
| `api-dav` | 0 | 0 | 0 |
| `/webdav` | 0 | 0 | 0 |
| `dav` (substring, ci) | 0 | 0 | 0 |
| `dav.pikpak.ai` | 0 | 0 | 0 |
| `dav.mypikpak` | 0 | 0 | 0 |
| `max_entries_in_response` | 0 | 0 | 0 |
| `optimized_for_media` | 0 | 0 | 0 |
| `application_name` | 0 | 0 | 0 |
| `regenerate` | 0 | 0 | 0 |
| `applications` (word, ci) | 0 | 0 | 0 |
| `X-Captcha-Token`/`x-captcha-token` | 0 | 0 | 0 |
| `shield` | 0 | 0 | 0 |
| `captcha` (ci) | 0 | 0 | 3 |
| `(GET\|POST\|PUT\|PATCH\|DELETE):/` | 0 | 0 | 0 |
| `/v1/` | 0 | 0 | 0 |
| `/v1` (any) | 0 | 0 | 1 (feedback URL, above) |
| `fetch(` | 0 | 0 | 2 (generic wrapper, below) |

## Call-site evidence: generic transport only — URLs are caller-supplied elsewhere

No WebDAV call site exists in these bundles. What `4545.2bc9ea2a.js` does contain is the
shared transport the (absent) call sites would use — URL and method arrive as arguments:

- Generic fetch wrapper (`4545.2bc9ea2a.js`): `c=Object.assign({method:"GET",mode:"cors"},n),u=Object.assign({"content-type":"application/json"},c.headers),c.headers=u,c.body&&"string"!=typeof c.body&&(c.body=JSON.stringify(c.body))`
  and `s.abort()},c.timeout),e.next=2,fetch(r,c);case 2:_=e.sent` — i.e. `fetch(r, c)`
  with caller-supplied `r` (URL) / `c` (options). No literal URL is built here.
- JS-bridge request helper (`4545.2bc9ea2a.js`): `"GET"===(a={url:e,method:r.method||"GET",headers:r.headers,body:r.body,withCredential:r.withCredentials}).method&&a.body&&(console.warn("ppRequest: GET request cannot pass body, the body has been automatically removed"),delete a.body)`
  — again caller-supplied `{url, method, headers, body}`.

Why the HAR initiator frames name these files (labelled inference): `308.c7391422.js`
instruments network calls — `const a="__sentry_xhr_v3__";function c(t){(0,r.s5)("xhr",t),(0,r.AS)("xhr",u)}function u(){if(!o.j.XMLHttpRequest)return;const t=XMLHttpRequest.prototype;t.open=new Proxy(t.open,{apply(t,e,n){const o=new Error,`
(`308.c7391422.js`) — so Sentry's XHR/fetch tracing frames plausibly appear in initiator
stacks without containing the call-site strings. `4545.2bc9ea2a.js` plausibly appears via
the generic wrappers above. Initiator frame ≠ defining chunk: the literal
`/webdav/v1/application…` strings and any `action` templates must live in a lazily-loaded
chunk that none of these three bundles is (see Unknowns/Fallback).

## Captcha construction near the calls: not in these bundles

The only `captcha` material in any bundle is in `4545.2bc9ea2a.js`, and it is login-flow
configuration + a standalone recaptcha route — nothing tied to WebDAV calls:

- `m={loginInitOptions:{isLoginFlow:!0,apiOrigins:[u],clientId:p,appVersion:"1.0.0",enableLocalDeviceSignInWeb:!0,enableSynchornizeAppLoginState:!0,useAppClientId:!1,captchaRedirectPage:"".concat(_,"/loading"),appId:""`
  (`4545.2bc9ea2a.js`) — the sole `captchaRedirectPage` hit; no `action`, no token header.
- `{path:"/recaptcha",name:a.xW.RECAPTCHA,component:function(){return Promise.all([n.e(9460),n.e(8902),n.e(5031),n.e(8480)]).then(n.bind(n,58480))},meta:{noAuth:!0}}`
  (`4545.2bc9ea2a.js`) — recaptcha page is itself a lazy chunk (9460/8902/5031/8480 → module 58480).

So: **how the `x-captcha-token` for the list/create/delete calls is obtained — including
any `action` string, absolute-URL template, or shared generic action — is not determinable
from these three bundles.** No `shield/captcha/init` URL, request shape, or token-attach
code for these calls appears in any of them.

## `dav.pikpak.ai` origin: not in these bundles

`dav.pikpak.ai` = 0 hits and substring `dav` = 0 hits in all three bundles, so these
files cannot show whether the displayed server address is a constant, a host-suffix
construction, or an API field. The only `pikpak.ai` material is root-domain handling in
`4545.2bc9ea2a.js`:

- `function t(){var e=location.hostname;if(e.endsWith(".pikpak.ai"))return e;var r=e.split(".");return"".concat(r[r.length-2],".").concat(r[r.length-1])}`
  (`4545.2bc9ea2a.js`) — last-two-labels root-domain extraction; says nothing about `dav.`
- `(0,u.A)(S,"DEFAULT_PIKPAK_ROOT_DOMAINS",["mypikpak.com","mypikpak.net","pikpak.me","pickpackapp.com","pikpakdrive.com","pikpak.cc","pickpack.me","pikpak.io","pikcloud.net","pikpax.net","pikpakse.com","pikpak.site","pikpak.ai"])`
  (`4545.2bc9ea2a.js`)

**Origin verdict: not evidenced in these bundles.** The normalised caller URL
`https://dav.pikpak.ai` in `TASKS.md` remains owner-reported UI display; whether the UI
hardcodes it or renders an API field must be settled in the chunk that renders the
credential (or from the HAR response bodies, which per TASKS.md carry no `url` field).

## Bonus findings (out-of-scope secondary searches — brief, clearly labelled)

- Secondary terms: **no hits, no bonus endpoints.** `max_entries_in_response`,
  `optimized_for_media`, `application_name`, `regenerate` = 0 in all three bundles
  (table above). No update/regenerate method+path strings exist in these files to report.
- Structural pointer (bonus, inference labelled): `4545.2bc9ea2a.js` is the router and it
  registers the key-management surfaces as lazy routes whose page chunks are **not** among
  the three bundles:
  - `{path:"/".concat(a.xW.API_KEY_MANAGE),name:a.xW.API_KEY_MANAGE,component:function(){return Promise.all([n.e(9460),n.e(8902),n.e(4867),n.e(5031),n.e(2231),n.e(5898),n.e(1345),n.e(9719),n.e(6725),n.e(6948),n.e(7103),n.e(2681),n.e(2255),n.e(8035),n.e(1048),n.e(2703),`
    (`4545.2bc9ea2a.js`, truncated at 600 chars) with `e.API_KEY_MANAGE="api-key-manage"`
    (`4545.2bc9ea2a.js`).
  - Connect-apps route ends `n.e(8874),n.e(6050),n.e(6193),n.e(1409)]).then(n.bind(n,48543))},meta:{title:(0,o.t)("connect-apps-title"),layout:d}`
    (`4545.2bc9ea2a.js`) with `e.CONNECT_APPS="connect-apps"` (`4545.2bc9ea2a.js`).
  The WebDAV credential UI (and therefore the call sites) almost certainly lives in one of
  these lazy page chunks or a shared API-service chunk — *inference* from the route
  registration only; the three dispatched bundles do not contain it. Chunk filename hashes
  cannot be resolved from these files (quoted `*.js` filenames = 0 in all three; the
  webpack chunk-id→hash map lives in the main/entry runtime chunk, not dispatched here).

## What remains unknown + fallback

Unknown after this pass (unchanged from TASKS.md blocker, now with negative evidence):

1. Per-method captcha `action` strings for GET-list / POST-create / DELETE-revoke.
2. Where/how the `x-captcha-token` (+`x-device-id`) for the `api-dav` calls is minted —
   no shield/init call site in these bundles.
3. Origin of displayed `dav.pikpak.ai` (constant vs API field vs suffix construction).
4. Any regenerate/update endpoint (bonus searches: absent here; UI presence per TASKS.md).

Fallbacks (either suffices; first is direct evidence):

- **Owner captcha-segment capture (recommended):** DevTools/HAR export *including* the
  `POST …/shield/captcha/init` entries (request-body `action` values, redacting only the
  returned token values) immediately preceding each `api-dav` list/create/delete on a
  disposable key. The `action` fields answer unknowns 1–2 verbatim.
- **Follow the lazy chunks (re-dispatch R2b):** fetch the webpack main/entry chunk to
  resolve chunk-id→hash filenames, then download the `connect-apps` (binds module 48543)
  and `api-key-manage` page chunks registered in `4545.2bc9ea2a.js` (snippets above) and
  repeat the searches in §Search results. Public static bundles only; same delete-after
  protocol.
- Live trial only after (1) is known, on a disposable account via owner's local `.env`
  (TASKS.md decision 6) — not a substitute for the missing strings.

## Method / reproducibility

Temp dir `captures/js/` (created, then deleted with all contents). Local Python text
search over the three files for: `webdav/v1/application(s)`, `api-dav`, `/webdav`,
`dav.pikpak.ai`, `dav.mypikpak`, `max_entries_in_response`, `optimized_for_media`,
`application_name`, `regenerate`, `X-Captcha-Token`, `captcha`, `shield`,
`(GET|POST|PUT|PATCH|DELETE):/`, plus sanity terms (`dav`, `applications`, `/v1`,
quoted `"web"`/`"dav"`, `\x77`, `u0077`, `fromCharCode`, `atob`, `fetch(`, `.js`
filenames, `sourceMappingURL`). Snippets above are the only excerpts retained; whole
bundles were never pasted into notes/context. No PikPak API endpoint was called and no
downloaded JavaScript was executed.
