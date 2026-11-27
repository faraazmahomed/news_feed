"""Forms for the News Feed application."""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from news_feed.models import (
    Article,
    Newsletter,
    Publisher,
)


class ReaderRegistrationForm(UserCreationForm):
    """Registration form for new reader accounts."""

    publisher_subs = forms.ModelMultipleChoiceField(
        queryset=Publisher.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )
    journalist_subs = forms.ModelMultipleChoiceField(
        queryset=get_user_model().objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )

    class Meta:
        """Metadata options for ReaderRegistrationForm."""

        model = get_user_model()
        fields = (
            "username",
            "email",
            "publisher_subs",
            "journalist_subs",
        )

    def __init__(self, *args, **kwargs) -> None:
        """Populate subscription choices after app load."""
        super().__init__(*args, **kwargs)
        user_model = get_user_model()
        self.fields["publisher_subs"].queryset = (
            Publisher.objects.all()
        )
        self.fields["journalist_subs"].queryset = (
            user_model.objects.filter(
                role=user_model.Role.JOURNALIST
            )
        )

    def save(self, commit: bool = True):
        """Save user with Reader role and subscriptions."""
        user = super().save(commit=False)
        user.role = get_user_model().Role.READER
        if commit:
            user.save()
            self.save_m2m()
        return user


class ArticleForm(forms.ModelForm):
    """Form for creating and updating news articles."""

    class Meta:
        """Metadata options for ArticleForm."""

        model = Article
        fields = ("title", "content", "publisher")


class NewsletterForm(forms.ModelForm):
    """Form for creating and updating newsletters."""

    class Meta:
        """Metadata options for NewsletterForm."""

        model = Newsletter
        fields = ("title", "description", "articles")
