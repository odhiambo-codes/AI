
from django.contrib.auth import get_user_model, password_validation
from rest_framework import serializers

from .models import (
    Plan,
    Subscription,
    Conversation,
    ChatMessage,
    DailyUsage,
)

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = (
            "username",
            "email",
            "password",
            "first_name",
            "last_name",
        )

    def validate_password(self, value):
        password_validation.validate_password(value)
        return value

    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)

        free_plan, _ = Plan.objects.get_or_create(
            code="free",
            defaults={
                "name": "NEXORA FREE",
                "price_kes": 0,
                "daily_message_limit": 15,
                "sort_order": 0,
            },
        )

        Subscription.objects.create(
            user=user,
            plan=free_plan,
        )

        return user


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "is_staff",
        )
        read_only_fields = fields


class PlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plan
        fields = (
            "id",
            "name",
            "code",
            "description",
            "price_kes",
            "daily_message_limit",
        )


class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatMessage
        fields = (
            "id",
            "role",
            "content",
            "created_at",
        )


class ConversationSerializer(serializers.ModelSerializer):
    messages = ChatMessageSerializer(many=True, read_only=True)

    class Meta:
        model = Conversation
        fields = (
            "id",
            "title",
            "created_at",
            "updated_at",
            "messages",
        )
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "messages",
        )

    def validate_title(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Conversation title cannot be empty."
            )

        if len(value) > 160:
            raise serializers.ValidationError(
                "Conversation title cannot exceed 160 characters."
            )

        return value


class UsageSerializer(serializers.Serializer):
    used = serializers.IntegerField()
    limit = serializers.IntegerField()
    remaining = serializers.IntegerField()
    plan = serializers.CharField()
class AdminUserSerializer(serializers.ModelSerializer):
    date_joined = serializers.DateTimeField(read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "date_joined",
            "is_active",
            "is_staff",
        )
        read_only_fields = fields