"""Admin API commands for operator workflows and MCP-facing reuse."""

import json
from typing import Any, Iterable, Sequence

import click

from duo_cli.admin_client import AdminClient, parse_params
from duo_cli.output import render, render_object

LIST_LIMIT = click.IntRange(min=1, max=500)
LOG_LIMIT = click.IntRange(min=1, max=1000)
DAYS_RANGE = click.IntRange(min=1, max=365)


def _output_format(ctx: click.Context) -> str:
    return ctx.obj.get("output", "table")


def _has_value(value: Any) -> bool:
    return value not in (None, "", [], {})


def _pick_columns(rows: Sequence[dict], preferred: Sequence[str]) -> list[str]:
    if not rows:
        return list(preferred)

    selected = [
        column
        for column in preferred
        if any(_has_value(row.get(column)) for row in rows)
    ]
    if selected:
        return selected

    first_row = rows[0]
    return list(first_row.keys())[: min(len(first_row), 8)]


def _emit_list(
    ctx: click.Context,
    raw_data: Any,
    rows: Sequence[dict],
    *,
    preferred_columns: Sequence[str],
    title: str,
) -> None:
    if _output_format(ctx) == "json":
        click.echo(json.dumps(raw_data, default=str))
        return

    if not rows:
        if raw_data:
            click.echo(json.dumps(raw_data, default=str))
            return
        click.echo("No results.")
        return

    columns = _pick_columns(rows, preferred_columns)
    if not columns:
        click.echo(json.dumps(raw_data, default=str))
        return

    render(list(rows), columns, title=title)


def _emit_object(ctx: click.Context, raw_data: dict, *, title: str) -> None:
    render_object(raw_data, output_format=_output_format(ctx), title=title)


def _normalize_path(path: str) -> str:
    return path if path.startswith("/") else f"/{path}"


def _user_rows(users: Iterable[dict]) -> list[dict]:
    return [
        {
            "user_id": user.get("user_id"),
            "username": user.get("username"),
            "realname": user.get("realname"),
            "status": user.get("status"),
            "email": user.get("email"),
        }
        for user in users
    ]


def _group_rows(groups: Iterable[dict]) -> list[dict]:
    return [
        {
            "group_id": group.get("group_id"),
            "name": group.get("name"),
            "status": group.get("status"),
            "desc": group.get("desc"),
        }
        for group in groups
    ]


def _phone_rows(phones: Iterable[dict]) -> list[dict]:
    return [
        {
            "phone_id": phone.get("phone_id"),
            "number": phone.get("number"),
            "name": phone.get("name"),
            "platform": phone.get("platform"),
            "type": phone.get("type"),
        }
        for phone in phones
    ]


def _integration_rows(integrations: Iterable[dict]) -> list[dict]:
    return [
        {
            "integration_key": integration.get("integration_key"),
            "name": integration.get("name"),
            "type": integration.get("type"),
            "active": integration.get("active"),
            "version": integration.get("version"),
        }
        for integration in integrations
    ]


def _policy_rows(policies: Iterable[dict]) -> list[dict]:
    return [
        {
            "policy_key": policy.get("policy_key"),
            "name": policy.get("name"),
            "type": policy.get("type") or policy.get("policy_type"),
            "description": policy.get("description"),
        }
        for policy in policies
    ]


def _authentication_log_rows(response: dict) -> list[dict]:
    rows = []
    for item in response.get("authlogs", []):
        user = item.get("user", {})
        application = item.get("application", {})
        access_device = item.get("access_device", {})
        ip = access_device.get("ip")
        if isinstance(ip, dict):
            ip = ip.get("address")
        rows.append(
            {
                "timestamp": item.get("timestamp"),
                "result": item.get("result"),
                "factor": item.get("factor"),
                "reason": item.get("reason"),
                "user": user.get("name"),
                "application": application.get("name"),
                "ip": ip,
            }
        )
    return rows


def _administrator_log_rows(items: Iterable[dict]) -> list[dict]:
    return [
        {
            "timestamp": item.get("timestamp"),
            "action": item.get("action"),
            "username": item.get("username"),
            "object": item.get("object"),
            "description": item.get("description"),
        }
        for item in items
    ]


def _activity_log_rows(response: dict) -> list[dict]:
    rows = []
    for item in response.get("items", []):
        actor = item.get("actor", {})
        target = item.get("target", {})
        rows.append(
            {
                "ts": item.get("ts"),
                "action": item.get("action"),
                "actor": actor.get("name"),
                "actor_type": actor.get("type"),
                "target": target.get("name"),
                "target_type": target.get("type"),
                "activity_id": item.get("activity_id"),
            }
        )
    return rows


@click.group()
def admin():
    """Read and manage Duo Admin API resources."""
    pass


@admin.command("check")
@click.pass_context
def admin_check(ctx: click.Context):
    """Verify that the Duo Admin API credentials are valid."""
    summary = AdminClient().check()
    _emit_object(ctx, summary, title="Admin API summary")


@admin.command("users")
@click.option("--limit", default=100, show_default=True, type=LIST_LIMIT, help="Maximum users to return.")
@click.option("--offset", default=0, show_default=True, type=click.IntRange(min=0), help="Result offset.")
@click.option("--username", default=None, help="Filter to an exact username match.")
@click.pass_context
def admin_users(ctx: click.Context, limit: int, offset: int, username: str):
    """List Duo users."""
    users = AdminClient().list_users(limit=limit, offset=offset, username=username)
    _emit_list(
        ctx,
        users,
        _user_rows(users),
        preferred_columns=["user_id", "username", "realname", "status", "email"],
        title="Users",
    )


@admin.command("user")
@click.argument("user_id")
@click.pass_context
def admin_user(ctx: click.Context, user_id: str):
    """Get a Duo user by ID."""
    user = AdminClient().get_user(user_id)
    _emit_object(ctx, user, title="User")


@admin.command("groups")
@click.option("--limit", default=100, show_default=True, type=LIST_LIMIT, help="Maximum groups to return.")
@click.option("--offset", default=0, show_default=True, type=click.IntRange(min=0), help="Result offset.")
@click.pass_context
def admin_groups(ctx: click.Context, limit: int, offset: int):
    """List Duo groups."""
    groups = AdminClient().list_groups(limit=limit, offset=offset)
    _emit_list(
        ctx,
        groups,
        _group_rows(groups),
        preferred_columns=["group_id", "name", "status", "desc"],
        title="Groups",
    )


@admin.command("group")
@click.argument("group_id")
@click.pass_context
def admin_group(ctx: click.Context, group_id: str):
    """Get a Duo group by ID."""
    group = AdminClient().get_group(group_id)
    _emit_object(ctx, group, title="Group")


@admin.command("phones")
@click.option("--limit", default=100, show_default=True, type=LIST_LIMIT, help="Maximum phones to return.")
@click.option("--offset", default=0, show_default=True, type=click.IntRange(min=0), help="Result offset.")
@click.pass_context
def admin_phones(ctx: click.Context, limit: int, offset: int):
    """List Duo phones."""
    phones = AdminClient().list_phones(limit=limit, offset=offset)
    _emit_list(
        ctx,
        phones,
        _phone_rows(phones),
        preferred_columns=["phone_id", "number", "name", "platform", "type"],
        title="Phones",
    )


@admin.command("phone")
@click.argument("phone_id")
@click.pass_context
def admin_phone(ctx: click.Context, phone_id: str):
    """Get a Duo phone by ID."""
    phone = AdminClient().get_phone(phone_id)
    _emit_object(ctx, phone, title="Phone")


@admin.command("integrations")
@click.option(
    "--limit",
    default=100,
    show_default=True,
    type=LIST_LIMIT,
    help="Maximum integrations to return.",
)
@click.option("--offset", default=0, show_default=True, type=click.IntRange(min=0), help="Result offset.")
@click.pass_context
def admin_integrations(ctx: click.Context, limit: int, offset: int):
    """List Duo integrations."""
    integrations = AdminClient().list_integrations(limit=limit, offset=offset)
    _emit_list(
        ctx,
        integrations,
        _integration_rows(integrations),
        preferred_columns=["integration_key", "name", "type", "active", "version"],
        title="Integrations",
    )


@admin.command("integration")
@click.argument("integration_key")
@click.pass_context
def admin_integration(ctx: click.Context, integration_key: str):
    """Get a Duo integration by key."""
    integration = AdminClient().get_integration(integration_key)
    _emit_object(ctx, integration, title="Integration")


@admin.command("policies")
@click.option("--limit", default=100, show_default=True, type=LIST_LIMIT, help="Maximum policies to return.")
@click.option("--offset", default=0, show_default=True, type=click.IntRange(min=0), help="Result offset.")
@click.pass_context
def admin_policies(ctx: click.Context, limit: int, offset: int):
    """List Duo policies."""
    policies = AdminClient().list_policies(limit=limit, offset=offset)
    _emit_list(
        ctx,
        policies,
        _policy_rows(policies),
        preferred_columns=["policy_key", "name", "type", "description"],
        title="Policies",
    )


@admin.command("policy")
@click.argument("policy_key")
@click.pass_context
def admin_policy(ctx: click.Context, policy_key: str):
    """Get a Duo policy by key."""
    policy = AdminClient().get_policy(policy_key)
    _emit_object(ctx, policy, title="Policy")


@admin.group("logs")
def admin_logs():
    """Inspect recent Duo Admin API log data."""
    pass


@admin_logs.command("auth")
@click.option("--days", default=7, show_default=True, type=DAYS_RANGE, help="Look back this many days.")
@click.option("--limit", default=20, show_default=True, type=LOG_LIMIT, help="Maximum events to return.")
@click.pass_context
def admin_logs_auth(ctx: click.Context, days: int, limit: int):
    """List recent authentication log events."""
    response = AdminClient().authentication_logs(days=days, limit=limit)
    _emit_list(
        ctx,
        response,
        _authentication_log_rows(response),
        preferred_columns=["timestamp", "result", "factor", "user", "application", "ip", "reason"],
        title="Authentication Log",
    )


@admin_logs.command("administrator")
@click.option("--days", default=7, show_default=True, type=DAYS_RANGE, help="Look back this many days.")
@click.option("--limit", default=20, show_default=True, type=LOG_LIMIT, help="Maximum events to return.")
@click.pass_context
def admin_logs_administrator(ctx: click.Context, days: int, limit: int):
    """List recent administrator log events."""
    response = AdminClient().administrator_logs(days=days, limit=limit)
    _emit_list(
        ctx,
        response,
        _administrator_log_rows(response),
        preferred_columns=["timestamp", "action", "username", "object", "description"],
        title="Administrator Log",
    )


@admin_logs.command("activity")
@click.option("--days", default=7, show_default=True, type=DAYS_RANGE, help="Look back this many days.")
@click.option("--limit", default=20, show_default=True, type=LOG_LIMIT, help="Maximum events to return.")
@click.pass_context
def admin_logs_activity(ctx: click.Context, days: int, limit: int):
    """List recent activity log events."""
    response = AdminClient().activity_logs(days=days, limit=limit)
    _emit_list(
        ctx,
        response,
        _activity_log_rows(response),
        preferred_columns=["ts", "action", "actor", "actor_type", "target", "target_type", "activity_id"],
        title="Activity Log",
    )


@admin.command("raw")
@click.argument("method", type=click.Choice(["GET", "POST", "PUT", "PATCH", "DELETE"], case_sensitive=False))
@click.argument("path")
@click.option("--param", "-p", multiple=True, help="Request parameter as key=value. Repeatable.")
@click.pass_context
def admin_raw(ctx: click.Context, method: str, path: str, param: Sequence[str]):
    """Call an Admin API path directly for long-tail endpoint coverage."""
    try:
        params = parse_params(param)
    except ValueError as exc:
        raise click.BadParameter(str(exc), param_hint="--param") from exc

    response = AdminClient().raw(method, _normalize_path(path), params)
    if _output_format(ctx) != "json" and isinstance(response, list):
        click.echo(json.dumps(response, indent=2, default=str))
        return

    if isinstance(response, dict):
        _emit_object(ctx, response, title=f"{method.upper()} {_normalize_path(path)}")
        return

    rows = response if all(isinstance(item, dict) for item in response) else []
    _emit_list(
        ctx,
        response,
        rows,
        preferred_columns=list(rows[0].keys()) if rows else [],
        title=f"{method.upper()} {_normalize_path(path)}",
    )
