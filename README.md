# PikPakApi

PikPak API Python 实现

## Install

```sh
pip3 install pikpakapi
```

## Usage

```python
client = PikPakApi(
    username="your_username",
    password="your_password",
)
await client.login()
await client.refresh_access_token()
await client.offline_list()
```

## WebDAV API keys

WebDAV requires a PikPak Premium account. Management calls go to
`api-dav.mypikpak.com` automatically, with captcha handling inside each
method below — callers just `await` them as usual (each method performs its
own captcha init internally, as `get_download_url` does).

```python
client = PikPakApi(
    username="your_username",
    password="your_password",
)
await client.login()

# Get an existing key or create one; returns
# {"url": "https://dav.pikpak.ai", "username": ..., "password": ...,
#  "application_name": ..., "id": ...}
creds = await client.ensure_webdav_key()
print(creds["url"])  # https://dav.pikpak.ai
print(creds["username"])
print(creds["password"])

# Optional: list keys, or create a named one (name is optional;
# auto Client-N when omitted).
keys = await client.list_webdav_keys()
new_key = await client.create_webdav_key(name="Client-3")

# Optional: regenerate the password (the old password stops working
# for WebDAV clients) and/or update advanced settings. Renew, update and
# revoke identify a key by its username + password pair, NOT by id.
creds = await client.renew_webdav_key_password(creds["username"], creds["password"])
updated = await client.update_webdav_key(
    creds["username"], creds["password"], read_only=1, max_entries_in_response=500
)
# Advanced params for update_webdav_key: application_name,
# max_entries_in_response, optimized_for_media_play, read_only.

# Optional: account-level WebDAV switch.
await client.toggle_webdav_enable(True)
await client.toggle_webdav_enable(False)

# Revoke explicitly when done.
await client.revoke_webdav_key(creds["username"], creds["password"])
```

- The caller-facing server URL in `creds["url"]` is
  `https://dav.pikpak.ai` (works for HTTP and HTTPS clients). The legacy
  `https://dav.mypikpak.com` also exists but does not support uploads.
- Treat the username/password like a password: list/create/renew return
  the actual password (the web UI masks it, the API does not) — never
  commit them. Revoke explicitly: the library never auto-revokes, and
  nothing is revoked on logout/close.
- A created/ensured key is also kept on `client.webdav_credentials`. It is
  NOT stored inside `encoded_token`, so existing saved sessions are
  unchanged (backward-compatible with 0.1.11).
- Behaviour is covered by mocked tests (`tests/test_webdav.py`).

## Features

- Login and refresh token
- Offline download task management
- File renaming, favoriting, sharing, and other operations
- WebDAV API key management (create, list, renew, update, revoke)

For more detailed information, please refer to the `test.py` file in the source code.
