from django.core.management.base import BaseCommand
from core.models import Plan

class Command(BaseCommand):
    help = "Create or update the initial NEXORA subscription plans."

    def handle(self, *args, **options):
        plans = [
            ("NEXORA FREE", "free", 0, 15, "Explore NEXORA AI with a daily message allowance.", 0),
            ("NEXORA PLUS", "plus", 499, 200, "For everyday learning and productivity.", 1),
            ("NEXORA PRO", "pro", 1499, 600, "For developers and professionals.", 2),
            ("NEXORA ELITE", "elite", 2999, 1500, "For high-usage power users.", 3),
        ]
        for name, code, price, limit, description, order in plans:
            Plan.objects.update_or_create(
                code=code,
                defaults={"name": name, "price_kes": price, "daily_message_limit": limit,
                          "description": description, "sort_order": order, "is_active": True}
            )
        self.stdout.write(self.style.SUCCESS("NEXORA plans are ready."))
