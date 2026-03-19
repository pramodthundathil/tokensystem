from django.contrib import admin
from django import forms
from .models import SystemConfig, QueueHistory

class SystemConfigForm(forms.ModelForm):
    class Meta:
        model = SystemConfig
        fields = '__all__'
        widgets = {
            'tv_primary_color': forms.TextInput(attrs={'type': 'color'}),
            'tv_secondary_color': forms.TextInput(attrs={'type': 'color'}),
            'tv_form_color': forms.TextInput(attrs={'type': 'color'}),
            'tv_text_color': forms.TextInput(attrs={'type': 'color'}),
            'dispenser_primary_color': forms.TextInput(attrs={'type': 'color'}),
            'dispenser_secondary_color': forms.TextInput(attrs={'type': 'color'}),
            'dispenser_form_color': forms.TextInput(attrs={'type': 'color'}),
            'dispenser_text_color': forms.TextInput(attrs={'type': 'color'}),
        }

@admin.register(SystemConfig)
class SystemConfigAdmin(admin.ModelAdmin):
    form = SystemConfigForm
    
    fieldsets = (
        ('General Configuration', {
            'fields': ('queue_mode',),
            'description': 'Configure the core behavior of the token queue.'
        }),
        ('TV Screen Appearance', {
            'fields': (
                'tv_background_type', 
                'tv_prebuilt_theme',
                'tv_primary_color', 
                'tv_secondary_color', 
                'tv_gradient_direction',
                'tv_form_color',
                'tv_text_color',
            ),
            'description': 'Configure the look and feel of the Android TV display.'
        }),
        ('Dispenser Tablet Appearance', {
            'fields': (
                'dispenser_background_type', 
                'dispenser_prebuilt_theme',
                'dispenser_primary_color', 
                'dispenser_secondary_color', 
                'dispenser_gradient_direction',
                'dispenser_form_color',
                'dispenser_text_color',
            ),
            'description': 'Configure the look and feel of the Token Dispenser tablet.'
        }),
    )

    def has_add_permission(self, request):
        # We only want one SystemConfig, hide add if one already exists
        if self.model.objects.exists():
            return False
        return super().has_add_permission(request)

@admin.register(QueueHistory)
class QueueHistoryAdmin(admin.ModelAdmin):
    list_display = ('reset_at', 'total_issued', 'served', 'pending', 'avg_wait_minutes')
    list_filter = ('reset_at',)
    readonly_fields = ('reset_at', 'total_issued', 'served', 'pending', 'avg_wait_minutes')
    
    def has_add_permission(self, request):
        return False
        
    def has_change_permission(self, request, obj=None):
        return False
