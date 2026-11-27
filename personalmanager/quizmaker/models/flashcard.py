from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse

from .base import TimeStampedModel
from django.db.models.functions import Lower


# A card counts as "learned" once its most recent N reviews were "Got it"
LEARNED_STREAK = 1


class FlashCard(TimeStampedModel):
    front_text = models.TextField(verbose_name="Flash Text")
    hint = models.TextField(default="")
    explanation = models.TextField(verbose_name="Explanation")
    topic = models.CharField(max_length=50, verbose_name="Topic")
    creator = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="flashcards"
    )

    last_reviewed_at = models.DateTimeField(null=True, blank=True)
    correct_streak = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.front_text[:30]}"

    def get_absolute_url(self):
        return reverse("quiz:flashcard_list")

    @property
    def is_learned(self):
        return self.correct_streak >= LEARNED_STREAK


class FlashcardFolder(TimeStampedModel):
    """One level only - a folder holds topics, topics hold cards."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="flashcard_folders")
    name = models.CharField(max_length=60)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["position", "created_at"]
        constraints = [
            models.UniqueConstraint(
                Lower("name"), "user", name="unique_flashcard_folder_name_per_user"
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.user})"


class FolderTopic(TimeStampedModel):
    """Places one of a user's topics in a folder. No row = Unfiled.
    Deleting a folder deletes these rows only - never the cards."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="flashcard_topic_placements")
    folder = models.ForeignKey(FlashcardFolder, on_delete=models.CASCADE, related_name="topic_placements")
    topic = models.CharField(max_length=50)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "topic"], name="unique_topic_placement_per_user"),
        ]

    def __str__(self):
        return f"{self.topic} → {self.folder.name}"


class FlashcardReview(TimeStampedModel):
    """One row per rating in a study session (created_at = when). Kept so a
    spaced-repetition scheduler can later learn from each user's history."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="flashcard_reviews")
    flashcard = models.ForeignKey(FlashCard, on_delete=models.CASCADE, related_name="reviews")
    rating = models.CharField(max_length=20)

    class Meta:
        indexes = [models.Index(fields=["user", "created_at"])]

    def __str__(self):
        return f"{self.flashcard} - {self.rating}"