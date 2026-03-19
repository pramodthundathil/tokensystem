from django.db import models
from django.conf import settings
class SystemConfig(models.Model):
    class QueueModeChoices(models.TextChoices):
        SINGLE_COUNTER = 'SINGLE', 'Single Counter (Generic Call)'
        MULTI_COUNTER = 'MULTI', 'Multiple Counters (Specific Desk Call)'

    class BackgroundTypeChoices(models.TextChoices):
        SOLID = 'SOLID', 'Solid Color'
        GRADIENT = 'GRADIENT', 'Gradient'
        PREBUILT = 'PREBUILT', 'Prebuilt Theme'

    class PrebuiltThemeChoices(models.TextChoices):
        DEFAULT = 'DEFAULT', 'Default Blue'
        DARK = 'DARK', 'Dark Mode'
        OCEAN = 'OCEAN', 'Ocean Breeze'
        FOREST = 'FOREST', 'Forest Green'
        SUNSET = 'SUNSET', 'Sunset Orange'

    # TV Screen Appearance
    tv_background_type = models.CharField(
        max_length=10,
        choices=BackgroundTypeChoices.choices,
        default=BackgroundTypeChoices.PREBUILT,
        help_text='Choose the background style for the TV display'
    )
    tv_prebuilt_theme = models.CharField(
        max_length=20,
        choices=PrebuiltThemeChoices.choices,
        default=PrebuiltThemeChoices.DEFAULT,
        help_text='Select a prebuilt theme (used if Background Type is Prebuilt)'
    )
    tv_primary_color = models.CharField(
        max_length=7,
        default='#ffffff',
        help_text='Primary background color (Hex code, e.g., #ffffff)'
    )
    tv_secondary_color = models.CharField(
        max_length=7,
        default='#f3f4f6',
        help_text='Secondary background color for gradients (Hex code)'
    )
    tv_gradient_direction = models.CharField(
        max_length=20,
        default='to right',
        help_text='CSS gradient direction (e.g., to right, to bottom right)'
    )
    tv_form_color = models.CharField(
        max_length=7,
        default='#ffffff',
        help_text='Background color for the central card or form'
    )
    tv_text_color = models.CharField(
        max_length=7,
        default='#000000',
        help_text='Main text color'
    )

    # Dispenser Tablet Appearance
    dispenser_background_type = models.CharField(
        max_length=10,
        choices=BackgroundTypeChoices.choices,
        default=BackgroundTypeChoices.PREBUILT,
        help_text='Choose the background style for the Dispenser'
    )
    dispenser_prebuilt_theme = models.CharField(
        max_length=20,
        choices=PrebuiltThemeChoices.choices,
        default=PrebuiltThemeChoices.DEFAULT,
        help_text='Select a prebuilt theme (used if Background Type is Prebuilt)'
    )
    dispenser_primary_color = models.CharField(
        max_length=7,
        default='#ffffff',
        help_text='Primary background color (Hex code)'
    )
    dispenser_secondary_color = models.CharField(
        max_length=7,
        default='#f3f4f6',
        help_text='Secondary background color for gradients'
    )
    dispenser_gradient_direction = models.CharField(
        max_length=20,
        default='to right',
        help_text='CSS gradient direction (e.g., to right)'
    )
    dispenser_form_color = models.CharField(
        max_length=7,
        default='#ffffff',
        help_text='Background color for buttons/cards'
    )
    dispenser_text_color = models.CharField(
        max_length=7,
        default='#000000',
        help_text='Main text color'
    )
    queue_mode = models.CharField(
        max_length=10,
        choices=QueueModeChoices.choices,
        default=QueueModeChoices.SINGLE_COUNTER,
        help_text='Determine how tokens are dispatched to counters'
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'System Configuration'
        verbose_name_plural = 'System Configuration'

    def save(self, *args, **kwargs):
        # Enforce singleton pattern: only one configuration row should exist
        if self._state.adding and SystemConfig.objects.exists():
            # If trying to create a new one, update the existing one instead
            existing = SystemConfig.objects.first()
            existing.tv_background_type = self.tv_background_type
            existing.tv_prebuilt_theme = self.tv_prebuilt_theme
            existing.tv_primary_color = self.tv_primary_color
            existing.tv_secondary_color = self.tv_secondary_color
            existing.tv_gradient_direction = self.tv_gradient_direction
            existing.tv_form_color = self.tv_form_color
            existing.tv_text_color = self.tv_text_color

            existing.dispenser_background_type = self.dispenser_background_type
            existing.dispenser_prebuilt_theme = self.dispenser_prebuilt_theme
            existing.dispenser_primary_color = self.dispenser_primary_color
            existing.dispenser_secondary_color = self.dispenser_secondary_color
            existing.dispenser_gradient_direction = self.dispenser_gradient_direction
            existing.dispenser_form_color = self.dispenser_form_color
            existing.dispenser_text_color = self.dispenser_text_color

            existing.queue_mode = self.queue_mode
            existing.save()
            return existing
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"System Config ({self.get_queue_mode_display()})"

class Token(models.Model):
    class StatusChoices(models.TextChoices):
        WAITING = 'WAITING', 'Waiting'
        CALLED = 'CALLED', 'Called'
        SERVED = 'SERVED', 'Served'
        CANCELLED = 'CANCELLED', 'Cancelled'

    token_number = models.PositiveIntegerField(help_text='The sequential number of the token')
    status = models.CharField(
        max_length=15,
        choices=StatusChoices.choices,
        default=StatusChoices.WAITING
    )
    counter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='called_tokens',
        help_text='The counter/staff that called this token'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    called_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'Token'
        verbose_name_plural = 'Tokens'
        ordering = ['created_at']

    def __str__(self):
        return f"Token {self.token_number} - {self.get_status_display()}"

class QueueHistory(models.Model):
    reset_at = models.DateTimeField(auto_now_add=True)
    total_issued = models.PositiveIntegerField(default=0)
    served = models.PositiveIntegerField(default=0)
    pending = models.PositiveIntegerField(default=0)
    avg_wait_minutes = models.PositiveIntegerField(default=0)
    
    class Meta:
        verbose_name = 'Queue History'
        verbose_name_plural = 'Queue Histories'
        ordering = ['-reset_at']

    def __str__(self):
        return f"History on {self.reset_at.strftime('%Y-%m-%d %H:%M')}"

