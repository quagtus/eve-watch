"""View package for the characters app.

Submodules are grouped by concern (SSO, account, widgets, skills, wallet,
orders, assets, contracts, fittings, booster). The public view callables are
re-exported here so URL configuration can keep using `from . import views`.
"""

from .account import (
    character_detail,
    character_list,
    character_refresh,
    character_remove,
    character_switch,
    dashboard_alerts,
)
from .assets import character_assets_view
from .booster import booster_clear, booster_start
from .contracts import character_contract_detail, character_contracts_view
from .fittings import (
    character_fitting_create_plan,
    character_fitting_delete,
    character_fitting_detail,
    character_fitting_import,
    character_fittings,
)
from .orders import character_orders
from .skills import character_skills
from .sso import sso_add_character, sso_callback, sso_login, sso_logout
from .wallet import character_wallet_view
from .widgets import (
    character_location,
    character_skill_points,
    character_skill_queue,
    character_wallet,
)

__all__ = [
    "booster_clear",
    "booster_start",
    "character_assets_view",
    "character_contract_detail",
    "character_contracts_view",
    "character_detail",
    "character_fitting_create_plan",
    "character_fitting_delete",
    "character_fitting_detail",
    "character_fitting_import",
    "character_fittings",
    "character_list",
    "character_location",
    "character_orders",
    "character_refresh",
    "character_remove",
    "character_skill_points",
    "character_skill_queue",
    "character_skills",
    "character_switch",
    "character_wallet",
    "character_wallet_view",
    "dashboard_alerts",
    "sso_add_character",
    "sso_callback",
    "sso_login",
    "sso_logout",
]
