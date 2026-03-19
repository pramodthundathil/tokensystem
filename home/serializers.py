from rest_framework import serializers
from .models import SystemConfig, Token

class SystemConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemConfig
        fields = '__all__'

class TokenSerializer(serializers.ModelSerializer):
    counter_name = serializers.CharField(source='counter.username', read_only=True)
    class Meta:
        model = Token
        fields = ['id', 'token_number', 'status', 'counter', 'counter_name', 'created_at', 'called_at']
