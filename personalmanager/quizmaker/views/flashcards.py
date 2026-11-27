from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Max, OuterRef, Q, Subquery
from django.db.models.functions import Lower
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.generic.edit import CreateView, DeleteView, UpdateView

from ..forms import FlashCardForm
from ..models import (
    FlashCard, FlashcardFolder, FlashcardReview, FolderTopic, LEARNED_STREAK,
    QuizHistory, UserActivity,
)

# Rating buttons on the study screen, rendered in this order. Swipe left = first,
# swipe right = last. Moving to spaced repetition later (Again / Hard / Good /
# Easy) means extending this list and the scheduling in the review view.
FLASHCARD_RATINGS = [
    {"value": "learning", "label": "Still learning", "tone": "learning", "key": "←", "shortcut": "1"},
    {"value": "mastered", "label": "Got it", "tone": "mastered", "key": "→", "shortcut": "2"},
]
VALID_RATINGS = {r["value"] for r in FLASHCARD_RATINGS}


class FlashCardCreate(LoginRequiredMixin, CreateView):
    model = FlashCard
    template_name = "quizmaker/flashcard_form.html"
    form_class = FlashCardForm

    def form_valid(self, form):
        # Since we are not assigning user in the form, we are manually assigning
        form.instance.creator = self.request.user
        return super().form_valid(form)


class FlashCardUpdate(LoginRequiredMixin, UpdateView):
    model = FlashCard
    fields = ["front_text", "hint", "explanation", "topic"]
    template_name = "quizmaker/flashcard_form.html"

    def get_queryset(self):
        return FlashCard.objects.filter(creator=self.request.user)


class FlashCardDelete(LoginRequiredMixin, DeleteView):
    model = FlashCard
    template_name = "quizmaker/flashcard_confirm_delete.html"

    def get_queryset(self):
        return FlashCard.objects.filter(creator=self.request.user)


def get_study_cards(user, topics):
    """The single place that decides what a study session contains.
    Today: every card in the given topics. Later (spaced repetition):
    only the cards that are due."""
    return FlashCard.objects.filter(creator=user, topic__in=topics).order_by("-created_at")


def _pct(part, whole):
    return round(part / whole * 100) if whole else 0


@login_required
def flash_card_list_view(request):
    user = request.user
    sort = request.GET.get("sort", "recent")

    newest_front_text = (
        FlashCard.objects.filter(creator=user, topic=OuterRef("topic"))
        .order_by("-created_at").values("front_text")[:1]
    )
    topic_rows = (
        FlashCard.objects.filter(creator=user)
        .values("topic")
        .annotate(
            count=Count("id"),
            learned=Count("id", filter=Q(correct_streak__gte=LEARNED_STREAK)),
            latest=Max("created_at"),
            preview=Subquery(newest_front_text),
        )
    )
    topic_rows = list(
        topic_rows.order_by(Lower("topic")) if sort == "topic" else topic_rows.order_by("-latest")
    )

    placements = dict(
        FolderTopic.objects.filter(user=user).values_list("topic", "folder_id")
    )
    folders = list(FlashcardFolder.objects.filter(user=user))
    folders_by_id = {}
    for folder in folders:
        folder.topics = []
        folder.card_count = 0
        folder.learned_count = 0
        folders_by_id[folder.pk] = folder

    unfiled = []
    for row in topic_rows:
        row["pct"] = _pct(row["learned"], row["count"])
        folder = folders_by_id.get(placements.get(row["topic"]))
        if folder:
            folder.topics.append(row)
            folder.card_count += row["count"]
            folder.learned_count += row["learned"]
        else:
            unfiled.append(row)

    for folder in folders:
        folder.pct = _pct(folder.learned_count, folder.card_count)

    return render(request, "quizmaker/flashcard_list.html", {
        "folders": folders,
        "unfiled": unfiled,
        "sort": sort,
        "total_cards": sum(r["count"] for r in topic_rows),
        "total_topics": len(topic_rows),
    })


@login_required
def flashcard_topic_detail_view(request, topic):
    cards = FlashCard.objects.filter(creator=request.user, topic=topic).order_by("-created_at")
    if not cards.exists():
        raise Http404("No flashcards found for this topic.")

    return render(request, "quizmaker/flashcard_topic_detail.html", {
        "topic": topic,
        "cards": cards,
    })


@login_required
def create_flashcards_from_quiz(request, pk):
    if request.method != "POST":
        return redirect("quiz:quiz_results", pk=pk)

    quiz_history = get_object_or_404(QuizHistory, pk=pk, user=request.user)
    scope = request.POST.get("scope", "incorrect")

    attempt_answers = quiz_history.attempt_answers.select_related("question")
    if scope == "incorrect":
        attempt_answers = attempt_answers.filter(is_correct=False)

    created = 0
    skipped_duplicates = 0
    for attempt_answer in attempt_answers:
        question = attempt_answer.question

        if FlashCard.objects.filter(creator=request.user, front_text=question.question_text).exists():
            skipped_duplicates += 1
            continue

        FlashCard.objects.create(
            front_text=question.question_text,
            hint=question.hint or "",
            explanation=question.explanation or "No explanation available for this question.",
            topic=quiz_history.quiz.quiz_topic,
            creator=request.user,
        )
        created += 1

    quiz_history.flashcards_created = True
    quiz_history.save(update_fields=["flashcards_created"])

    if created:
        msg = f"Created {created} flashcard{'s' if created != 1 else ''} under \"{quiz_history.quiz.quiz_topic}.\""
        if skipped_duplicates:
            msg += f" ({skipped_duplicates} already existed and were skipped.)"
        messages.success(request, msg)
    else:
        messages.info(request, "No new flashcards created — all of these already existed.")

    return redirect("quiz:flashcard_list")


@login_required
def flashcard_topic_delete_view(request, topic):
    cards = FlashCard.objects.all().filter(creator=request.user, topic=topic)
    count = cards.count()

    if count == 0:
        raise Http404("No Flashcards found for this topic")

    if request.method == "POST":
        cards.delete()
        FolderTopic.objects.filter(user=request.user, topic=topic).delete()
        messages.success(request, f"Deleted {count} flashcard{'s' if count != 1 else ''} under \"{topic}.\"")
        return redirect("quiz:flashcard_list")

    return render(request, "quizmaker/flashcard_topic_confirm_delete.html", {
        "topic": topic,
        "count": count,
    })


def _render_study(request, cards, study_title, back_url):
    return render(request, "quizmaker/flashcard_study.html", {
        "cards": cards,
        "study_title": study_title,
        "back_url": back_url,
        "ratings": FLASHCARD_RATINGS,
    })


@login_required
def flashcard_study_view(request, topic):
    cards = get_study_cards(request.user, [topic])
    if not cards.exists():
        raise Http404("No Flashcards found for this topic")

    return _render_study(
        request, cards,
        study_title=topic,
        back_url=reverse("quiz:flashcard_topic", kwargs={"topic": topic}),
    )


@login_required
def flashcard_folder_study_view(request, pk):
    folder = get_object_or_404(FlashcardFolder, pk=pk, user=request.user)
    topics = list(folder.topic_placements.values_list("topic", flat=True))
    cards = get_study_cards(request.user, topics)
    if not cards.exists():
        messages.info(request, f'"{folder.name}" has no flashcards yet. Move a topic into it first.')
        return redirect("quiz:flashcard_list")

    return _render_study(
        request, cards,
        study_title=folder.name,
        back_url=reverse("quiz:flashcard_list"),
    )


@login_required
def flashcard_review_submit_view(request, pk):
    flashcard = get_object_or_404(FlashCard, pk=pk, creator=request.user)
    if request.method != "POST":
        return JsonResponse({"error": "Invalid request."}, status=405)

    rating = request.POST.get("rating")
    if rating not in VALID_RATINGS:
        return JsonResponse({"error": "Unknown rating."}, status=400)

    # Every review is kept - spaced-repetition schedulers (e.g. FSRS) can
    # later be tuned per user from this history.
    FlashcardReview.objects.create(user=request.user, flashcard=flashcard, rating=rating)

    flashcard.last_reviewed_at = timezone.now()
    if rating == "mastered":
        flashcard.correct_streak += 1
    else:
        flashcard.correct_streak = 0
    flashcard.save(update_fields=["last_reviewed_at", "correct_streak"])

    UserActivity.objects.get_or_create(
        user=request.user, activity_date=timezone.now().date()
    )

    return JsonResponse({"success": True})


