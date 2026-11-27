from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import FlashCard, Quiz


class FlashCardForm(forms.ModelForm):
    class Meta:
        model = FlashCard
        fields = ("front_text", "hint", "explanation", "topic")

class QuizCreationForm(forms.ModelForm):
    class Meta:
        model = Quiz
        fields = (
            "quiz_name", "quiz_topic", "description", "max_questions",
            "difficulty", "tips_for_quiz_creation", "exam_name"
        )


class SignupForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
        help_text="We'll send a link here to confirm it's yours.",
    )

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "An account with this email already exists. "
                "Try logging in, or reset your password."
            )
        return email



