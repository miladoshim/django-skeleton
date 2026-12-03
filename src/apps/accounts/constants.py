from django.db import models

class GenderChoices(models.IntegerChoices):
    MALE = 1, "آقا"
    FEMALE = 2, "خانم"
    UNKNOWN = 3, "نامشخص"



class OtpChannel(models.IntegerChoices):
    PHONE = 1, "پیامک"
    EMAIL = 2, "ایمیل"


class OtpPurpose(models.IntegerChoices):
    REGISTER = 1, "ثبت‌نام"
    LOGIN = 2, "ورود"
    RESET_PASSWORD = 3, "فراموشی رمز"
    VERIFY_MOBILE = 4, "تأیید موبایل"
    VERIFY_EMAIL = 5, "تأیید ایمیل"


class OTPVerifyResult(models.IntegerChoices):
    OK = 0, "موفق"
    NOT_FOUND = 1, "یافت نشد"
    EXPIRED = 2, "منقضی شده"
    USED = 3, "استفاده شده"
    MAX_ATTEMPTS = 4, "حداکثر تلاش"
    WRONG_CODE = 5, "کد اشتباه"