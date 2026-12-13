"""Mocked tests for the PikPakApi WebDAV API-key management methods.

Contract: TASKS.md "FINAL implementation contract (locked 2026-12-13
after R2b)" in this project.  All traffic goes through an in-memory
``httpx.MockTransport`` handler -- no network, no real credentials
(fake username/password/token strings only).

Runs with the stdlib test runner (``python -m unittest discover -s
tests -v``) and is also pytest-compatible.  Python >= 3.8 syntax only.
"""

import copy
import json
import unittest

import httpx

from pikpakapi import PikPakApi
from pikpakapi.PikpakException import PikpakException

FAKE_CAPTCHA_TOKEN = "fake-captcha-token"
RENEWED_PASSWORD = "renewed-fake-pass"
DAV_HOST = "api-dav.mypikpak.com"


def _fake_app(app_id, application_name, username, password, **overrides):
    """One application object in the captured wire shape."""
    app = {
        "id": app_id,
        "user_id": "fake-user-id",
        "application_name": application_name,
        "username": username,
        "password": password,
        "max_entries_in_response": 10000,
        "optimized_for_media_play": 1,
        "read_only": 0,
        "enable": 1,
        "created_at": "2026-12-13T17:20:55+08:00",
        "updated_at": "2026-12-13T17:20:55+08:00",
        "last_active_at": "2026-12-13T17:20:55+08:00",
        "last_active_ip": "",
    }
    app.update(overrides)
    return app


APP1 = _fake_app(237774, "Client-1", "fakeuser1", "fakepass1")
APP2 = _fake_app(237775, "Client-2", "fakeuser2", "fakepass2")


def _created_app(application_name):
    """Application object the fake server returns for a create call."""
    return _fake_app(237776, application_name, "fakeuser3", "fakepass3")


def _parse_json_body(request):
    content = request.content
    if not content:
        return None
    try:
        return json.loads(content.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None


class FakePikPakTransport:
    """Sync MockTransport handler routing the shield + WebDAV endpoints.

    Records every captcha request (for ``action`` assertions) and every
    api-dav request (method/path/JSON body/headers) for assertions.
    """

    def __init__(
        self,
        applications=None,
        shield_token=True,
        renew_mode="application",
        update_mode="application",
        list_response=None,
    ):
        if applications is None:
            applications = [APP1, APP2]
        self.applications = copy.deepcopy(applications)
        self.shield_token = shield_token
        self.renew_mode = renew_mode
        self.update_mode = update_mode
        self.list_response = list_response
        self.captcha_requests = []
        self.dav_requests = []

    # -- recording / lookup helpers for assertions --------------------
    def captcha_actions(self):
        return [record["action"] for record in self.captcha_requests]

    def dav(self, method=None, path=None):
        records = self.dav_requests
        if method is not None:
            records = [r for r in records if r["method"] == method]
        if path is not None:
            records = [r for r in records if r["path"] == path]
        return records

    def _find_application(self, username):
        for app in self.applications:
            if app.get("username") == username:
                return copy.deepcopy(app)
        return None

    # -- the MockTransport handler ------------------------------------
    def handler(self, request):
        method = request.method
        path = request.url.path
        body = _parse_json_body(request)

        if path == "/v1/shield/captcha/init":
            self.captcha_requests.append(
                {
                    "method": method,
                    "path": path,
                    "json": body,
                    "action": (body or {}).get("action"),
                    "headers": dict(request.headers),
                }
            )
            if not self.shield_token:
                return httpx.Response(200, json={})
            return httpx.Response(200, json={"captcha_token": FAKE_CAPTCHA_TOKEN})

        if request.url.host != DAV_HOST:
            return httpx.Response(
                404,
                json={
                    "error": "unexpected_route",
                    "error_description": "unexpected route in test handler: "
                    + method
                    + " "
                    + str(request.url),
                },
            )

        self.dav_requests.append(
            {
                "method": method,
                "path": path,
                "url": str(request.url),
                "json": body,
                "headers": dict(request.headers),
            }
        )

        if method == "GET" and path == "/webdav/v1/applications":
            if self.list_response is not None:
                return httpx.Response(200, json=copy.deepcopy(self.list_response))
            return httpx.Response(
                200,
                json={
                    "is_premium": True,
                    "webdav_enable": True,
                    "applications": copy.deepcopy(self.applications),
                },
            )

        if method == "POST" and path == "/webdav/v1/application":
            name = (body or {}).get("application_name")
            return httpx.Response(200, json=_created_app(name))

        if method == "DELETE" and path == "/webdav/v1/application":
            return httpx.Response(200, json={"success": True})

        if method == "PATCH" and path == "/webdav/v1/application":
            if self.update_mode == "raw":
                return httpx.Response(200, json={"success": True})
            app = self._find_application((body or {}).get("username"))
            if app is None:
                app = _fake_app(
                    237776,
                    "Client-1",
                    (body or {}).get("username"),
                    (body or {}).get("password"),
                )
            modify_props = (body or {}).get("modify_props") or {}
            for key, value in modify_props.items():
                app[key] = value
            return httpx.Response(200, json=app)

        if method == "POST" and path == "/webdav/v1/toggle-enable":
            return httpx.Response(200, json={"success": True})

        if method == "POST" and path == "/webdav/v1/renew-password":
            if self.renew_mode == "raw":
                return httpx.Response(200, json={"success": True})
            app = self._find_application((body or {}).get("username"))
            if app is None:
                app = _fake_app(
                    237776,
                    "Client-1",
                    (body or {}).get("username"),
                    RENEWED_PASSWORD,
                )
            else:
                app["password"] = RENEWED_PASSWORD
            return httpx.Response(200, json=app)

        return httpx.Response(
            404,
            json={
                "error": "unexpected_route",
                "error_description": "unexpected WebDAV route in test handler: "
                + method
                + " "
                + path,
            },
        )


class WebDavTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self._clients = []

    async def asyncTearDown(self):
        for client in self._clients:
            await client.httpx_client.aclose()
        self._clients = []

    # -- harness -------------------------------------------------------
    def _make_client(self, transport):
        client = PikPakApi(
            username="fake@example.com",
            password="fake-password",
            httpx_client_args={
                "transport": httpx.MockTransport(transport.handler),
                "timeout": 5,
            },
            # Avoid real retry sleeps if a regression ever triggers the
            # retry path; the success paths never sleep either way.
            request_initial_backoff=0,
        )
        client.access_token = "fake-access"
        client.refresh_token = "fake-refresh"
        client.user_id = "fake-user"
        self._clients.append(client)
        return client

    def _normalized_preset(self, app):
        """A normalized-looking credentials dict for self.webdav_credentials."""
        preset = copy.deepcopy(app)
        preset["url"] = "https://dav.pikpak.ai"
        preset["name"] = app.get("application_name")
        preset["key_id"] = app.get("id")
        preset["raw"] = copy.deepcopy(app)
        return preset

    # -- assertion helpers ---------------------------------------------
    def assertNormalized(self, result, app):
        self.assertEqual(result["url"], "https://dav.pikpak.ai")
        self.assertEqual(result["name"], app.get("application_name"))
        self.assertEqual(result["application_name"], app.get("application_name"))
        self.assertEqual(result["key_id"], app.get("id"))
        self.assertEqual(result["username"], app.get("username"))
        self.assertEqual(result["password"], app.get("password"))
        self.assertEqual(result["raw"], app)
        self.assertNotIn("url", result["raw"])

    def assertSingleDavRequest(self, transport, method, path):
        records = transport.dav(method, path)
        self.assertEqual(
            len(records),
            1,
            "expected exactly one %s %s dav request, got %r"
            % (method, path, transport.dav_requests),
        )
        return records[0]

    # -- 1. list ---------------------------------------------------------
    async def test_list_webdav_keys_normalizes_and_sends_captcha_and_auth(self):
        transport = FakePikPakTransport()
        client = self._make_client(transport)

        result = await client.list_webdav_keys()

        self.assertEqual(len(result), 2)
        self.assertNormalized(result[0], APP1)
        self.assertNormalized(result[1], APP2)
        self.assertEqual(
            transport.captcha_actions(), ["GET:/webdav/v1/applications"]
        )
        request = self.assertSingleDavRequest(
            transport, "GET", "/webdav/v1/applications"
        )
        self.assertEqual(
            request["url"],
            "https://api-dav.mypikpak.com/webdav/v1/applications",
        )
        self.assertEqual(
            request["headers"].get("x-captcha-token"), FAKE_CAPTCHA_TOKEN
        )
        self.assertEqual(
            request["headers"].get("authorization"), "Bearer fake-access"
        )
        # Locked class constants from the FINAL contract.
        self.assertEqual(PikPakApi.PIKPAK_DAV_HOST, "api-dav.mypikpak.com")
        self.assertEqual(PikPakApi.WEBDAV_SERVER_URL, "https://dav.pikpak.ai")

    async def test_list_webdav_keys_missing_applications_key_returns_empty(self):
        transport = FakePikPakTransport(
            list_response={"is_premium": True, "webdav_enable": True}
        )
        client = self._make_client(transport)

        result = await client.list_webdav_keys()

        self.assertEqual(result, [])

    # -- 2/3. create -------------------------------------------------------
    async def test_create_webdav_key_with_name(self):
        transport = FakePikPakTransport()
        client = self._make_client(transport)

        result = await client.create_webdav_key(name="Client-9")

        self.assertNormalized(result, _created_app("Client-9"))
        self.assertEqual(transport.captcha_actions(), ["POST:/webdav/v1/application"])
        request = self.assertSingleDavRequest(
            transport, "POST", "/webdav/v1/application"
        )
        self.assertEqual(request["json"], {"application_name": "Client-9"})
        self.assertEqual(
            request["headers"].get("x-captcha-token"), FAKE_CAPTCHA_TOKEN
        )
        self.assertEqual(
            request["headers"].get("authorization"), "Bearer fake-access"
        )
        self.assertEqual(transport.dav("GET"), [])
        self.assertEqual(client.webdav_credentials, result)

    async def test_create_webdav_key_auto_name_lists_first(self):
        transport = FakePikPakTransport()  # two existing applications
        client = self._make_client(transport)

        result = await client.create_webdav_key()

        self.assertEqual(
            transport.captcha_actions(),
            ["GET:/webdav/v1/applications", "POST:/webdav/v1/application"],
        )
        self.assertEqual(
            [r["method"] for r in transport.dav_requests], ["GET", "POST"]
        )
        request = self.assertSingleDavRequest(
            transport, "POST", "/webdav/v1/application"
        )
        self.assertEqual(request["json"], {"application_name": "Client-3"})
        self.assertNormalized(result, _created_app("Client-3"))
        self.assertEqual(client.webdav_credentials, result)

    # -- 4. revoke ---------------------------------------------------------
    async def test_revoke_webdav_key_clears_matching_credentials(self):
        transport = FakePikPakTransport()
        client = self._make_client(transport)
        preset_app = _fake_app(237774, "Client-1", "fakeuser", "fakepass")
        client.webdav_credentials = self._normalized_preset(preset_app)

        result = await client.revoke_webdav_key("fakeuser", "fakepass")

        self.assertEqual(result, {"success": True})
        self.assertEqual(
            transport.captcha_actions(), ["DELETE:/webdav/v1/application"]
        )
        request = self.assertSingleDavRequest(
            transport, "DELETE", "/webdav/v1/application"
        )
        self.assertEqual(
            request["json"], {"username": "fakeuser", "password": "fakepass"}
        )
        self.assertIsNone(client.webdav_credentials)

    # -- 5. ensure (each branch gets a fresh client/transport) -------------
    async def test_ensure_webdav_key_returns_existing_by_name_without_post(self):
        existing = _fake_app(237774, "Client-3", "fakeuser", "fakepass")
        transport = FakePikPakTransport(applications=[existing])
        client = self._make_client(transport)

        result = await client.ensure_webdav_key(name="Client-3")

        self.assertNormalized(result, existing)
        self.assertEqual(
            transport.captcha_actions(), ["GET:/webdav/v1/applications"]
        )
        self.assertEqual(len(transport.dav("GET", "/webdav/v1/applications")), 1)
        self.assertEqual(transport.dav("POST"), [])
        self.assertEqual(client.webdav_credentials, result)

    async def test_ensure_webdav_key_creates_missing_name(self):
        transport = FakePikPakTransport()
        client = self._make_client(transport)

        result = await client.ensure_webdav_key(name="Missing")

        self.assertNormalized(result, _created_app("Missing"))
        self.assertEqual(len(transport.dav("GET", "/webdav/v1/applications")), 1)
        request = self.assertSingleDavRequest(
            transport, "POST", "/webdav/v1/application"
        )
        self.assertEqual(request["json"], {"application_name": "Missing"})
        self.assertEqual(client.webdav_credentials, result)

    async def test_ensure_webdav_key_no_name_returns_first_existing(self):
        transport = FakePikPakTransport()
        client = self._make_client(transport)

        result = await client.ensure_webdav_key()

        self.assertNormalized(result, APP1)
        self.assertEqual(len(transport.dav("GET", "/webdav/v1/applications")), 1)
        self.assertEqual(transport.dav("POST"), [])
        self.assertEqual(client.webdav_credentials, result)

    async def test_ensure_webdav_key_no_name_empty_list_creates_client_1(self):
        transport = FakePikPakTransport(applications=[])
        client = self._make_client(transport)

        result = await client.ensure_webdav_key()

        request = self.assertSingleDavRequest(
            transport, "POST", "/webdav/v1/application"
        )
        self.assertEqual(request["json"], {"application_name": "Client-1"})
        self.assertNormalized(result, _created_app("Client-1"))
        self.assertEqual(client.webdav_credentials, result)

    # -- 6. toggle ---------------------------------------------------------
    async def test_toggle_webdav_enable_true(self):
        transport = FakePikPakTransport()
        client = self._make_client(transport)

        result = await client.toggle_webdav_enable(True)

        self.assertEqual(result, {"success": True})
        self.assertEqual(
            transport.captcha_actions(), ["POST:/webdav/v1/toggle-enable"]
        )
        request = self.assertSingleDavRequest(
            transport, "POST", "/webdav/v1/toggle-enable"
        )
        self.assertEqual(request["json"], {"enable": True})
        self.assertIs(request["json"]["enable"], True)

    async def test_toggle_webdav_enable_false(self):
        transport = FakePikPakTransport()
        client = self._make_client(transport)

        result = await client.toggle_webdav_enable(False)

        self.assertEqual(result, {"success": True})
        request = self.assertSingleDavRequest(
            transport, "POST", "/webdav/v1/toggle-enable"
        )
        self.assertEqual(request["json"], {"enable": False})
        self.assertIs(request["json"]["enable"], False)

    # -- 7. renew password ---------------------------------------------------
    async def test_renew_webdav_key_password_normalizes_and_updates_credentials(self):
        transport = FakePikPakTransport()
        client = self._make_client(transport)
        client.webdav_credentials = self._normalized_preset(APP1)

        result = await client.renew_webdav_key_password(
            "fakeuser1", "fakepass1"
        )

        self.assertEqual(
            transport.captcha_actions(), ["POST:/webdav/v1/renew-password"]
        )
        request = self.assertSingleDavRequest(
            transport, "POST", "/webdav/v1/renew-password"
        )
        self.assertEqual(
            request["json"],
            {"username": "fakeuser1", "password": "fakepass1"},
        )
        expected_app = copy.deepcopy(APP1)
        expected_app["password"] = RENEWED_PASSWORD
        self.assertNormalized(result, expected_app)
        self.assertIsNotNone(client.webdav_credentials)
        self.assertEqual(client.webdav_credentials["username"], "fakeuser1")
        self.assertEqual(client.webdav_credentials["password"], RENEWED_PASSWORD)
        self.assertEqual(client.webdav_credentials, result)

    async def test_renew_webdav_key_password_raw_result_returned_as_is(self):
        transport = FakePikPakTransport(renew_mode="raw")
        client = self._make_client(transport)
        preset = self._normalized_preset(APP1)
        client.webdav_credentials = copy.deepcopy(preset)

        result = await client.renew_webdav_key_password(
            "fakeuser1", "fakepass1"
        )

        self.assertEqual(result, {"success": True})
        self.assertNotIn("url", result)
        self.assertEqual(client.webdav_credentials, preset)

    # -- 8. update -----------------------------------------------------------
    async def test_update_webdav_key_patches_only_provided_fields(self):
        transport = FakePikPakTransport()
        client = self._make_client(transport)

        result = await client.update_webdav_key(
            "fakeuser1",
            "fakepass1",
            read_only=1,
            max_entries_in_response=500,
        )

        self.assertEqual(
            transport.captcha_actions(), ["PATCH:/webdav/v1/application"]
        )
        request = self.assertSingleDavRequest(
            transport, "PATCH", "/webdav/v1/application"
        )
        self.assertEqual(
            request["json"],
            {
                "username": "fakeuser1",
                "password": "fakepass1",
                "modify_props": {
                    "read_only": 1,
                    "max_entries_in_response": 500,
                },
            },
        )
        expected_app = copy.deepcopy(APP1)
        expected_app["read_only"] = 1
        expected_app["max_entries_in_response"] = 500
        self.assertNormalized(result, expected_app)

    async def test_update_webdav_key_all_none_raises_without_any_request(self):
        transport = FakePikPakTransport()
        client = self._make_client(transport)

        with self.assertRaises(PikpakException):
            await client.update_webdav_key("fakeuser1", "fakepass1")

        self.assertEqual(transport.dav_requests, [])
        # Contract: the all-None guard fires "before any request", so the
        # shield/captcha endpoint must not be called either.
        self.assertEqual(transport.captcha_requests, [])

    async def test_update_webdav_key_bool_flags_and_rename(self):
        transport = FakePikPakTransport()
        client = self._make_client(transport)

        result = await client.update_webdav_key(
            "fakeuser1",
            "fakepass1",
            application_name="Client-Renamed",
            optimized_for_media_play=True,
            read_only=False,
        )

        request = self.assertSingleDavRequest(
            transport, "PATCH", "/webdav/v1/application"
        )
        modify_props = request["json"]["modify_props"]
        self.assertEqual(
            modify_props,
            {
                "application_name": "Client-Renamed",
                "optimized_for_media_play": 1,
                "read_only": 0,
            },
        )
        # Booleans must be normalized to int on the wire (1/0), not sent
        # as JSON true/false -- note True == 1 in Python, so check types.
        self.assertIs(type(modify_props["optimized_for_media_play"]), int)
        self.assertIs(type(modify_props["read_only"]), int)
        expected_app = copy.deepcopy(APP1)
        expected_app["application_name"] = "Client-Renamed"
        expected_app["optimized_for_media_play"] = 1
        expected_app["read_only"] = 0
        self.assertNormalized(result, expected_app)

    async def test_update_webdav_key_raw_result_returned_as_is(self):
        transport = FakePikPakTransport(update_mode="raw")
        client = self._make_client(transport)
        preset = self._normalized_preset(APP1)
        client.webdav_credentials = copy.deepcopy(preset)

        result = await client.update_webdav_key(
            "fakeuser1", "fakepass1", read_only=1
        )

        self.assertEqual(result, {"success": True})
        self.assertNotIn("url", result)
        self.assertEqual(client.webdav_credentials, preset)

    # -- 9/10. captcha token plumbing -----------------------------------------
    async def test_captcha_token_cleared_after_successful_list(self):
        transport = FakePikPakTransport()
        client = self._make_client(transport)

        result = await client.list_webdav_keys()

        self.assertEqual(len(result), 2)
        self.assertIsNone(client.captcha_token)

    async def test_captcha_failure_raises_and_makes_no_dav_request(self):
        transport = FakePikPakTransport(shield_token=False)
        client = self._make_client(transport)

        with self.assertRaises(PikpakException) as context:
            await client.list_webdav_keys()

        self.assertIn("captcha_token get failed", str(context.exception))
        self.assertEqual(transport.dav_requests, [])
        self.assertEqual(
            transport.captcha_actions(), ["GET:/webdav/v1/applications"]
        )
        self.assertIsNone(client.captcha_token)

    # -- 11. no regression: token round-trip / to_dict -------------------------
    async def test_encode_decode_token_round_trip(self):
        transport = FakePikPakTransport()
        client = self._make_client(transport)

        client.encode_token()
        encoded = client.encoded_token
        self.assertTrue(encoded)

        restored = PikPakApi(
            encoded_token=encoded,
            httpx_client_args={
                "transport": httpx.MockTransport(transport.handler),
                "timeout": 5,
            },
            request_initial_backoff=0,
        )
        self._clients.append(restored)

        self.assertEqual(restored.access_token, "fake-access")
        self.assertEqual(restored.refresh_token, "fake-refresh")
        # Additive WebDAV state defaults to None and is present on a
        # freshly constructed client (not part of encoded_token).
        self.assertIsNone(restored.webdav_credentials)

    async def test_to_dict_contains_username_and_encoded_token(self):
        transport = FakePikPakTransport()
        client = self._make_client(transport)
        client.encode_token()

        data = client.to_dict()

        self.assertIn("username", data)
        self.assertEqual(data["username"], "fake@example.com")
        self.assertIn("encoded_token", data)
        self.assertEqual(data["encoded_token"], client.encoded_token)
        self.assertIn("webdav_credentials", data)
        self.assertIsNone(data["webdav_credentials"])
        self.assertIsNone(client.webdav_credentials)


if __name__ == "__main__":
    unittest.main()
