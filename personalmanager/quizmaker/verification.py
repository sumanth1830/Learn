"""
Email verification: signed, expiring links built on Django's password-reset
token machinery. Nothing is stored except EmailVerification.verified_at /
last_sent_at - the token itself is computed, not saved.
"""
from django.conf import settings
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .models import EmailVerification

RESEND_COOLDOWN_SECONDS = 60


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    """Same signing + expiry as password reset (PASSWORD_RESET_TIMEOUT,
    3 days by default), but a separate salt so a reset token can never be
    used as a verification token or vice versa. Including verified_at in
    the hash means a link stops working once it has been used."""
    key_salt = "quizmaker.verification.EmailVerificationTokenGenerator"

    def _make_hash_value(self, user, timestamp):
        verification = EmailVerification.objects.filter(user=user).first()
        verified_at = verification.verified_at if verification else None
        return f"{user.pk}{timestamp}{user.email}{verified_at}"


email_verification_token = EmailVerificationTokenGenerator()


def get_verification(user):
    verification, _ = EmailVerification.objects.get_or_create(user=user)
    return verification


def is_email_verified(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        # Superusers created via createsuperuser never go through signup
        return True
    return get_verification(user).is_verified


def seconds_until_resend_allowed(verification):
    if not verification.last_sent_at:
        return 0
    elapsed = (timezone.now() - verification.last_sent_at).total_seconds()
    return max(0, int(RESEND_COOLDOWN_SECONDS - elapsed))


def send_verification_email(request, user):
    """Sends the email and records last_sent_at. Raises on failure -
    callers decide whether that should block the user."""
    verification = get_verification(user)

    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = email_verification_token.make_token(user)
    verify_url = request.build_absolute_uri(
        reverse("quiz:verify_email", kwargs={"uidb64": uid, "token": token})
    )

    context = {"user": user, "verify_url": verify_url}
    message = EmailMultiAlternatives(
        subject="Confirm your email for Marginal",
        body=render_to_string("registration/verify_email_email.txt", context),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    message.attach_alternative(
        render_to_string("registration/verify_email_email.html", context),
        "text/html",
    )
    message.send()

    verification.last_sent_at = timezone.now()
    verification.save(update_fields=["last_sent_at", "updated_at"])