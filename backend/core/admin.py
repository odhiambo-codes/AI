from django.contrib import admin
from .models import Plan, Subscription, DailyUsage, Conversation, ChatMessage

@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "price_kes", "daily_message_limit", "is_active")
    list_editable = ("price_kes", "daily_message_limit", "is_active")
    search_fields = ("name", "code")

@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("user", "plan", "status", "started_at", "expires_at")
    list_filter = ("plan", "status")
    search_fields = ("user__username", "user__email")

@admin.register(DailyUsage)
class DailyUsageAdmin(admin.ModelAdmin):
    list_display = ("user", "date", "message_count")
    list_filter = ("date",)
    search_fields = ("user__username", "user__email")

class ChatMessageInline(admin.TabularInline):
    model = ChatMessage
    extra = 0
    readonly_fields = ("role", "content", "created_at")
    can_delete = False

@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "created_at", "updated_at")
    search_fields = ("title", "user__username", "user__email")
    inlines = [ChatMessageInline]
