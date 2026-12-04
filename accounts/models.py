from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models

phone_validator = RegexValidator(
    regex=r"^\+380\d{9}$",
    message="Телефон має бути у форматі +380XXXXXXXXX.",
)


class User(AbstractUser):

    email = models.EmailField("email", unique=True, blank=True, null=True)
    phone = models.CharField("телефон", max_length=13, blank=True, validators=[phone_validator])
    is_manager = models.BooleanField("менеджер", default=False)

    class Meta:
        ordering = ["id"]
        verbose_name = "користувач"
        verbose_name_plural = "користувачі"

    def save(self, *args, **kwargs):
        if not self.email:
            self.email = None
        super().save(*args, **kwargs)

    @property
    def role(self):
        if self.is_staff:
            return "admin"
        return "manager" if self.is_manager else "user"
