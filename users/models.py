from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _

class CustomUser(AbstractUser):
    class RoleChoices(models.TextChoices):
        ADMIN = 'ADMIN', _('Admin')
        STAFF = 'STAFF', _('Staff')
        COUNTER = 'COUNTER', _('Counter')
        DISPLAY = 'DISPLAY', _('Display')
        DISPENSER = 'DISPENSER', _('Dispenser')

    role = models.CharField(
        max_length=10,
        choices=RoleChoices.choices,
        default=RoleChoices.STAFF,
        help_text=_('Role of the user in the token system')
    )

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
