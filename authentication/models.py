from django.db import models
from django.contrib.auth.models import User
import pyotp
from django.utils import timezone
from datetime import timedelta

class UserMFA(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    secret_key = models.CharField(max_length=32, blank=True, null=True)

    # --- For Email PIN login ---
    temp_pin = models.CharField(max_length=6, blank=True, null=True)
    pin_expires_at = models.DateTimeField(blank=True, null=True)

    def generate_secret(self):
        """Generate and save a new secret key for Google Authenticator"""
        if not self.secret_key:
            self.secret_key = pyotp.random_base32()
            self.save()
        return self.secret_key

    def get_totp_uri(self):
        """Return provisioning URI for Google Authenticator"""
        secret = self.generate_secret()
        return pyotp.totp.TOTP(secret).provisioning_uri(
            name=self.user.email,
            issuer_name="Barangay System"
        )

    def set_temp_pin(self, pin, expiry_minutes=5):
        """Store a temporary PIN with expiry"""
        self.temp_pin = pin
        self.pin_expires_at = timezone.now() + timedelta(minutes=expiry_minutes)
        self.save()

    def verify_temp_pin(self, pin):
        """Check if a PIN is correct and not expired"""
        if (
            self.temp_pin
            and self.pin_expires_at
            and timezone.now() < self.pin_expires_at
            and self.temp_pin == pin
        ):
            self.temp_pin = None
            self.pin_expires_at = None
            self.save()
            return True
        return False
