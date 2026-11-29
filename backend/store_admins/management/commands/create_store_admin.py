from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from clients.models import Client

from ...models import StoreAdmin


class Command(BaseCommand):
    help = "Create an active store owner who can sign in with an email OTP."

    def add_arguments(self, parser):
        parser.add_argument("--client", type=int, required=True, help="Client id")
        parser.add_argument("--email", required=True)
        parser.add_argument("--name", required=True)

    def handle(self, *args, **options):
        client = Client.objects.filter(id=options["client"]).first()

        if not client:
            raise CommandError(f"Client {options['client']} does not exist.")

        admin = StoreAdmin(
            client=client,
            # Login looks emails up in lower case.
            email=options["email"].strip().lower(),
            name=options["name"].strip(),
            role=StoreAdmin.Role.OWNER,
            status=StoreAdmin.Status.ACTIVE,
        )

        try:
            # details defaults to {}, which full_clean treats as blank.
            admin.full_clean(exclude=["details"])
        except ValidationError as exc:
            raise CommandError("; ".join(exc.messages))

        admin.save()

        self.stdout.write(
            self.style.SUCCESS(
                f"Created store owner {admin.email} for {client.name} (id {admin.id})."
            )
        )
