"""
Daily quiz quota. A quiz uses up quota once it's created and stops using it
only if generation fails - so in-flight quizzes count (prevents firing off
many uploads at once) and blocked/failed ones don't.
"""
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from .models import Quiz

COUNTED_STATUSES = ("PENDING", "PROCESSING", "READY")


def _today_start():
    # Midnight UTC - same day boundary the streak countdown uses
    return timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)


def is_exempt(user):
    return user.is_superuser


def quizzes_used_today(user):
    return Quiz.objects.filter(
        creator=user,
        created_at__gte=_today_start(),
        status__in=COUNTED_STATUSES,
    ).count()


def get_quota(user):
    limit = settings.QUIZ_DAILY_LIMIT
    if is_exempt(user):
        return {"limit": limit, "used": 0, "remaining": limit, "exempt": True,
                "resets_in": "", "resets_in_seconds": 0}

    used = quizzes_used_today(user)
    seconds = int((_today_start() + timedelta(days=1) - timezone.now()).total_seconds())
    hours, minutes = divmod(seconds // 60, 60)
    return {
        "limit": limit,
        "used": used,
        "remaining": max(0, limit - used),
        "exempt": False,
        "resets_in": f"{hours}h {minutes}m" if hours else f"{minutes}m",
        "resets_in_seconds": seconds,
    }


def limit_reached_message(quota):
    return (
        f"You've used all {quota['limit']} quizzes for today. "
        f"Your limit resets in {quota['resets_in']}."
    )