import datetime
import logging
from django.contrib.auth.signals import (
    user_logged_in,
    user_logged_out,
    user_login_failed,
)
from django.db.models.signals import post_save
from django.dispatch import receiver
from apps.financial.models import Wallet
from .models import (
    Follow,
    User,
    UserMeta,
    UserProfile,
    UserSession,
)

logger = logging.getLogger(__name__)

@receiver(post_save, sender=User)
def user_created_signal(sender, instance, created, *args, **kwargs):
    if not created:
        return
    try:
        UserProfile.objects.get_or_create(user=instance)
        UserMeta.objects.get_or_create(user=instance)
        Wallet.objects.get_or_create(user=instance)
    except Exception:
        logger.exception("Failed to create user relations | user=%s", instance.id)


@receiver(user_logged_in, sender=User)
def user_logged_in_signal(sender, request, user, *args, **kwargs):
    pass


@receiver(user_logged_out, sender=User)
def user_logged_out_signal(sender, request, user, *args, **kwargs):
    meta = UserMeta.objects.get(user=user)
    meta.last_logout_at = datetime.datetime.now()
    meta.save()
    session_key = request.session.session_key
    if session_key:
        UserSession.objects.filter(session_key=session_key).update(
            is_active=False,
            is_current=False,
        )

@receiver(user_login_failed, sender=User)
def user_login_failed_signal(sender, request, user, *args, **kwargs):
    log_msg = str(user.mobile) + "failed to login"
    print(log_msg)

@receiver(post_save, sender=Follow)
def user_notify_follow(sender, instance, created, **kwargs):
    if created:
        pass
