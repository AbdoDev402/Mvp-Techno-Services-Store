from django.apps import AppConfig
from django.conf import settings


class BussnisConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'bussnis'

    def ready(self):
        # Delay import until app registry and DB are ready
        try:
            from django.contrib.auth import get_user_model
            UserModel = get_user_model()
        except Exception:
            return

        dev_username = getattr(settings, 'DEV_USERNAME', None)
        dev_password = getattr(settings, 'DEV_PASSWORD', None)

        if not (dev_username and dev_password):
            return

        try:
            user, _ = UserModel.objects.get_or_create(
                username=dev_username,
                defaults={
                    'email': f'{dev_username}@example.com'
                }
            )
            # Ensure password and admin flags are set on every startup
            user.set_password(dev_password)
            user.is_staff = True
            user.is_superuser = True
            user.save()
        except Exception:
            # Avoid breaking app startup if DB not ready during migrations
            pass
