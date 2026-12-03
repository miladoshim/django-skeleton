from django.db import models

class PaymentMethods(models.IntegerChoices):
    WALLET = 1, "پرداخت از کیف پول"
    ONLINE = 2, "پرداخت آنلاین"


class PaymentFor(models.IntegerChoices):
    WALLET_CHARGE = 1, "شارژ کیف پول"
    COURSE = 2, "خرید دوره"
    COACHING = 3, "ثبت نام در کوچینگ"
    SHOP = 4, "خرید از فروشگاه"
    PLUS = 5, "شارژ حساب پلاس"