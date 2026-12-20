from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = [
        ('passenger', 'Passenger'),
        ('staff', 'Staff'),
        ('admin', 'Admin'),
    ]

    full_name = models.CharField(max_length=150, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='passenger')

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = 'admin'
        elif self.is_staff:
            self.role = 'staff'
        else:
            self.role = 'passenger'
        super().save(*args, **kwargs)

    def get_full_name(self):
        return self.full_name.strip() or super().get_full_name()