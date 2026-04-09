"""Admin API wrapper used by the CLI."""

from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Sequence, Union

import duo_client

from duo_cli.config import get_client_kwargs

# Interactive CLI defaults chosen to keep output readable.
DEFAULT_LIST_LIMIT = 100
DEFAULT_LOG_LIMIT = 20


def _time_window(days: int, *, milliseconds: bool) -> tuple[int, int]:
    now = datetime.now(tz=timezone.utc)
    start = now - timedelta(days=days)

    if milliseconds:
        return int(start.timestamp() * 1000), int(now.timestamp() * 1000)
    return int(start.timestamp()), int(now.timestamp())


class AdminClient:
    """Small adapter around ``duo_client.Admin`` for CLI-oriented defaults."""

    def __init__(self, client: Optional[duo_client.Admin] = None):
        self._client = client or duo_client.Admin(**get_client_kwargs("admin"))

    def check(self) -> dict:
        return self._client.get_info_summary()

    def list_users(
        self,
        *,
        limit: int = DEFAULT_LIST_LIMIT,
        offset: int = 0,
        username: Optional[str] = None,
    ) -> list[dict]:
        if username:
            return self._client.get_users_by_name(username)
        return self._client.get_users(limit=limit, offset=offset)

    def get_user(self, user_id: str) -> dict:
        return self._client.get_user_by_id(user_id)

    def list_groups(self, *, limit: int = DEFAULT_LIST_LIMIT, offset: int = 0) -> list[dict]:
        return self._client.get_groups(limit=limit, offset=offset)

    def get_group(self, group_id: str) -> dict:
        return self._client.get_group(group_id, api_version=2)

    def list_phones(self, *, limit: int = DEFAULT_LIST_LIMIT, offset: int = 0) -> list[dict]:
        return self._client.get_phones(limit=limit, offset=offset)

    def get_phone(self, phone_id: str) -> dict:
        return self._client.get_phone_by_id(phone_id)

    def list_integrations(
        self,
        *,
        limit: int = DEFAULT_LIST_LIMIT,
        offset: int = 0,
    ) -> list[dict]:
        return self._client.get_integrations(limit=limit, offset=offset)

    def get_integration(self, integration_key: str) -> dict:
        return self._client.get_integration(integration_key)

    def list_policies(
        self,
        *,
        limit: int = DEFAULT_LIST_LIMIT,
        offset: int = 0,
    ) -> list[dict]:
        return self._client.get_policies_v2(limit=limit, offset=offset)

    def get_policy(self, policy_key: str) -> dict:
        return self._client.get_policy_v2(policy_key)

    def authentication_logs(
        self,
        *,
        days: int = 7,
        limit: int = DEFAULT_LOG_LIMIT,
    ) -> dict:
        mintime, maxtime = _time_window(days, milliseconds=True)
        return self._client.get_authentication_log(
            api_version=2,
            mintime=mintime,
            maxtime=maxtime,
            limit=str(limit),
        )

    def administrator_logs(
        self,
        *,
        days: int = 7,
        limit: int = DEFAULT_LOG_LIMIT,
    ) -> list[dict]:
        mintime, _ = _time_window(days, milliseconds=False)
        return self._client.get_administrator_log(mintime=mintime)[:limit]

    def activity_logs(
        self,
        *,
        days: int = 7,
        limit: int = DEFAULT_LOG_LIMIT,
    ) -> dict:
        mintime, maxtime = _time_window(days, milliseconds=True)
        return self._client.get_activity_logs(
            mintime=mintime,
            maxtime=maxtime,
            limit=limit,
            sort="DESC",
        )

    def raw(self, method: str, path: str, params: Dict[str, str]) -> Union[dict, List[dict]]:
        return self._client.json_api_call(method.upper(), path, params)


def parse_params(items: Sequence[str]) -> Dict[str, str]:
    """Convert repeated ``key=value`` CLI parameters into a dict."""
    params: Dict[str, str] = {}
    for item in items:
        if "=" not in item:
            raise ValueError(f"parameter must be key=value, got: {item}")
        key, value = item.split("=", 1)
        params[key] = value
    return params
