import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.views.decorators.http import require_POST

from ..verification import (
    email_verification_token, get_verification, is_email_verified,
    seconds_until_resend_allowed, send_verification_email,
)

logger = logging.getLogger(__name__)


@login_required
def verify_email_sent_view(request):
    """'Check your inbox' page - also where unverified users land when they
    try to create a quiz."""
    if is_email_verified(request.user):
        return redirect("quiz:quiz_create")

    verification = get_verification(request.user)
    return render(request, "registration/verify_email_sent.html", {
        "email": request.user.email,
        "resend_wait": seconds_until_resend_allowed(verification),
    })


@login_required
@require_POST
def resend_verification_view(request):
    if is_email_verified(request.user):
        return redirect("quiz:quiz_create")

    verification = get_verification(request.user)
    wait = seconds_until_resend_allowed(verification)
    if wait:
        messages.info(request, f"Please wait {wait} seconds before requesting another email.")
    else:
        try:
            send_verification_email(request, request.user)
            messages.success(request, f"A new link is on its way to {request.user.email}.")
        except Exception:
            logger.exception("Resending verification email failed for user %s", request.user.pk)
            messages.error(request, "We couldn't send the email just now. Please try again in a minute.")

    return redirect("quiz:verify_email_sent")


def verify_email_view(request, uidb64, token):
    """The link from the email. No login required - people often open it on
    a different device (e.g. their phone) from the one they signed up on."""
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and is_email_verified(user):
        # Checked first: once verified, the token no longer validates,
        # and a second click shouldn't look like an error.
        status = "already"
    elif user is not None and email_verification_token.check_token(user, token):
        verification = get_verification(user)
        verification.verified_at = timezone.now()
        verification.save(update_fields=["verified_at", "updated_at"])
        status = "verified"
    else:
        status = "invalid"

    return render(request, "registration/verify_email_result.html", {"status": status})