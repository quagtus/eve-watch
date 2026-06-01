"""View package for the planner app.

Business logic lives in ``apps.planner.services``. Views here are grouped by
concern (plans CRUD, entry CRUD, EFT-style import, drag-and-drop reorder,
character binding, sidebar group browser) and re-exported so urls.py can use
``from . import views; views.X``.
"""

from .binding import planner_bind_character, planner_unbind_character
from .browser import (
    planner_market_group_children,
    planner_market_groups,
    planner_skill_group_items,
    planner_skill_groups,
)
from .entries import (
    planner_add_item,
    planner_add_skill,
    planner_clear,
    planner_remove_entry,
    planner_remove_selected,
    planner_search,
)
from .import_skills import planner_import_add, planner_import_validate
from .plans import (
    planner,
    planner_delete,
    planner_entries,
    planner_new,
    planner_rename,
)
from .reorder import planner_reorder

__all__ = [
    "planner",
    "planner_add_item",
    "planner_add_skill",
    "planner_bind_character",
    "planner_clear",
    "planner_delete",
    "planner_entries",
    "planner_import_add",
    "planner_import_validate",
    "planner_market_group_children",
    "planner_market_groups",
    "planner_new",
    "planner_remove_entry",
    "planner_remove_selected",
    "planner_rename",
    "planner_reorder",
    "planner_search",
    "planner_skill_group_items",
    "planner_skill_groups",
    "planner_unbind_character",
]
