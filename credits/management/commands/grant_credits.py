from django.core.management.base import BaseCommand, CommandError

from credits import services
from credits.exceptions import CreditError


class Command(BaseCommand):
    help = "Add (or remove, with a negative number) credits for a Supabase user id."

    def add_arguments(self, parser):
        parser.add_argument("user_id", help="Supabase user UUID")
        parser.add_argument("amount", type=int)
        parser.add_argument("--reason", default="Manual adjustment")

    def handle(self, *args, **opts):
        try:
            txn = services.adjust_credits(opts["user_id"], opts["amount"], opts["reason"])
        except (CreditError, ValueError) as exc:
            raise CommandError(str(exc))
        self.stdout.write(self.style.SUCCESS(f"Done. New balance: {txn.balance_after}"))
