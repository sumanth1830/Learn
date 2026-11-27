from django.urls import include, path
from . import views
from django.contrib.auth import views as auth_views
from django.urls import reverse_lazy
from .features import feature_required

digest = feature_required("news_digest")
preview = feature_required("topics_preview")

# app's namespace
app_name="quiz"

urlpatterns = [
    path("", views.home, name="home"),
    path("quiz/create/", views.QuizCreateView.as_view(), name="quiz_create"),
    path("quiz/<int:pk>/processing/", views.quiz_processing_view, name="processing"),
    path("quiz/<int:pk>/status/", views.quiz_status_view, name="quiz_status"),
    path("quiz/<int:pk>/quiz_take/", views.quiz_take_view, name="quiz_take"),
    path("quiz/results/<int:pk>/", views.quiz_results_view, name="quiz_results"),
    path("quiz/<int:pk>/retry/", views.quiz_retry_view, name="quiz_retry"),
    path("quiz/<int:pk>/review/", views.quiz_review_submit_view, name="quiz_review_submit"),
    path("quiz/<int:pk>/flag/", views.quiz_flag_submit_view, name="quiz_flag_submit"),
    path("quiz/<int:pk>/resume/", views.quiz_resume_view, name="quiz_resume"),

    # path("flashcard/list/", views.FlashCardList.as_view(), name="flashcard_list"),
    path("flashcard/list/", views.flash_card_list_view, name="flashcard_list"),
    path("flashcard/create/", views.FlashCardCreate.as_view(), name="flashcard_create"),
    path("flashcard/update/<pk>/", views.FlashCardUpdate.as_view(), name="flashcard_update"),
    path("flashcard/delete/<pk>/", views.FlashCardDelete.as_view(), name="flashcard_delete"),
    path("flashcards/topic/<str:topic>/", views.flashcard_topic_detail_view, name="flashcard_topic"),
    path("flashcards/topic/<path:topic>/delete/", views.flashcard_topic_delete_view, name="flashcard_topic_delete"),
    path("flashcards/topic/<path:topic>/study", views.flashcard_study_view, name="flashcard_study"),
    path("flashcards/topic/<path:topic>/", views.flashcard_topic_detail_view, name="flashcard_topic"),
    path("flashcards/folders/<int:pk>/study/", views.flashcard_folder_study_view, name="flashcard_folder_study"),
    path("flashcard/<int:pk>/review/", views.flashcard_review_submit_view, name="flashcard_review_submit"),

    path("flashcards/folders/create/", views.folder_create_view, name="flashcard_folder_create"),
    path("flashcards/folders/<int:pk>/rename/", views.folder_rename_view, name="flashcard_folder_rename"),
    path("flashcards/folders/<int:pk>/delete/", views.folder_delete_view, name="flashcard_folder_delete"),
    path("flashcards/topics/move/", views.topic_move_view, name="flashcard_topic_move"),

    path("quizhistorylist/delete/<pk>/", views.QuizHistoryDelete.as_view(), name="quiz_history_delete"),
    path("quiz/<int:pk>/create-flashcards", views.create_flashcards_from_quiz, name="create_flashcards_from_quiz"),
    path("quizzes/", views.quizzes_view, name="quizzes"),

    # News Ingestion (retired - see settings.FEATURES)
    path("current-affairs/", digest(views.current_affairs_digest_view), name="current_affairs"),
    path("current-affairs/articles/", digest(views.current_affairs_articles_view), name="current_affairs_articles"),
    path("current-affairs/<str:date>/generate-quiz/", digest(views.generate_digest_quiz_view), name="generate_digest_quiz"),

    # Topic Brief (retired - see settings.FEATURES)
    path("topics-preview/", preview(views.topics_preview_list_view), name="topics_preview_list"),
    path("topics-preview/<int:pk>/", preview(views.topics_preview_detail_view), name="topics_preview_detail"),
    path("topics-preview/generate/", preview(views.generate_topics_preview_view), name="generate_topics_preview"),
    path("topics-preview/<int:pk>/rate/", preview(views.rate_topics_preview_view), name="rate_topics_preview"),

    # Login
    # path("logout/", views.logout_view, name="logout"),
    path("signup/", views.SignUp.as_view(), name="signup"),
    path("profile/", views.profile_view, name="profile"),
    path(
        "account/password_reset/",
        auth_views.PasswordResetView.as_view(
            success_url=reverse_lazy("quiz:password_reset_done"),
            html_email_template_name="registration/password_reset_email_html.html",
        ),
        name="password_reset",
    ),
    path(
        "account/reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(success_url=reverse_lazy("quiz:password_reset_complete")),
        name="password_reset_confirm",
    ),
    path("account/", include("django.contrib.auth.urls")),
    path("account/verify/sent/", views.verify_email_sent_view, name="verify_email_sent"),
    path("account/verify/resend/", views.resend_verification_view, name="resend_verification"),
    path("account/verify/<uidb64>/<token>/", views.verify_email_view, name="verify_email"),

    # Utility Feature links
    path("pdf-split/", views.pdf_split_view, name="pdf_split"),
    path("dashboard/", views.dashboard_view, name="dashboard"),

    # Unity game (Pitfall of Forgetting) and its JSON API
    path("game/", views.game_view, name="game"),
    path("api/game/state/", views.game_state_view, name="game_state"),
    path("api/game/quiz/<int:pk>/", views.game_quiz_view, name="game_quiz"),
    path("api/game/quiz/<int:pk>/submit/", views.game_quiz_submit_view, name="game_quiz_submit"),
    path("api/game/flashcards/", views.game_flashcards_view, name="game_flashcards"),
    path("api/game/flashcard/<int:pk>/review/", views.game_flashcard_review_view, name="game_flashcard_review"),
    path("api/game/area/<str:key>/repair/", views.game_area_repair_view, name="game_area_repair"),
    path("api/game/reset/", views.game_reset_view, name="game_reset"),
]