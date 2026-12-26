from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from clients.models import Client

from ...models import StoreAdmin


class Command(BaseCommand):
    help = (
        "Create the one super user. They sign in with an email OTP on the "
        "domain of the platform client (PLATFORM_CLIENT_ID)."
    )

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)
        parser.add_argument("--name", required=True)

    def handle(self, *args, **options):
        client = Client.objects.filter(id=settings.PLATFORM_CLIENT_ID).first()

        if not client:
            raise CommandError(
                f"Platform client {settings.PLATFORM_CLIENT_ID} does not exist."
            )

        admin = StoreAdmin(
            client=client,
            email=options["email"].strip().lower(),
            name=options["name"].strip(),
            role=StoreAdmin.Role.SUPER_USER,
            status=StoreAdmin.Status.ACTIVE,
        )

        try:
            admin.full_clean(exclude=["details"])
        except ValidationError as exc:
            raise CommandError("; ".join(exc.messages))

        admin.save()

        self.stdout.write(
            self.style.SUCCESS(
                f"Created super user {admin.email} on {client.domain} (id {admin.id})."
            )
        )
