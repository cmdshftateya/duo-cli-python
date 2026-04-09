"""Tests for the AdminClient wrapper."""

from unittest.mock import MagicMock

from duo_cli.admin_client import AdminClient


def test_authentication_logs_passes_string_limit():
    mock_client = MagicMock()
    client = AdminClient(client=mock_client)

    client.authentication_logs(days=3, limit=2)

    kwargs = mock_client.get_authentication_log.call_args.kwargs
    assert kwargs["api_version"] == 2
    assert kwargs["limit"] == "2"
    assert isinstance(kwargs["mintime"], int)
    assert isinstance(kwargs["maxtime"], int)
    assert "sort" not in kwargs


def test_administrator_logs_applies_limit_after_fetch():
    mock_client = MagicMock()
    mock_client.get_administrator_log.return_value = [
        {"action": "one"},
        {"action": "two"},
        {"action": "three"},
    ]
    client = AdminClient(client=mock_client)

    result = client.administrator_logs(days=7, limit=2)

    assert result == [{"action": "one"}, {"action": "two"}]
