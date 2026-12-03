from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.accounts'
    verbose_name = 'حساب کاربری'
    label = "accounts"
    
    def ready(self):
        from apps.accounts import signals
