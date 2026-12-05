from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q


class EmailOrUsernameModelBackend(ModelBackend):
    """Authenticate users by either their username or email address (case-insensitive for email)."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        identifier = username or kwargs.get(UserModel.USERNAME_FIELD) or kwargs.get('email')
        if identifier is None or password is None:
            return None

        identifier = str(identifier).strip()
        if not identifier:
            return None

        user = UserModel._default_manager.filter(
            Q(**{UserModel.USERNAME_FIELD: identifier}) | Q(email__iexact=identifier)
        ).first()

        if user is None:
            # Run default password hasher once to reduce timing differences
            UserModel().set_password(password)
            return None

        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
