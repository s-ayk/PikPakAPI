# PikPak WebDAV JS forensics R2b — lazy chunks, call sites, captcha actions

Date: 2026-12-13 · Worker R2b (continuation of R2, `docs/webdav-js-forensics.md`) ·
Follows `TASKS.md` R2b row. Step 1 checked the two full-stack HAR bundles
(`7991.2d5d74f2.js`, `684.4f48028c.js`); Step 2 (triggered: no WebDAV call sites in
Step 1) resolved the webpack chunk map from the entry page and searched the lazy +
service chunks, where the call sites were found.
Rules obeyed: public static bundles only (Python `urllib`; pwsh/curl Schannel fails in
this sandbox, per R2), no JavaScript executed, no PikPak API called, temp downloads
under `captures/js/` deleted before handoff, this file is the only kept output.
All snippets ≤600 chars, verbatim contiguous excerpts, filename cited per snippet.
**No string is guessed**: derived action strings in the verdict are computed from a
quoted runtime template + quoted call-site paths (§Captcha chain).

## Verdict — captcha `action` per method: FOUND (runtime-derived)

The action strings are **not literals in any bundle**; the captcha client derives them
from the request at runtime (template quoted in §Captcha chain). No caller in the
traced chain passes a `captchaAction` override (`captchaAction` hits: 8005=0, main=0,
3960=0, 6193=0, 9169=0; only the override branch itself in 684=2). The call sites pass
absolute URLs (`<api-dav origin>` + path) and methods verbatim (§Call sites). Therefore:

| Op | Derived `action` (method + ":" + URL pathname) | Basis |
|---|---|---|
| List | `GET:/webdav/v1/applications` | `8005`: GET + `/webdav/v1/applications` |
| Create | `POST:/webdav/v1/application` | `8005`: POST + `/webdav/v1/application` |
| Delete/revoke | `DELETE:/webdav/v1/application` | `8005`: DELETE + `/webdav/v1/application` |
| Toggle (bonus) | `POST:/webdav/v1/toggle-enable` | `8005`: POST + `/webdav/v1/toggle-enable` |
| Regenerate password (bonus) | `POST:/webdav/v1/renew-password` | `8005`: POST + `/webdav/v1/renew-password` |
| Update props (bonus) | `PATCH:/webdav/v1/application` | `8005`: PATCH + `/webdav/v1/application` |

## Step 1 result — 7991 and 684 hold the captcha machinery, not the call sites

- `7991.2d5d74f2.js` (61937 B, sha256 `84db7a62ac4e83f2740080a555f50011bd071d45a5ed146ce8fa2e164203c6da`):
  @xbase user/auth client. WebDAV literals all 0; `captcha`=8 (auth calls pattern),
  `/v1/`=29 (auth/user URLs). Relevant shared plumbing: `this._innerRequest(s.AUTH_SIGN_IN_URL,{method:"POST",body:t,withCaptcha:!0,withCaptchaMeta:n})`
  and device header builder `"string"==typeof e.deviceId&&(n["x-device-id"]=encodeURIComponent(e.deviceId))`.
- `684.4f48028c.js` (31770 B, sha256 `78ef90552c180449b190aa93ad50b30e754fe978e9bdbf35801cb2f62f618049`):
  `@xbase/captcha` SDK (package version `8.1.4` in tail). WebDAV literals all 0, but this is
  where `x-captcha-token` is attached (1 hit) and shield init is called (`shield`=6) — the
  bottom-of-parent-stack bundle, consistent with the coordinator's stack note.

## Step 2 route — entry → chunk map → connect-apps UI → service chunk 8005

`https://mypikpak.com/drive/all` (9281 B) script-tag srcs (regex-extracted) include
`/drive/main.fd2f4dbe.js`, `/drive/8005.89b65d2d.js`, `/drive/3960.420fbced.js`,
`/drive/4545.2bc9ea2a.js`, `/drive/6193…` is *not* entry-loaded (lazy). In
`main.fd2f4dbe.js` (260264 B, sha256 `5dec55692f07a66a77d442b3e11809959da08901f1b9787f6e3722e472d982aa`)
the webpack id→hash map contains e.g. `1378:"76ac64ee",1393:"57ae9625",1409:"e92c80b5",1459:"987f391b"`
with public path `c.p="/drive/"` (both verbatim in `main.fd2f4dbe.js`). Validation:
map values 7991=`2d5d74f2`, 684=`4f48028c` match their filenames (entry-loaded chunks
like 308/4545 are absent from the lazy map — they load via script tags, expected).

Fetching the `connect-apps` route dep chunks (ids from `4545` per R2 notes, incl.
1409/6050/6193/8874) found module 48543 + all `webdav` UI hits in
`6193.3edfed0b.js` (270707 B, sha256 `542adc82aa732128239220cbd418517e5cf228acd1708643c90fecb26b929c47`):
the Connected Apps page (type enum `t.WEBDAV="webdav"`, `webDAVVisible` dialog state,
delete flow reading `deletePayload.username/password`). 6193 calls imported service
functions (e.g. `(0,uo.WS)(…)` for delete); it contains no `/webdav/v1/…` literals itself
(`/v1/`=0). Other scanned lazy chunks (6948, 7103, 2681, 8035, 2703, 9936, 2810, 8490,
6401, 8874, 6050, 1409, 4337, 9547): `webdav`=0 in each.

The service definitions are in entry chunk `8005.89b65d2d.js` (29778 B,
sha256 `ea5d75de5fec39522cb29eb299c648c6fa1d3143d7e406719561f859f24e742d`).
All other entry chunks scanned (39 script srcs): `webdav`=0 except `9169` (i18n strings,
below), `7212` (4 hits = `payment-webdav.svg` icon CSS only), `main` (2 hits =
`webDAVVisible/webDAVDirty` store state keys).

## Call-site evidence (`8005.89b65d2d.js` — the bundle that held the call sites)

Dispatcher + imports (web path = `r.default`, module 76119 in `main`; bridge path is the
native-app branch): `var n=a(10467),s=a(54756),o=a.n(s),r=a(76119),i=a(12063),u=a(37697),c=a(75032),d=a(70217),l=function(t,e,a){return((0,i.F7)()?c.Ty:r.default)(t,e,a)}`
(`8005.89b65d2d.js`). Exports: `LN:function(){return v},WS:function(){return _},r1:function(){return p},tM:function(){return f},ti:function(){return A}`
(`8005.89b65d2d.js`) — ti=list (A), tM=create (f), WS=delete (_), r1=toggle (p), LN=renew (v).

- List: `A=function(){return l("".concat(d.f4,"/webdav/v1/applications"),{method:"GET",withCredentials:!0},u.Mn.callBridge)}`
  (`8005.89b65d2d.js`)
- Create: `l("".concat(d.f4,"/webdav/v1/application"),{method:"POST",withCredentials:!0,body:{application_name:e.applicationName}},u.Mn.callBridge)`
  (`8005.89b65d2d.js`)
- Delete: `l("".concat(d.f4,"/webdav/v1/application"),{method:"DELETE",withCredentials:!0,body:{username:e.username,password:e.password}},u.Mn.callBridge)`
  (`8005.89b65d2d.js`)
- Toggle (bonus): `l("".concat(d.f4,"/webdav/v1/toggle-enable"),{method:"POST",withCredentials:!0,body:{enable:e.enable}},u.Mn.callBridge)`
  (`8005.89b65d2d.js`)
- Renew password (bonus): `l("".concat(d.f4,"/webdav/v1/renew-password"),{method:"POST",withCredentials:!0,body:{username:e.username,password:e.password}},u.Mn.callBridge)`
  (`8005.89b65d2d.js`)
- Update props (bonus): `l("".concat(d.f4,"/webdav/v1/application"),{method:"PATCH",withCredentials:!0,body:{username:e.username,password:e.password,modify_props:{application_name:e.application_name,max_entries_in_response:e.max_entries_in_response,optimized_for_media_play:e.optimized_for_media_play,read_only:e.read_only}}},u.Mn.callBridge)`
  (`8005.89b65d2d.js`)

Cross-confirmation from the list mapper in the same file:
`delete_payload:{username:t.username,password:t.password}` (`8005.89b65d2d.js`) — the UI's
delete identifier is the username+password pair, matching the HAR contract in TASKS.md.
No call site passes `withCaptcha` or `captchaAction` (0 hits in `8005.89b65d2d.js`).

Management-host origin (`d.f4`, module 70217 in `3960.420fbced.js`, 69592 B):
`70217:function(e,t,n){n.d(t,{$e:function(){return w},AS:function(){return v},Dl:function(){return p},Nh:function(){return I},Sc:function(){return g},f4:function(){return h}`
and `d="https://".concat(""),p="".concat(d,"api-drive.").concat((0,s.FB)()),h="".concat(d,"api-dav.").concat((0,s.FB)()),v="".concat(d,"user.").concat((0,s.FB)())`
(both `3960.420fbced.js`). So `d.f4` = `https://api-dav.` + root-domain fn `FB()` —
on `mypikpak.com` this is `https://api-dav.mypikpak.com`, the HAR management host.

## Captcha chain (how the token is obtained/attached — verbatim mechanism)

1. **Action derivation** (`684.4f48028c.js`): `d=n.url.startsWith("http")?n.url:"".concat(r._apiOrigins[0]).concat(n.url),_=new URL(d).pathname,c.method=c.method||"GET",m="string"==typeof(null===(l=n.requestOptions)||void 0===l?void 0:l.captchaAction)?null===(p=n.requestOptions)||void 0===p?void 0:p.captchaAction:"".concat(c.method,":").concat(_)`
   — default action = `method + ":" + pathname` (host/query excluded); explicit
   `requestOptions.captchaAction` string would override (unused by the traced callers).
2. **Token attach** (`684.4f48028c.js`): `return t.next=4,r._captchaTokenInfoManager.getCaptchaTokenInfo(m,g,n.renewCaptcha);case 4:(v=t.sent).hadRequestInit&&s++,v.captchaTokenInfo.captcha_token&&(c.headers["x-captcha-token"]=v.captchaTokenInfo.captcha_token)`
   (`g` = caller `withCaptchaMeta` or `{}`).
3. **Shield init** (`684.4f48028c.js`): `o._requestClient.request({url:"/v1/shield/captcha/init",requestOptions:{method:"POST",headers:a,body:{client_id:o._clientId,action:t,device_id:o._originDeviceId,captcha_token:r,meta:n}}})`
   — `t` is the derived action from (1); body keys verbatim: `client_id, action, device_id, captcha_token, meta`.
4. **Retry on captcha-required** (`684.4f48028c.js`): `!r._isCaptchaResponseError(C)){t.next=8;break}return w=!!n.withCaptcha,t.abrupt("return",r._innerRequest({url:n.url,requestOptions:n.requestOptions,lastResponseError:C,renewCaptcha:w,withCaptcha:!0,`
   — a captcha-required/invalid response retries the same request with `withCaptcha:!0`.
5. **Dispatcher default** (`main.fd2f4dbe.js`, module 42410 internal `E`):
   `r=m(m({method:"GET",withCaptcha:!0},t),{},{withCaptchaMeta:{captcha_sign:"1.".concat(O),client_version:y,package_name:k,user_id:(0,h.A)()||"",timestamp:g},headers:m({"x-device-id":(0,v.A)()},null==t?void 0:t.headers)})`
   then `e.next=1,l.request(n,r)` (same snippet region). Caller options `t` spread over
   `{method:"GET",withCaptcha:!0}` defaults — the 8005 callers pass no `withCaptcha` key, so
   the default stands; meta keys verbatim: `captcha_sign, client_version, package_name, user_id, timestamp`;
   sign prelude: `A=b.A.algorithms,g=b.A.timestamp,y=b.A.clientVersion,k=b.A.packageName,C=b.A.clientId,I=""+C+y+k+(0,v.A)()+g,O=_(A,I)`
   (all `main.fd2f4dbe.js`). The sign helper is a salt-chain hash with log tag
   `"[calculateCaptchaSign:]"` (same file) — full algorithm not reversed here (see Unknowns).
6. **76119 link** (`main.fd2f4dbe.js`): module 76119 (whose `default` 8005 calls) imports
   `b=t(42410)`, `a=t(82284)` (header verbatim in file) and its default awaits `b.A` before
   `s=a.$http(e,E(E({},n),{},{headers:o}))`. The exact `$http` binding assignment was not
   statically traced in this pass (labelled partial-trace; see Unknowns) — it does not affect
   the derivation: every traced layer either defaults `withCaptcha` on or retries with it on,
   and none sets `captchaAction`.

## `dav.pikpak.ai` origin: still not found as a literal (searched everywhere fetched)

`dav.pikpak.ai` = 0 and `dav.mypikpak` = 0 in **every** fetched file (~70 bundles incl.
7991, 684, 6193, 8005, main, 3960, 9169, 7212, all entry/lazy scans). `dav.` hits exist only
as `api-dav.` host construction (§Call sites) and `payment-webdav.svg` CSS. The locale chunk
`9169.b008664f.js` (153479 B) carries only labels:
`"83230qxnm1x41nxcolmtd":"Universal Endpoint","b3n7m9k2q4p8w5":"Alternative Endpoint","c5x1z8v6n2l0s9":"Legacy Endpoint","d7f4g2h6j8k0l3":"Try this if you can\'t connect to the primary endpoint.","e9r5t3y1u7i9o2":"Upload not supported"`
(`9169.b008664f.js`). **Origin verdict: not evidenced in fetched bundles.** The endpoint
*values* must be rendered by the WebDAV settings dialog component (Universal/Alternative/
Legacy labels exist), whose chunk was not among Step-2 targets reached here (connect-apps
deps + entry chunks); alternatives are remote config. TASKS.md's owner-reported
`https://dav.pikpak.ai` remains the only source for the display value; HAR responses carry
no `url` field (per TASKS.md), favouring a UI-side constant in that dialog component
(*inference, labelled*).

## Bonus endpoints (labelled; verbatim in `8005.89b65d2d.js` unless noted)

In-scope WebDAV (out of the original create/list/delete scope, found at the same call sites):
- Enable toggle: `POST <f4>/webdav/v1/toggle-enable`, body `{"enable": …}` (§Call sites).
- Regenerate/renew password: `POST <f4>/webdav/v1/renew-password`, body
  `{"username": …, "password": …}` (§Call sites). UI confirms:
  `"9z5eoqch8nqmjin246y3ka":"Confirm Regenerate Password","4frpyonl12z0uwrbjaloee":"This will cause the next connection from a WebDav client that has logged the current password to fail until it is updated with the new password."`
  (`9169.b008664f.js`).
- Update props: `PATCH <f4>/webdav/v1/application`, body
  `{"username","password","modify_props":{"application_name","max_entries_in_response","optimized_for_media_play","read_only"}}`
  (§Call sites).

Not WebDAV (do not confuse): PAT regenerate in the same file —
`U=function(t){return(0,l.default)("".concat(c.AS,"/v1/user/pat/regenerate"),{method:"POST",body:t,withCredentials:!0})}`
(`8005.89b65d2d.js`) — Personal Access Token endpoint, different credential type (cf. R §B.3).

## Hit-count table (dispatch search set; key files)

| Term | 7991 | 684 | 6193 | 8005 | main | 3960 | 9169 | 7212 |
|---|---|---|---|---|---|---|---|---|
| `webdav/v1/application` | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 |
| `webdav/v1/applications` | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| `api-dav` | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 |
| `/webdav` | 0 | 0 | 0 | 6 | 0 | 0 | 0 | 0 |
| `dav.pikpak.ai` / `dav.mypikpak` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `max_entries_in_response` | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| `optimized_for_media` | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| `application_name` | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 |
| `regenerate` | 0 | 0 | 70† | 1 | 0 | 0 | 15 | 0 |
| `x-captcha-token` | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `shield` | 0 | 6 | 0 | 0 | 2 | 0 | 0 | 4 |
| `captcha` | 8 | 132 | 0 | 0 | 12 | 0 | 3 | 0 |
| `captchaAction` | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| `/v1/` | 29 | 1 | 0 | 11 | 12 | 0 | 0 | 0 |

† `6193` regenerate hits are overwhelmingly CSS class names (`.connect-apps-pat-regenerate-dialog…`).
(`9169` `webdav` substring = 21, all inside i18n label strings — not paths.)

## Remaining unknowns

1. **`dav.pikpak.ai` literal origin** — absent from all fetched files; needs the WebDAV
   settings dialog component chunk (trace the `webDAVVisible` dialog route in `main`/6193
   imports to its lazy chunk) or a config response. Library can keep the TASKS.md constant.
2. **`$http` binding between 76119.default and 42410.E** — partially traced (§Captcha chain
   step 6): await-`b.A`-then-`a.$http` structure is verbatim, the assignment binding 42410's
   `E` as `$http` was not located statically. Does not affect derived actions (see ^).
3. **`captcha_sign` algorithm** — prelude + salt-chain helper located (`main.fd2f4dbe.js`,
   §Captcha chain step 5) but not fully reversed; worker A must decide whether shield init
   validates `meta` (`captcha_sign` over clientId/version/package/deviceId/timestamp) for
   non-browser clients. Mocked tests cannot answer this; only a live trial (owner `.env`,
   disposable account) or capture of a real `shield/captcha/init` request/response can.
4. **Native bridge path** (`c.Ty` branch in 8005 dispatcher) — not assessed; HAR/web path
   (`r.default`) is the one evidenced here.

## Method / reproducibility

Temp dir `captures/js/` (created; all bundles/scripts/outputs deleted before handoff;
coordinator-owned `captures/parse_har*.py` untouched). Fetches (Python urllib only):
Step 1: `7991.2d5d74f2.js`, `684.4f48028c.js`. Step 2: `https://mypikpak.com/drive/all`
→ script srcs → `main.fd2f4dbe.js` (chunk map) → connect-apps/api-key-manage dep chunks
(6948, 7103, 2681, 8035, 2703, 9936, 2810, 8490, 6401, 8874, 6050, **6193**, 1409, 4337, 9547
fetched+scanned; entry-id chunks without lazy hashes already covered via script tags) →
all 39 entry script-tag chunks fetched+scanned (hits: **8005** service, 9169 i18n,
7212 icon CSS, main store/dispatcher, 3960 origins). Local text search only; no JS
executed; no PikPak API endpoint called. Key-file hashes in §Step 1/2 and provenance
table entries above; whole bundles never pasted into notes/context.
