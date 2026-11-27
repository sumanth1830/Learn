from django.contrib import admin
from .models import (QuizHistory, Quiz, Question, Answer, FlashCard, PilotAccessCode,
                     EmailVerification, FlashcardFolder, FolderTopic)

# Register your models here.
admin.site.register([
    QuizHistory,
    Quiz,
    Question,
    Answer,
    FlashCard,
])
admin.site.register(FlashcardFolder)
admin.site.register(FolderTopic)


@admin.register(PilotAccessCode)
class PilotAccessCodeAdmin(admin.ModelAdmin):
    list_display = ("code", "note", "used_by", "used_at", "created_at")
    list_filter = ("used_by",)
    search_fields = ("code", "note")
    readonly_fields = ("used_by", "used_at")


@admin.register(EmailVerification)
class EmailVerificationAdmin(admin.ModelAdmin):
    list_display = ("user", "user_email", "is_verified", "verified_at", "last_sent_at")
    list_filter = (("verified_at", admin.EmptyFieldListFilter),)
    search_fields = ("user__username", "user__email")
    readonly_fields = ("created_at", "updated_at")
    actions = ["mark_verified"]

    @admin.display(description="Email", ordering="user__email")
    def user_email(self, obj):
        return obj.user.email

    @admin.display(boolean=True, description="Verified")
    def is_verified(self, obj):
        return obj.is_verified

    @admin.action(description="Mark selected as verified")
    def mark_verified(self, request, queryset):
        from django.utils import timezone
        updated = queryset.filter(verified_at__isnull=True).update(verified_at=timezone.now())
        self.message_user(request, f"{updated} account(s) marked as verified.")
