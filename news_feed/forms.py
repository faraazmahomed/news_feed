"""Forms for the News Feed application.

Defines forms for reader registration with subscription selection,
article authoring/editing, and newsletter creation/editing.
"""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from news_feed.models import (
    Article,
    Newsletter,
    Publisher,
)


class ReaderRegistrationForm(UserCreationForm):
    """Registration form for new reader accounts.

    Allows prospective readers to choose initial publisher and
    journalist subscriptions during sign-up.
    """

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
        """Metadata options for ``ReaderRegistrationForm``."""

        model = get_user_model()
        fields = (
            "username",
            "email",
            "publisher_subs",
            "journalist_subs",
        )

    def __init__(self, *args, **kwargs) -> None:
        """Populate publisher and journalist choices dynamically.

        :param args: Positional arguments passed to ``UserCreationForm``.
        :param kwargs: Keyword arguments passed to ``UserCreationForm``.
        """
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
        """Save the new user with the ``READER`` role.

        :param commit: Whether to persist the user and many-to-many
            subscriptions immediately.
        :type commit: bool
        :return: Saved user instance.
        :rtype: django.contrib.auth.models.AbstractUser
        """
        user = super().save(commit=False)
        user.role = get_user_model().Role.READER
        if commit:
            user.save()
            self.save_m2m()
        return user


class ArticleForm(forms.ModelForm):
    """Form for creating and updating news articles."""

    class Meta:
        """Metadata options for ``ArticleForm``."""

        model = Article
        fields = ("title", "content", "publisher")


class NewsletterForm(forms.ModelForm):
    """Form for creating and updating newsletters."""

    class Meta:
        """Metadata options for ``NewsletterForm``."""

        model = Newsletter
        fields = ("title", "description", "articles")
