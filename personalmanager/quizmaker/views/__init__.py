from .public import (
    pdf_split_view, home, login_view, SignUp, dashboard_view,
)
from .profile import (profile_view, topics_preview_detail_view,
                      generate_topics_preview_view, topics_preview_list_view,
                      rate_topics_preview_view)
from .quiz_lifecycle import (
    QuizCreateView, quiz_processing_view, quiz_status_view, quiz_retry_view,
    quiz_resume_view, quiz_take_view, quiz_results_view,
)
from .quiz_feedback import quiz_review_submit_view, quiz_flag_submit_view
from .flashcards import (
    FlashCardCreate, FlashCardUpdate, FlashCardDelete, flash_card_list_view,
    flashcard_topic_detail_view, flashcard_topic_delete_view,
    flashcard_study_view, create_flashcards_from_quiz, flashcard_review_submit_view,
    flashcard_folder_study_view
)
from .history import QuizHistoryDelete, quizzes_view
from .current_affairs import current_affairs_digest_view, current_affairs_articles_view, generate_digest_quiz_view
from .game_api import (
    game_view, game_state_view, game_quiz_view, game_quiz_submit_view,
    game_flashcards_view, game_flashcard_review_view, game_reset_view,
    game_area_repair_view
)
from .verification import verify_email_sent_view, resend_verification_view, verify_email_view
from .flashcard_folders import folder_create_view, folder_rename_view, folder_delete_view, topic_move_view


__all__ = [
    "pdf_split_view", "home", "profile_view", "login_view", "SignUp", "dashboard_view",
    "QuizCreateView", "quiz_processing_view", "quiz_status_view", "quiz_retry_view",
    "quiz_resume_view", "quiz_take_view", "quiz_results_view",
    "quiz_review_submit_view", "quiz_flag_submit_view",
    "FlashCardCreate", "FlashCardUpdate", "FlashCardDelete", "flash_card_list_view",
    "flashcard_topic_detail_view", "flashcard_topic_delete_view", "flashcard_review_submit_view",
    "flashcard_study_view", "create_flashcards_from_quiz", "flashcard_folder_study_view",
    "QuizHistoryDelete", "quizzes_view",
    "current_affairs_digest_view", "current_affairs_articles_view", "generate_digest_quiz_view",
    "generate_topics_preview_view", "topics_preview_list_view", "topics_preview_detail_view",
    "rate_topics_preview_view",
    "game_view", "game_state_view", "game_quiz_view", "game_quiz_submit_view",
    "game_flashcards_view", "game_flashcard_review_view", "game_reset_view", "game_area_repair_view",
    "verify_email_sent_view", "resend_verification_view", "verify_email_view",
    "folder_create_view", "folder_rename_view", "folder_delete_view", "topic_move_view",
]