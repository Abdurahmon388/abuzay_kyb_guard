from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from kyb.models import AuditLog, BusinessApplication
from kyb.serializers import (
    AuditLogSerializer,
    BusinessApplicationCreateSerializer,
    BusinessApplicationDetailSerializer,
    ManualDecisionSerializer,
)
from kyb.services.risk_engine import run_kyb_screening


class BusinessApplicationCreateView(APIView):
    @extend_schema(
        request=BusinessApplicationCreateSerializer,
        responses={201: BusinessApplicationDetailSerializer, 200: BusinessApplicationDetailSerializer},
        parameters=[
            OpenApiParameter(
                name='Idempotency-Key',
                type=str,
                location=OpenApiParameter.HEADER,
                required=True,
                description='Dublikat so‘rovlarni oldini olish uchun unikal kalit (masalan: req-001)',
            )
        ],
    )
    def post(self, request):
        idempotency_key = request.headers.get('Idempotency-Key')
        if not idempotency_key:
            return Response(
                {'error': 'Idempotency-Key headeri majburiy.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Agar bu kalit bilan ariza oldin yuborilgan bo'lsa — yangisini yaratmasdan eskisini qaytaramiz
        existing_app = BusinessApplication.objects.filter(idempotency_key=idempotency_key).first()
        if existing_app:
            serializer = BusinessApplicationDetailSerializer(existing_app)
            return Response(serializer.data, status=status.HTTP_200_OK)

        serializer = BusinessApplicationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            application = serializer.save(idempotency_key=idempotency_key)
            AuditLog.objects.create(
                application=application,
                action='APPLICATION_CREATED',
                actor='API_CLIENT',
                metadata={'idempotency_key': idempotency_key},
            )
            application = run_kyb_screening(application)

        output_serializer = BusinessApplicationDetailSerializer(application)
        return Response(output_serializer.data, status=status.HTTP_201_CREATED)


class BusinessApplicationDetailView(APIView):
    @extend_schema(responses={200: BusinessApplicationDetailSerializer})
    def get(self, request, pk):
        application = get_object_or_404(BusinessApplication, pk=pk)
        serializer = BusinessApplicationDetailSerializer(application)
        return Response(serializer.data, status=status.HTTP_200_OK)


class ManualDecisionView(APIView):
    @extend_schema(
        request=ManualDecisionSerializer,
        responses={200: BusinessApplicationDetailSerializer},
    )
    def patch(self, request, pk):
        application = get_object_or_404(BusinessApplication, pk=pk)

        if application.status != BusinessApplication.Status.MANUAL_REVIEW:
            return Response(
                {'error': 'Faqat MANUAL_REVIEW holatidagi arizalarga qo‘lda qaror qabul qilish mumkin.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = ManualDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_status = serializer.validated_data['status']
        actor = serializer.validated_data['actor']
        comment = serializer.validated_data['comment']

        with transaction.atomic():
            application.status = new_status
            application.save(update_fields=['status', 'updated_at'])

            AuditLog.objects.create(
                application=application,
                action=f'MANUAL_DECISION_{new_status}',
                actor=actor,
                metadata={'comment': comment},
            )

        return Response(BusinessApplicationDetailSerializer(application).data, status=status.HTTP_200_OK)


class ApplicationAuditLogsView(APIView):
    @extend_schema(responses={200: AuditLogSerializer(many=True)})
    def get(self, request, pk):
        application = get_object_or_404(BusinessApplication, pk=pk)
        logs = application.audit_logs.all()
        serializer = AuditLogSerializer(logs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
# Create your views here.
