"""Core views package: dashboard, character groups, and HTMX widgets."""
from .dashboard import dashboard
from .groups import (
    assign_character,
    create_group,
    delete_group,
    rename_group,
    reorder_character,
    reorder_group,
    unassign_character,
)
from .widgets import clear_cache, dashboard_summary, server_status

__all__ = [
    "dashboard",
    "create_group",
    "rename_group",
    "delete_group",
    "assign_character",
    "unassign_character",
    "reorder_group",
    "reorder_character",
    "dashboard_summary",
    "server_status",
    "clear_cache",
]
