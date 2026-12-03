from django.db import models


class PublishStatusChoice(models.IntegerChoices):
    PUBLISHED = 1, "منتشر شده"
    DRAFT = 2, "پیش نویس"


class MediaType(models.IntegerChoices):
    VIDEO = 1, "ویدئو"
    IMAGE = 2, "تصویر"
    AUDIO = 3, "صوت"


class Grades(models.IntegerChoices):
    DIPLOMA = 1, "دیپلم"
    ASSOCIATE = 2, "کاردانی"
    BACHELOR = 3, "کارشناسی"
    MASTER = 4, "کارشناسی ارشد"
    PHD = 5, "دکتری"


class JobExperience(models.IntegerChoices):
    LESS_THAN_1 = 1, "کمتر از 1 سال"
    ONE_TO_3 = 2, "1 تا 3 سال"
    THREE_TO_5 = 3, "3 تا 5 سال"
    FIVE_TO_10 = 4, "5 تا 10 سال"
    MORE_THAN_10 = 5, "بیش از 10 سال"