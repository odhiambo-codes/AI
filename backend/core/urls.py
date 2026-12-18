
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    RegisterView,
    LoginView,
    LogoutView,
    MeView,
    PlanListView,
    PlanUpgradeView,
    UsageView,
    ChatView,
    RegenerateChatView,
    ConversationViewSet,
    admin_summary,
    admin_users,
    admin_user_status,
    admin_subscriptions,
    admin_subscription_status,
    admin_usage,
)

router = DefaultRouter()
router.register(
    "conversations",
    ConversationViewSet,
    basename="conversation",
)

urlpatterns = [
    path("auth/register/", RegisterView.as_view()),
    path("auth/upgrade-plan/", PlanUpgradeView.as_view()),
    path("auth/login/", LoginView.as_view()),
    path("auth/logout/", LogoutView.as_view()),
    path("auth/me/", MeView.as_view()),

    path("plans/", PlanListView.as_view()),
    path("usage/", UsageView.as_view()),

    path("chat/", ChatView.as_view()),
    path("chat/regenerate/", RegenerateChatView.as_view()),

    path("admin/summary/", admin_summary),
    path("admin/users/", admin_users),
path("admin/users/<int:user_id>/status/", admin_user_status),
path("admin/subscriptions/", admin_subscriptions),
path("admin/subscriptions/<int:subscription_id>/status/", admin_subscription_status),
path("admin/usage/", admin_usage),

    path("", include(router.urls)),
]
