"""Full wallet page: balance, journal, date-range filters, chart data."""
import json
import logging
from datetime import datetime, timedelta as td

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from .. import services
from ..helpers import get_character_and_token

logger = logging.getLogger(__name__)


@login_required
def character_wallet_view(request, character_id):
    """Full wallet page with filters, date range, and chart data."""
    character, token = get_character_and_token(request, character_id)

    # Date range defaults: last 30 days
    today = timezone.now().date()
    default_from = (today - td(days=30)).isoformat()
    default_to = today.isoformat()
    filter_from = request.GET.get("from", default_from)
    filter_to = request.GET.get("to", default_to)

    context = {
        "character": character,
        "token_valid": token is not None,
        "balance": None,
        "journal": [],
        "filter_type": request.GET.get("type", ""),
        "filter_query": request.GET.get("q", ""),
        "filter_from": filter_from,
        "filter_to": filter_to,
        "ref_types": [],
        "chart_data_json": "[]",
        "total_income": 0,
        "total_outcome": 0,
    }

    if not token:
        return render(request, "characters/character_wallet.html", context)

    try:
        context["balance"] = services.get_character_wallet_balance(character_id, token)
    except Exception:
        logger.exception("Wallet balance fetch failed for %s", character.character_name)

    try:
        journal = services.get_character_wallet_journal_all(character_id, token)
        if not journal:
            journal = []

        try:
            date_from = datetime.fromisoformat(filter_from).date()
        except (ValueError, TypeError):
            date_from = today - td(days=30)
        try:
            date_to = datetime.fromisoformat(filter_to).date()
        except (ValueError, TypeError):
            date_to = today

        filtered = []
        for e in journal:
            entry_date_str = e.get("date", "")
            if not entry_date_str:
                continue
            try:
                entry_date = parse_datetime(entry_date_str)
                if entry_date:
                    e["_parsed_date"] = entry_date
                    if date_from <= entry_date.date() <= date_to:
                        filtered.append(e)
            except (ValueError, TypeError):
                continue
        journal = filtered

        ref_types = sorted({e.get("ref_type", "") for e in journal if e.get("ref_type")})
        context["ref_types"] = ref_types

        chart_income = {}
        chart_outcome = {}
        total_income = 0
        total_outcome = 0
        for e in journal:
            amount = e.get("amount", 0)
            ref_type = e.get("ref_type", "other")
            if amount > 0:
                chart_income[ref_type] = chart_income.get(ref_type, 0) + amount
                total_income += amount
            elif amount < 0:
                chart_outcome[ref_type] = chart_outcome.get(ref_type, 0) + abs(amount)
                total_outcome += abs(amount)

        chart_data = []
        all_types = set(chart_income.keys()) | set(chart_outcome.keys())
        for rt in sorted(all_types):
            chart_data.append({
                "type": rt,
                "income": round(chart_income.get(rt, 0), 2),
                "outcome": round(chart_outcome.get(rt, 0), 2),
            })
        context["chart_data_json"] = json.dumps(chart_data)
        context["total_income"] = total_income
        context["total_outcome"] = total_outcome

        filter_type = context["filter_type"]
        filter_query = context["filter_query"].lower()

        if filter_type:
            journal = [e for e in journal if e.get("ref_type") == filter_type]
        if filter_query:
            journal = [e for e in journal if
                       filter_query in (e.get("description", "") or "").lower() or filter_query in (e.get("ref_type", "") or "").lower()]

        journal.sort(key=lambda e: e.get("date", ""), reverse=True)
        context["journal"] = journal
    except Exception:
        logger.exception("Wallet journal fetch failed for %s", character.character_name)

    return render(request, "characters/character_wallet.html", context)
