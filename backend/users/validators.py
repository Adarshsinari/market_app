from django.core.validators import RegexValidator

phone_validator = RegexValidator(
    r"^\+?\d{7,15}$",
    "Enter a phone number with 7 to 15 digits, optionally starting with +.",
)

pincode_validator = RegexValidator(r"^\d{6}$", "Enter a 6-digit pincode.")
