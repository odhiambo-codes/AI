
from django.contrib.auth import authenticate, get_user_model
from django.db import transaction
from django.utils import timezone

from rest_framework import status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import (
    api_view,
    permission_classes,
    throttle_classes,
)
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
class LoginRateThrottle(AnonRateThrottle):
    scope = "login"


class RegisterRateThrottle(AnonRateThrottle):
    scope = "register"


class ChatRateThrottle(UserRateThrottle):
    scope = "chat"

from .models import (
    Plan,
    Subscription,
    DailyUsage,
    Conversation,
    ChatMessage,
)

from .serializers import (
    RegisterSerializer,
    UserSerializer,
    PlanSerializer,
    ConversationSerializer,
    UsageSerializer,
    AdminUserSerializer,
)

from .ai import generate_reply

User = get_user_model()


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [RegisterRateThrottle]
    

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)

        return Response(
            {
                "token": token.key,
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        identity = (
            request.data.get("username")
            or request.data.get("email")
        )

        password = request.data.get("password")

        user = authenticate(
            request,
            username=identity,
            password=password,
        )

        if user is None and identity:
            try:
                candidate = User.objects.get(
                    email__iexact=identity
                )

                user = authenticate(
                    request,
                    username=candidate.get_username(),
                    password=password,
                )

            except User.DoesNotExist:
                pass

        if user is None:
            return Response(
                {
                    "detail": "Invalid username/email or password."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        token, _ = Token.objects.get_or_create(user=user)

        return Response({
            "token": token.key,
            "user": UserSerializer(user).data,
        })
    


class LogoutView(APIView):
    throttle_classes = [UserRateThrottle]
    def post(self, request):
        request.auth.delete()

        return Response({
            "detail": "Logged out."
        })


class MeView(APIView):
    def get(self, request):
        return Response(
            UserSerializer(request.user).data
        )


class PlanListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        plans = Plan.objects.filter(is_active=True)

        return Response(
            PlanSerializer(plans, many=True).data
        )


class PlanUpgradeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        plan_code = request.data.get("plan_code")

        if not plan_code:
            return Response(
                {"detail": "Please select a plan."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        plan = Plan.objects.filter(
            code=plan_code,
            is_active=True,
        ).first()

        if not plan:
            return Response(
                {"detail": "Selected plan is unavailable."},
                status=status.HTTP_404_NOT_FOUND,
            )

        with transaction.atomic():
            subscription, created = (
                Subscription.objects.get_or_create(
                    user=request.user,
                    defaults={"plan": plan},
                )
            )

            if not created:
                subscription.plan = plan
                subscription.status = "active"
                subscription.started_at = timezone.now()
                subscription.expires_at = None

                subscription.save()

        return Response({
            "detail": f"Successfully switched to {plan.name}.",
            "subscription": PlanSerializer(plan).data,
        })


class UsageView(APIView):
    def get(self, request):
        subscription = getattr(
            request.user,
            "subscription",
            None,
        )

        plan = (
            subscription.plan
            if subscription and subscription.status == "active"
            else Plan.objects.filter(code="free").first()
        )

        limit = (
            plan.daily_message_limit
            if plan
            else 15
        )

        usage, _ = DailyUsage.objects.get_or_create(
            user=request.user,
            date=timezone.localdate(),
        )

        return Response(
            UsageSerializer({
                "used": usage.message_count,
                "limit": limit,
                "remaining": max(
                    0,
                    limit - usage.message_count,
                ),
                "plan": plan.name if plan else "NEXORA FREE",
            }).data
        )


class ConversationViewSet(viewsets.ModelViewSet):
    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = (
            Conversation.objects
            .filter(user=self.request.user)
            .prefetch_related("messages")
        )

        search_query = self.request.query_params.get("search")

        if search_query:
            queryset = queryset.filter(
                title__icontains=search_query.strip()
            )

        return queryset

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_update(self, serializer):
        serializer.save(user=self.request.user)


class ChatView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ChatRateThrottle]

    def post(self, request):
        message = str(
            request.data.get("message", "")
        ).strip()

        conversation_id = request.data.get(
            "conversation_id"
        )

        if not message:
            return Response(
                {"detail": "Message cannot be empty."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if len(message) > 12000:
            return Response(
                {
                    "detail": (
                        "Message is too long "
                        "(maximum 12,000 characters)."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        subscription = getattr(
            request.user,
            "subscription",
            None,
        )

        plan = (
            subscription.plan
            if subscription and subscription.status == "active"
            else Plan.objects.filter(code="free").first()
        )

        limit = (
            plan.daily_message_limit
            if plan
            else 15
        )

        with transaction.atomic():
            usage, _ = DailyUsage.objects.select_for_update().get_or_create(
                user=request.user,
                date=timezone.localdate(),
            )

            if usage.message_count >= limit:
                return Response(
                    {
                        "detail": (
                            "Daily message limit reached. "
                            "Upgrade your plan or try again "
                            "after the daily reset."
                        ),
                        "used": usage.message_count,
                        "limit": limit,
                    },
                    status=status.HTTP_429_TOO_MANY_REQUESTS,
                )

            if conversation_id:
                try:
                    conversation = Conversation.objects.get(
                        id=conversation_id,
                        user=request.user,
                    )

                except Conversation.DoesNotExist:
                    return Response(
                        {"detail": "Conversation not found."},
                        status=status.HTTP_404_NOT_FOUND,
                    )

            else:
                conversation = Conversation.objects.create(
                    user=request.user,
                    title=message[:55],
                )

            user_message = ChatMessage.objects.create(
                conversation=conversation,
                role="user",
                content=message,
            )

            usage.message_count += 1

            usage.save(
                update_fields=["message_count"]
            )

        history = list(
            conversation.messages.all()
        )

        try:
            reply = generate_reply(
                history[-20:]
            )

        except RuntimeError as exc:
            with transaction.atomic():
                user_message.delete()

                usage = DailyUsage.objects.select_for_update().get(
                    user=request.user,
                    date=timezone.localdate(),
                )

                usage.message_count = max(
                    0,
                    usage.message_count - 1,
                )

                usage.save(
                    update_fields=["message_count"]
                )

                if not conversation.messages.exists():
                    conversation.delete()

            return Response(
                {"detail": str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        assistant_message = ChatMessage.objects.create(
            conversation=conversation,
            role="assistant",
            content=reply,
        )

        conversation.save(
            update_fields=["updated_at"]
        )

        usage.refresh_from_db()

        return Response({
            "conversation_id": conversation.id,

            "user_message": {
                "id": user_message.id,
                "role": "user",
                "content": user_message.content,
            },

            "assistant_message": {
                "id": assistant_message.id,
                "role": "assistant",
                "content": assistant_message.content,
            },

            "usage": {
                "used": usage.message_count,
                "limit": limit,
                "remaining": max(
                    0,
                    limit - usage.message_count,
                ),
            },
        })


class RegenerateChatView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        conversation_id = request.data.get(
            "conversation_id"
        )

        if not conversation_id:
            return Response(
                {"detail": "Conversation ID is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            conversation = Conversation.objects.get(
                id=conversation_id,
                user=request.user,
            )

        except Conversation.DoesNotExist:
            return Response(
                {"detail": "Conversation not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        last_message = (
            conversation.messages
            .order_by("-created_at", "-id")
            .first()
        )

        if (
            not last_message
            or last_message.role != "assistant"
        ):
            return Response(
                {
                    "detail": (
                        "There is no assistant response "
                        "to regenerate."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        subscription = getattr(
            request.user,
            "subscription",
            None,
        )

        plan = (
            subscription.plan
            if subscription and subscription.status == "active"
            else Plan.objects.filter(code="free").first()
        )

        limit = (
            plan.daily_message_limit
            if plan
            else 15
        )

        usage, _ = DailyUsage.objects.get_or_create(
            user=request.user,
            date=timezone.localdate(),
        )

        if usage.message_count >= limit:
            return Response(
                {
                    "detail": (
                        "Daily message limit reached. "
                        "Upgrade your plan or try again "
                        "after the daily reset."
                    ),
                    "used": usage.message_count,
                    "limit": limit,
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        history = list(
            conversation.messages
            .exclude(id=last_message.id)
            .order_by("created_at", "id")
        )

        if not history or history[-1].role != "user":
            return Response(
                {
                    "detail": (
                        "The conversation does not contain "
                        "a user message to answer."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            new_reply = generate_reply(
                history[-20:]
            )

        except RuntimeError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        with transaction.atomic():
            usage = DailyUsage.objects.select_for_update().get(
                user=request.user,
                date=timezone.localdate(),
            )

            if usage.message_count >= limit:
                return Response(
                    {
                        "detail": "Daily message limit reached.",
                        "used": usage.message_count,
                        "limit": limit,
                    },
                    status=status.HTTP_429_TOO_MANY_REQUESTS,
                )

            last_message.content = new_reply

            last_message.save(
                update_fields=["content"]
            )

            usage.message_count += 1

            usage.save(
                update_fields=["message_count"]
            )

            conversation.save(
                update_fields=["updated_at"]
            )

        return Response({
            "conversation_id": conversation.id,

            "assistant_message": {
                "id": last_message.id,
                "role": "assistant",
                "content": last_message.content,
            },

            "usage": {
                "used": usage.message_count,
                "limit": limit,
                "remaining": max(
                    0,
                    limit - usage.message_count,
                ),
            },
        })


@api_view(["GET"])
@permission_classes([IsAdminUser])
def admin_summary(request):
    return Response({
        "users": User.objects.count(),

        "active_subscriptions": (
            Subscription.objects.filter(
                status="active"
            ).count()
        ),

        "conversations": Conversation.objects.count(),

        "messages_today": sum(
            DailyUsage.objects.filter(
                date=timezone.localdate()
            ).values_list(
                "message_count",
                flat=True,
            )
        ),
    })

@api_view(["GET"])
@permission_classes([IsAdminUser])
def admin_users(request):
    users = User.objects.order_by("-date_joined")[:100]
    serializer = AdminUserSerializer(users, many=True)
    return Response(serializer.data)


@api_view(["PATCH"])
@permission_classes([IsAdminUser])
def admin_user_status(request, user_id):
    try:
        target_user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return Response(
            {"error": "User not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    if target_user.id == request.user.id:
        return Response(
            {"error": "You cannot change your own account status."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if target_user.is_staff or target_user.is_superuser:
        return Response(
            {"error": "Administrator accounts cannot be changed here."},
            status=status.HTTP_403_FORBIDDEN,
        )

    is_active = request.data.get("is_active")

    if not isinstance(is_active, bool):
        return Response(
            {"error": "Provide is_active as true or false."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    target_user.is_active = is_active
    target_user.save(update_fields=["is_active"])

    return Response({
        "message": "Account status updated.",
        "user": AdminUserSerializer(target_user).data,
    })


@api_view(["GET"])
@permission_classes([IsAdminUser])
def admin_subscriptions(request):
    subscriptions = (
        Subscription.objects
        .select_related("user", "plan")
        .order_by("-started_at")[:100]
    )

    data = [
        {
            "id": item.id,
            "user_id": item.user.id,
            "username": item.user.username,
            "email": item.user.email,
            "plan": item.plan.name,
            "plan_id": item.plan.id,
            "status": item.status,
            "started_at": item.started_at,
            "expires_at": item.expires_at,
        }
        for item in subscriptions
    ]

    return Response(data)


@api_view(["PATCH"])
@permission_classes([IsAdminUser])
def admin_subscription_status(request, subscription_id):
    try:
        subscription = Subscription.objects.get(id=subscription_id)
    except Subscription.DoesNotExist:
        return Response(
            {"error": "Subscription not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    new_status = request.data.get("status")
    allowed_statuses = ["active", "cancelled", "expired"]

    if new_status not in allowed_statuses:
        return Response(
            {"error": "Invalid subscription status."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    subscription.status = new_status
    subscription.save(update_fields=["status"])

    return Response({"message": "Subscription status updated."})


@api_view(["GET"])
@permission_classes([IsAdminUser])
def admin_usage(request):
    records = (
        DailyUsage.objects
        .select_related("user")
        .order_by("-date")[:100]
    )

    data = [
        {
            "id": item.id,
            "user_id": item.user.id,
            "username": item.user.username,
            "email": item.user.email,
            "date": item.date,
            "message_count": item.message_count,
        }
        for item in records
    ]

    return Response(data)
