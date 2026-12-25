
from rest_framework import serializers
from kyb.models import AuditLog, BusinessApplication, ScreeningResult


class ScreeningResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = ScreeningResult
        fields = [
            'id',
            'check_type',
            'matched_entity',
            'similarity_score',
            'passed',
            'details',
            'created_at',
        ]


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = ['id', 'action', 'actor', 'metadata', 'timestamp']


class BusinessApplicationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessApplication
        fields = [
            'company_name',
            'registration_number',
            'country_code',
            'owner_full_name',
            'annual_turnover_usd',
        ]


class BusinessApplicationDetailSerializer(serializers.ModelSerializer):
    screening_results = ScreeningResultSerializer(many=True, read_only=True)

    class Meta:
        model = BusinessApplication
        fields = [
            'id',
            'company_name',
            'registration_number',
            'country_code',
            'owner_full_name',
            'annual_turnover_usd',
            'status',
            'risk_score',
            'idempotency_key',
            'screening_results',
            'created_at',
            'updated_at',
        ]


class ManualDecisionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[
            BusinessApplication.Status.APPROVED,
            BusinessApplication.Status.REJECTED,
        ]
    )
    comment = serializers.CharField(required=False, allow_blank=True, default='')
    actor = serializers.CharField(required=False, default='COMPLIANCE_OFFICER')