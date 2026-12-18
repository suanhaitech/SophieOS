"""回归核验显式用户授权范围及钥匙串凭据刷新；不访问真实凭据或网络。"""

import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit


ROOT = Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


oauth = load("test_feishu_oauth", "feishu-oauth.py")
api = load("test_feishu_api", "feishu-api.py")


class FeishuAuthTests(unittest.TestCase):
    def test_requested_scope_reaches_consent_url_with_matching_state(self):
        with patch.object(oauth, "app_config", return_value=("app-test", "fake-secret")), \
                patch.object(oauth, "save_state") as save:
            url = oauth.authorization_url(oauth.DEFAULT_CALLBACK, " wiki:wiki:readonly  docx:document:readonly ")
        query = parse_qs(urlsplit(url).query)
        self.assertEqual(query["scope"], ["wiki:wiki:readonly docx:document:readonly"])
        self.assertEqual(query["redirect_uri"], [oauth.DEFAULT_CALLBACK])
        self.assertEqual(query["state"], [save.call_args.args[0]["oauth_state"]])
        self.assertNotIn("fake-secret", url)

    def test_basic_login_does_not_request_unselected_business_scopes(self):
        with patch.object(oauth, "app_config", return_value=("app-test", "fake-secret")), \
                patch.object(oauth, "save_state"):
            url = oauth.authorization_url(oauth.DEFAULT_CALLBACK)
        self.assertNotIn("scope", parse_qs(urlsplit(url).query))

    def test_cli_passes_scope_to_both_login_entry_points(self):
        for command in ("authorize", "login"):
            with self.subTest(command=command), \
                    patch("sys.argv", ["feishu-oauth.py", command, "--scope", "wiki:wiki:readonly"]), \
                    patch.object(oauth, command) as action:
                self.assertEqual(oauth.main(), 0)
                action.assert_called_once_with(oauth.DEFAULT_CALLBACK, "wiki:wiki:readonly")

    def test_refresh_uses_same_credential_provider_as_login(self):
        current = {"refresh_token": "fake-refresh", "callback_url": oauth.DEFAULT_CALLBACK}
        with patch.object(api.OAUTH, "app_config", return_value=("app-test", "fake-secret")) as config, \
                patch.object(api.OAUTH, "require_env", side_effect=AssertionError("environment-only lookup")), \
                patch.object(api.OAUTH, "post_json", side_effect=[
                    {"app_access_token": "fake-app-token"},
                    {"access_token": "fake-user-token", "refresh_token": "fake-renewed", "expires_in": 7200},
                ]) as post, patch.object(api.OAUTH, "save_state") as save:
            renewed = api.refresh(current)
        config.assert_called_once_with()
        self.assertEqual(post.call_args_list[0].args[1], {"app_id": "app-test", "app_secret": "fake-secret"})
        self.assertEqual(renewed["callback_url"], oauth.DEFAULT_CALLBACK)
        self.assertEqual(renewed["expires_at"], renewed["saved_at"] + 7200)
        save.assert_called_once_with(renewed)


if __name__ == "__main__":
    unittest.main()
