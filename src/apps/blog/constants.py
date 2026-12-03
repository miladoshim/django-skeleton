from django.db import models

class PostTypeChoice(models.IntegerChoices):
    POST = 1, "بلاگ"