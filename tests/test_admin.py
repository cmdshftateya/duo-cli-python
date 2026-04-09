"""Tests for Admin API CLI commands."""

import json
import os
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from duo_cli.main import cli


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture(autouse=True)
def _isolate_config(tmp_path, monkeypatch):
    monkeypatch.setenv("DUO_CLI_CONFIG", str(tmp_path / "config.json"))
    for key in list(os.environ):
        if key.startswith("DUO_") and key != "DUO_CLI_CONFIG":
            monkeypatch.delenv(key, raising=False)


class TestAdminConfigure:
    def test_configure_admin_noninteractive(self, runner):
        result = runner.invoke(
            cli,
            [
                "configure",
                "--api",
                "admin",
                "--ikey",
                "DIADMIN123456789012",
                "--skey",
                "testsecret",
                "--host",
                "api-test.duosecurity.com",
            ],
        )
        assert result.exit_code == 0
        assert "Admin API configuration saved" in result.output


class TestAdminCommands:
    @patch("duo_cli.commands.admin.AdminClient")
    def test_admin_check(self, mock_client_cls, runner):
        mock_client = MagicMock()
        mock_client.check.return_value = {"users": 42, "phones": 9}
        mock_client_cls.return_value = mock_client

        result = runner.invoke(cli, ["admin", "check"])
        assert result.exit_code == 0
        assert "users" in result.output
        assert "42" in result.output

    @patch("duo_cli.commands.admin.AdminClient")
    def test_admin_users_json(self, mock_client_cls, runner):
        mock_client = MagicMock()
        mock_client.list_users.return_value = [
            {
                "user_id": "DU123",
                "username": "alice",
                "realname": "Alice Example",
                "status": "active",
                "email": "alice@example.com",
            }
        ]
        mock_client_cls.return_value = mock_client

        result = runner.invoke(cli, ["-o", "json", "admin", "users", "--username", "alice"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data[0]["username"] == "alice"
        mock_client.list_users.assert_called_once_with(limit=100, offset=0, username="alice")

    @patch("duo_cli.commands.admin.AdminClient")
    def test_admin_integrations_table(self, mock_client_cls, runner):
        mock_client = MagicMock()
        mock_client.list_integrations.return_value = [
            {
                "integration_key": "DIKEY123",
                "name": "VPN",
                "type": "websdk",
                "active": True,
            }
        ]
        mock_client_cls.return_value = mock_client

        result = runner.invoke(cli, ["admin", "integrations"])
        assert result.exit_code == 0
        assert "DIKEY123" in result.output
        assert "VPN" in result.output

    @patch("duo_cli.commands.admin.AdminClient")
    def test_admin_logs_auth_json(self, mock_client_cls, runner):
        mock_client = MagicMock()
        mock_client.authentication_logs.return_value = {
            "authlogs": [
                {
                    "timestamp": 1700000000000,
                    "result": "SUCCESS",
                    "factor": "duo_push",
                    "reason": "user approved",
                    "user": {"name": "alice"},
                    "application": {"name": "VPN"},
                    "access_device": {"ip": "10.0.0.1"},
                }
            ],
            "metadata": {"total_objects": 1},
        }
        mock_client_cls.return_value = mock_client

        result = runner.invoke(cli, ["-o", "json", "admin", "logs", "auth", "--days", "3"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["authlogs"][0]["user"]["name"] == "alice"
        mock_client.authentication_logs.assert_called_once_with(days=3, limit=20)

    @patch("duo_cli.commands.admin.AdminClient")
    def test_admin_raw_normalizes_path(self, mock_client_cls, runner):
        mock_client = MagicMock()
        mock_client.raw.return_value = [{"user_id": "DU123", "username": "alice"}]
        mock_client_cls.return_value = mock_client

        result = runner.invoke(
            cli,
            ["admin", "raw", "GET", "admin/v1/users", "-p", "limit=1"],
        )
        assert result.exit_code == 0
        mock_client.raw.assert_called_once_with("GET", "/admin/v1/users", {"limit": "1"})

    @patch("duo_cli.commands.admin.AdminClient")
    def test_admin_raw_rejects_bad_param(self, mock_client_cls, runner):
        result = runner.invoke(cli, ["admin", "raw", "GET", "/admin/v1/users", "-p", "badparam"])
        assert result.exit_code != 0
        assert "parameter must be key=value" in result.output
