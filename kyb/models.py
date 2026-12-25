

# Create your models here.
import uuid
from django.db import models
from django.core.exceptions import ValidationError


class BusinessApplication(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        APPROVED = 'APPROVED', 'Approved'
        MANUAL_REVIEW = 'MANUAL_REVIEW', 'Manual Review'
        REJECTED = 'REJECTED', 'Rejected'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company_name = models.CharField(max_length=255)
    registration_number = models.CharField(max_length=100, db_index=True)
    country_code = models.CharField(max_length=2, help_text="ISO 2-letter code, masalan: UZ, US, RU")
    owner_full_name = models.CharField(max_length=255)
    annual_turnover_usd = models.DecimalField(max_digits=15, decimal_places=2)

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    risk_score = models.IntegerField(default=0)
    idempotency_key = models.CharField(max_length=255, unique=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.company_name} ({self.status} - {self.risk_score})"


class SanctionEntity(models.Model):
    class EntityType(models.TextChoices):
        INDIVIDUAL = 'INDIVIDUAL', 'Individual'
        COMPANY = 'COMPANY', 'Company'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, db_index=True)
    entity_type = models.CharField(max_length=20, choices=EntityType.choices)
    reason = models.TextField(blank=True)

    def __str__(self):
        return f"{self.name} [{self.entity_type}]"


class ScreeningResult(models.Model):
    class CheckType(models.TextChoices):
        SANCTIONS = 'SANCTIONS', 'Sanctions Screening'
        HIGH_RISK_COUNTRY = 'HIGH_RISK_COUNTRY', 'High-Risk Country'
        TURNOVER_ANOMALY = 'TURNOVER_ANOMALY', 'Turnover Anomaly'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(
        BusinessApplication,
        on_delete=models.CASCADE,
        related_name='screening_results'
    )
    check_type = models.CharField(max_length=30, choices=CheckType.choices)
    matched_entity = models.CharField(max_length=255, null=True, blank=True)
    similarity_score = models.FloatField(default=0.0)
    passed = models.BooleanField(default=True)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.application.company_name} - {self.check_type} ({'PASS' if self.passed else 'FAIL'})"


class AuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(
        BusinessApplication,
        on_delete=models.CASCADE,
        related_name='audit_logs'
    )
    action = models.CharField(max_length=100)
    actor = models.CharField(max_length=150, default='SYSTEM')
    metadata = models.JSONField(default=dict, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def save(self, *args, **kwargs):
        # Compliance talabi: AuditLog ni o'zgartirish mumkin emas, faqat yangi yozuv qo'shiladi
        if not self._state.adding:
            raise ValidationError("AuditLog yozuvlarini o'zgartirish taqiqlangan (immutable).")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("AuditLog yozuvlarini o'chirish taqiqlangan.")

    def __str__(self):
        return f"[{self.timestamp:%Y-%m-%d %H:%M}] {self.action} by {self.actor}"