from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Max
from django.shortcuts import get_object_or_404, redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from ..models import FlashCard, FlashcardFolder, FolderTopic

MAX_FOLDERS_PER_USER = 50
FOLDER_NAME_MAX = 60


def _back(request):
    """Return to where the action came from (e.g. a topic page), else the list."""
    next_url = request.POST.get("next", "")
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect("quiz:flashcard_list")


def _clean_folder_name(request, raw, exclude_pk=None):
    """Returns a valid name, or None after adding an error toast."""
    name = " ".join((raw or "").split())  # trim + collapse inner whitespace
    if not name:
        messages.error(request, "Please give the folder a name.")
        return None
    if len(name) > FOLDER_NAME_MAX:
        messages.error(request, f"Folder names can be at most {FOLDER_NAME_MAX} characters.")
        return None
    clash = FlashcardFolder.objects.filter(user=request.user, name__iexact=name)
    if exclude_pk:
        clash = clash.exclude(pk=exclude_pk)
    if clash.exists():
        messages.error(request, f'You already have a folder called "{name}".')
        return None
    return name


def _user_has_topic(user, topic):
    return FlashCard.objects.filter(creator=user, topic=topic).exists()


@login_required
@require_POST
def folder_create_view(request):
    if FlashcardFolder.objects.filter(user=request.user).count() >= MAX_FOLDERS_PER_USER:
        messages.error(request, f"You can have up to {MAX_FOLDERS_PER_USER} folders.")
        return _back(request)

    name = _clean_folder_name(request, request.POST.get("name"))
    if not name:
        return _back(request)

    last = FlashcardFolder.objects.filter(user=request.user).aggregate(m=Max("position"))["m"]
    folder = FlashcardFolder.objects.create(
        user=request.user, name=name, position=(last or 0) + 1
    )

    # "Move to → New folder…" creates the folder and files the topic in one go
    topic = request.POST.get("topic", "")
    if topic and _user_has_topic(request.user, topic):
        FolderTopic.objects.update_or_create(
            user=request.user, topic=topic, defaults={"folder": folder}
        )
        messages.success(request, f'Created "{name}" and moved "{topic}" into it.')
    else:
        messages.success(request, f'Created folder "{name}".')
    return _back(request)


@login_required
@require_POST
def folder_rename_view(request, pk):
    folder = get_object_or_404(FlashcardFolder, pk=pk, user=request.user)
    name = _clean_folder_name(request, request.POST.get("name"), exclude_pk=folder.pk)
    if name and name != folder.name:
        folder.name = name
        folder.save(update_fields=["name", "updated_at"])
        messages.success(request, f'Renamed to "{name}".')
    return _back(request)


@login_required
@require_POST
def folder_delete_view(request, pk):
    folder = get_object_or_404(FlashcardFolder, pk=pk, user=request.user)
    topic_count = folder.topic_placements.count()
    name = folder.name
    folder.delete()  # cascades to FolderTopic rows only - cards are untouched
    if topic_count:
        messages.success(
            request,
            f'Deleted "{name}". Its {topic_count} topic{"s" if topic_count != 1 else ""} '
            f"moved to Unfiled - no flashcards were deleted.",
        )
    else:
        messages.success(request, f'Deleted "{name}".')
    return _back(request)


@login_required
@require_POST
def topic_move_view(request):
    """POST topic + folder (folder id, or empty for Unfiled)."""
    topic = request.POST.get("topic", "")
    if not _user_has_topic(request.user, topic):
        messages.error(request, "That topic couldn't be found.")
        return _back(request)

    folder_id = request.POST.get("folder", "")
    if not folder_id:
        FolderTopic.objects.filter(user=request.user, topic=topic).delete()
        messages.success(request, f'Moved "{topic}" to Unfiled.')
        return _back(request)

    folder = get_object_or_404(FlashcardFolder, pk=folder_id, user=request.user)
    FolderTopic.objects.update_or_create(
        user=request.user, topic=topic, defaults={"folder": folder}
    )
    messages.success(request, f'Moved "{topic}" to "{folder.name}".')
    return _back(request)