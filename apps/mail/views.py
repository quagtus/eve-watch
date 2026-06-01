"""Views for EVE in-game mail: inbox, read, compose, delete, character search."""

import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.characters.helpers import get_character_and_token
from apps.characters.services import resolve_universe_names
from apps.mail import services

logger = logging.getLogger(__name__)


def _portrait_url(character_id, size=32):
    return f"{settings.EVE_IMAGE_SERVER}/characters/{character_id}/portrait?size={size}"


@login_required
def inbox(request, character_id):
    """Mail inbox — list of mail headers."""
    character, token = get_character_and_token(request, character_id)

    mail_headers = []
    labels_data = {}
    total_unread = 0

    if token:
        try:
            mail_headers = services.get_mail_headers(character_id, token)
        except Exception:
            logger.exception("Mail fetch failed for %s", character.character_name)
            messages.error(request, "Failed to load mail from ESI")

        try:
            labels_info = services.get_mail_labels(character_id, token)
            total_unread = labels_info.get("total_unread_count", 0)
            for label in labels_info.get("labels", []):
                labels_data[label["label_id"]] = label
        except Exception:
            logger.exception("Labels fetch failed for %s", character.character_name)

        # Resolve sender names
        sender_ids = list({m.get("from") for m in mail_headers if m.get("from")})
        name_map = {}
        if sender_ids:
            resolved = resolve_universe_names(sender_ids)
            name_map = {r["id"]: r["name"] for r in resolved}

        for mail in mail_headers:
            mail["from_name"] = name_map.get(mail.get("from"), f"#{mail.get('from', '?')}")
            mail["from_portrait"] = _portrait_url(mail.get("from", 0), 32)

    return render(request, "mail/inbox.html", {
        "character": character,
        "mails": mail_headers,
        "labels": labels_data,
        "total_unread": total_unread,
        "token_valid": token is not None,
    })


@login_required
def mail_detail(request, character_id, mail_id):
    """Read a single mail."""
    character, token = get_character_and_token(request, character_id)

    if not token:
        messages.error(request, "ESI token expired")
        return redirect("mail:inbox", character_id=character_id)

    try:
        mail = services.get_mail_body(character_id, mail_id, token)
    except Exception:
        logger.exception("Mail detail fetch failed for %s mail %s", character.character_name, mail_id)
        messages.error(request, "Failed to load mail")
        return redirect("mail:inbox", character_id=character_id)

    # Resolve sender name
    from_id = mail.get("from", 0)
    from_name = f"#{from_id}"
    if from_id:
        resolved = resolve_universe_names([from_id])
        if resolved:
            from_name = resolved[0]["name"]

    # Resolve recipient names
    recipients = mail.get("recipients", [])
    rcpt_ids = [r["recipient_id"] for r in recipients]
    rcpt_names = {}
    if rcpt_ids:
        resolved = resolve_universe_names(rcpt_ids)
        rcpt_names = {r["id"]: r["name"] for r in resolved}

    for r in recipients:
        r["name"] = rcpt_names.get(r["recipient_id"], f"#{r['recipient_id']}")

    mail["from_name"] = from_name
    mail["from_id"] = from_id
    mail["from_portrait"] = _portrait_url(from_id, 64)
    mail["resolved_recipients"] = recipients

    return render(request, "mail/detail.html", {
        "character": character,
        "mail": mail,
        "mail_id": mail_id,
    })


@login_required
@require_POST
def mail_delete(request, character_id, mail_id):
    """Delete a mail."""
    character, token = get_character_and_token(request, character_id)

    if not token:
        messages.error(request, "ESI token expired")
        return redirect("mail:inbox", character_id=character_id)

    try:
        services.delete_mail(character_id, mail_id, token)
        messages.success(request, "Mail deleted")
    except Exception:
        logger.exception("Mail delete failed for %s mail %s", character.character_name, mail_id)
        messages.error(request, "Failed to delete mail")

    return redirect("mail:inbox", character_id=character_id)


@login_required
def compose(request, character_id):
    """Compose a new mail — GET shows form, POST sends."""
    character, token = get_character_and_token(request, character_id)

    if not token:
        messages.error(request, "ESI token expired")
        return redirect("mail:inbox", character_id=character_id)

    # Pre-fill from query params (used by skill planner "Send" button)
    prefill_subject = request.GET.get("subject", "")
    prefill_body = request.GET.get("body", "")

    if request.method == "POST":
        subject = request.POST.get("subject", "").strip()
        body = request.POST.get("body", "").strip()
        recipient_ids = request.POST.getlist("recipient_ids")
        recipient_names = request.POST.getlist("recipient_names")

        if not subject:
            messages.error(request, "Subject is required")
        elif not body:
            messages.error(request, "Body is required")
        elif not recipient_ids:
            messages.error(request, "At least one recipient is required")
        else:
            recipients = []
            for rid in recipient_ids:
                try:
                    recipients.append({
                        "recipient_id": int(rid),
                        "recipient_type": "character",
                    })
                except (ValueError, TypeError):
                    continue

            if recipients:
                try:
                    services.send_mail(character_id, token, recipients, subject, body)
                    messages.success(request, "Mail sent successfully")
                    return redirect("mail:inbox", character_id=character_id)
                except Exception as e:
                    logger.exception("Mail send failed for %s", character.character_name)
                    error_msg = "Failed to send mail"
                    if hasattr(e, "response") and e.response is not None:
                        try:
                            err_data = e.response.json()
                            error_msg = err_data.get("error", error_msg)
                        except Exception:
                            pass
                    messages.error(request, error_msg)

        # Re-render with form data preserved
        return render(request, "mail/compose.html", {
            "character": character,
            "subject": subject,
            "body": body,
            "recipients": list(zip(recipient_ids, recipient_names)),
        })

    return render(request, "mail/compose.html", {
        "character": character,
        "subject": prefill_subject,
        "body": prefill_body,
        "recipients": [],
    })


@login_required
def search_recipients(request, character_id):
    """HTMX/JSON: search for characters to add as mail recipients."""
    character, token = get_character_and_token(request, character_id)
    query = request.GET.get("q", "").strip()

    if not token or len(query) < 3:
        return JsonResponse({"results": []})

    results = services.search_characters(character_id, token, query)

    # Add portrait URLs
    for r in results:
        r["portrait"] = _portrait_url(r["id"], 32)

    return JsonResponse({"results": results})
