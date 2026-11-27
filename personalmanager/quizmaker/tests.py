from django.test import TestCase

# Create your tests here.
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import FlashcardReview
from .models import EmailVerification, FlashCard, FlashcardFolder, FolderTopic


def make_card(user, topic, text="Q"):
    return FlashCard.objects.create(
        creator=user, topic=topic, front_text=f"{text} {topic}", explanation="E"
    )

from types import SimpleNamespace
from agentic_app.agents.agent_nodes import guardrail_agent, non_latin_ratio


class EnglishOnlyGuardrailTests(TestCase):
    def state(self, source, description="", tips=""):
        return {
            "source_text": source,
            "quiz_details": SimpleNamespace(description=description, tips_for_quiz_creation=tips),
        }

    def test_ratio(self):
        self.assertEqual(non_latin_ratio("The Constitution of India"), 0.0)
        self.assertEqual(non_latin_ratio("भारत का संविधान"), 1.0)
        self.assertEqual(non_latin_ratio("12345 !!!"), 0.0)             # no letters
        self.assertEqual(non_latin_ratio("Café, naïve, señor"), 0.0)    # accents are Latin
        self.assertLess(non_latin_ratio("Angular velocity ω = Δθ / Δt in radians"), 0.15)

    def test_blocks_non_latin_source_without_any_api_call(self):
        result = guardrail_agent(self.state("भारत का संविधान " * 50))
        self.assertFalse(result["guardrail_passed"])
        self.assertEqual(result["guardrail_category"], "non_english")
        self.assertEqual(result["end_reason"], "guardrail_blocked")

    def test_blocks_non_latin_instructions(self):
        result = guardrail_agent(self.state("Fundamental rights " * 50, tips="कठिन प्रश्न बनाओ"))
        self.assertEqual(result["guardrail_category"], "non_english")


class FlashcardFolderTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", "alice@example.com", "pw-test-123")
        self.bob = User.objects.create_user("bob", "bob@example.com", "pw-test-123")
        make_card(self.alice, "Fundamental Rights")
        make_card(self.alice, "History/Modern")
        self.client.force_login(self.alice)

    def post(self, name, data=None, **kwargs):
        return self.client.post(reverse(f"quiz:{name}", kwargs=kwargs), data or {})

    # --- create -------------------------------------------------------
    def test_create_folder(self):
        self.post("flashcard_folder_create", {"name": "  Polity  "})
        self.assertTrue(FlashcardFolder.objects.filter(user=self.alice, name="Polity").exists())

    def test_create_rejects_duplicate_name_case_insensitive(self):
        self.post("flashcard_folder_create", {"name": "Polity"})
        self.post("flashcard_folder_create", {"name": "polity"})
        self.assertEqual(FlashcardFolder.objects.filter(user=self.alice).count(), 1)

    def test_create_rejects_blank_name(self):
        self.post("flashcard_folder_create", {"name": "   "})
        self.assertFalse(FlashcardFolder.objects.exists())

    def test_create_and_move_topic_in_one_go(self):
        self.post("flashcard_folder_create", {"name": "Polity", "topic": "Fundamental Rights"})
        placement = FolderTopic.objects.get(user=self.alice, topic="Fundamental Rights")
        self.assertEqual(placement.folder.name, "Polity")

    def test_create_requires_post(self):
        res = self.client.get(reverse("quiz:flashcard_folder_create"))
        self.assertEqual(res.status_code, 405)

    # --- move ---------------------------------------------------------
    def test_move_topic_between_folders_and_back_to_unfiled(self):
        a = FlashcardFolder.objects.create(user=self.alice, name="A")
        b = FlashcardFolder.objects.create(user=self.alice, name="B")
        self.post("flashcard_topic_move", {"topic": "History/Modern", "folder": a.pk})
        self.post("flashcard_topic_move", {"topic": "History/Modern", "folder": b.pk})
        self.assertEqual(FolderTopic.objects.get(topic="History/Modern").folder, b)
        self.post("flashcard_topic_move", {"topic": "History/Modern", "folder": ""})
        self.assertFalse(FolderTopic.objects.filter(topic="History/Modern").exists())

    def test_cannot_move_topic_you_dont_have(self):
        folder = FlashcardFolder.objects.create(user=self.alice, name="A")
        self.post("flashcard_topic_move", {"topic": "Not mine", "folder": folder.pk})
        self.assertFalse(FolderTopic.objects.exists())

    # --- rename / delete ----------------------------------------------
    def test_rename_folder(self):
        folder = FlashcardFolder.objects.create(user=self.alice, name="Old")
        self.post("flashcard_folder_rename", {"name": "New"}, pk=folder.pk)
        folder.refresh_from_db()
        self.assertEqual(folder.name, "New")

    def test_delete_folder_keeps_cards(self):
        folder = FlashcardFolder.objects.create(user=self.alice, name="Polity")
        FolderTopic.objects.create(user=self.alice, folder=folder, topic="Fundamental Rights")
        self.post("flashcard_folder_delete", pk=folder.pk)
        self.assertFalse(FlashcardFolder.objects.exists())
        self.assertFalse(FolderTopic.objects.exists())
        self.assertEqual(FlashCard.objects.filter(creator=self.alice).count(), 2)

    def test_deleting_topic_removes_its_placement(self):
        folder = FlashcardFolder.objects.create(user=self.alice, name="Polity")
        FolderTopic.objects.create(user=self.alice, folder=folder, topic="Fundamental Rights")
        self.post("flashcard_topic_delete", topic="Fundamental Rights")
        self.assertFalse(FolderTopic.objects.exists())

    # --- other users ----------------------------------------------------
    def test_cannot_touch_another_users_folder(self):
        bobs = FlashcardFolder.objects.create(user=self.bob, name="Bob's")
        self.assertEqual(self.post("flashcard_folder_rename", {"name": "Hacked"}, pk=bobs.pk).status_code, 404)
        self.assertEqual(self.post("flashcard_folder_delete", pk=bobs.pk).status_code, 404)
        self.post("flashcard_topic_move", {"topic": "Fundamental Rights", "folder": bobs.pk})
        self.assertFalse(FolderTopic.objects.exists())

    def test_cannot_edit_or_delete_another_users_card(self):
        bobs_card = make_card(self.bob, "Bob topic")
        res = self.client.get(reverse("quiz:flashcard_update", kwargs={"pk": bobs_card.pk}))
        self.assertEqual(res.status_code, 404)
        res = self.client.post(reverse("quiz:flashcard_delete", kwargs={"pk": bobs_card.pk}))
        self.assertEqual(res.status_code, 404)
        self.assertTrue(FlashCard.objects.filter(pk=bobs_card.pk).exists())

    # --- topics with "/" ----------------------------------------------
    def test_topic_urls_with_slash(self):
        for name in ("flashcard_topic", "flashcard_study", "flashcard_topic_delete"):
            res = self.client.get(reverse(f"quiz:{name}", kwargs={"topic": "History/Modern"}))
            self.assertEqual(res.status_code, 200, name)

    def test_list_page_groups_topics_into_folders(self):
        folder = FlashcardFolder.objects.create(user=self.alice, name="Polity")
        FolderTopic.objects.create(user=self.alice, folder=folder, topic="Fundamental Rights")
        res = self.client.get(reverse("quiz:flashcard_list"))
        self.assertEqual(res.status_code, 200)
        self.assertEqual([r["topic"] for r in res.context["folders"][0].topics], ["Fundamental Rights"])
        self.assertEqual([r["topic"] for r in res.context["unfiled"]], ["History/Modern"])

    def test_folder_study(self):
        folder = FlashcardFolder.objects.create(user=self.alice, name="Polity")
        FolderTopic.objects.create(user=self.alice, folder=folder, topic="Fundamental Rights")
        res = self.client.get(reverse("quiz:flashcard_folder_study", kwargs={"pk": folder.pk}))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.context["cards"]), 1)

    def test_cannot_study_another_users_folder(self):
        bobs = FlashcardFolder.objects.create(user=self.bob, name="Bob's")
        res = self.client.get(reverse("quiz:flashcard_folder_study", kwargs={"pk": bobs.pk}))
        self.assertEqual(res.status_code, 404)


    def test_review_is_logged_and_updates_streak(self):
        card = FlashCard.objects.filter(creator=self.alice).first()
        url = reverse("quiz:flashcard_review_submit", kwargs={"pk": card.pk})
        self.assertEqual(self.client.post(url, {"rating": "mastered"}).status_code, 200)
        card.refresh_from_db()
        self.assertEqual(card.correct_streak, 1)
        self.assertEqual(FlashcardReview.objects.filter(flashcard=card, rating="mastered").count(), 1)

    def test_review_rejects_unknown_rating(self):
        card = FlashCard.objects.filter(creator=self.alice).first()
        url = reverse("quiz:flashcard_review_submit", kwargs={"pk": card.pk})
        self.assertEqual(self.client.post(url, {"rating": "easy"}).status_code, 400)
        self.assertFalse(FlashcardReview.objects.exists())

    def test_cannot_review_another_users_card(self):
        bobs_card = make_card(self.bob, "Bob topic")
        url = reverse("quiz:flashcard_review_submit", kwargs={"pk": bobs_card.pk})
        self.assertEqual(self.client.post(url, {"rating": "mastered"}).status_code, 404)


