from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from kyb.models import AuditLog, BusinessApplication, SanctionEntity


class KYBApiTests(APITestCase):
    def setUp(self):
        self.create_url = reverse('kyb-create')
        SanctionEntity.objects.create(
            name='Shadow Trade LLC',
            entity_type=SanctionEntity.EntityType.COMPANY,
            reason='Mock money laundering sanctions',
        )

    def test_clean_company_is_approved(self):
        payload = {
            'company_name': 'Green Leaf Tech',
            'registration_number': 'GL-1001',
            'country_code': 'UZ',
            'owner_full_name': 'Aziz Karimov',
            'annual_turnover_usd': '200000.00',
        }
        response = self.client.post(
            self.create_url,
            data=payload,
            format='json',
            HTTP_IDEMPOTENCY_KEY='key-clean-1',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], BusinessApplication.Status.APPROVED)
        self.assertEqual(response.data['risk_score'], 0)
        self.assertEqual(AuditLog.objects.count(), 2)

    def test_sanctioned_company_is_rejected(self):
        payload = {
            'company_name': 'Shadow Trade Ltd',
            'registration_number': 'ST-9988',
            'country_code': 'UZ',
            'owner_full_name': 'Ali Valiyev',
            'annual_turnover_usd': '500000.00',
        }
        response = self.client.post(
            self.create_url,
            data=payload,
            format='json',
            HTTP_IDEMPOTENCY_KEY='key-sanction-1',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], BusinessApplication.Status.REJECTED)
        self.assertGreaterEqual(response.data['risk_score'], 70)

    def test_idempotency_prevents_duplicates(self):
        payload = {
            'company_name': 'Green Leaf Tech',
            'registration_number': 'GL-1002',
            'country_code': 'UZ',
            'owner_full_name': 'Aziz Karimov',
            'annual_turnover_usd': '100000.00',
        }
        first = self.client.post(
            self.create_url,
            data=payload,
            format='json',
            HTTP_IDEMPOTENCY_KEY='key-dup-1',
        )
        second = self.client.post(
            self.create_url,
            data=payload,
            format='json',
            HTTP_IDEMPOTENCY_KEY='key-dup-1',
        )
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertEqual(first.data['id'], second.data['id'])
        self.assertEqual(BusinessApplication.objects.count(), 1)

    def test_manual_review_decision_flow(self):
        payload = {
            'company_name': 'Borderline Trade Co',
            'registration_number': 'BT-777',
            'country_code': 'IR',  # High-risk country (+35 ball -> MANUAL_REVIEW)
            'owner_full_name': 'Sardor Olimov',
            'annual_turnover_usd': '300000.00',
        }
        create_res = self.client.post(
            self.create_url,
            data=payload,
            format='json',
            HTTP_IDEMPOTENCY_KEY='key-manual-1',
        )
        self.assertEqual(create_res.data['status'], BusinessApplication.Status.MANUAL_REVIEW)

        app_id = create_res.data['id']
        decision_url = reverse('kyb-decision', kwargs={'pk': app_id})
        decision_res = self.client.patch(
            decision_url,
            data={'status': 'APPROVED', 'comment': 'Verified manually'},
            format='json',
        )
        self.assertEqual(decision_res.status_code, status.HTTP_200_OK)
        self.assertEqual(decision_res.data['status'], BusinessApplication.Status.APPROVED)
# Create your tests here.
