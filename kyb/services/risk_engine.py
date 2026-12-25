from decimal import Decimal
from django.db import transaction
from rapidfuzz import fuzz

from kyb.models import (
    AuditLog,
    BusinessApplication,
    SanctionEntity,
    ScreeningResult,
)

# Yuqori xavfli davlatlar ro'yxati (test uchun misol)
HIGH_RISK_COUNTRIES = {'KP', 'IR', 'SY', 'MM'}
TURNOVER_THRESHOLD_USD = Decimal('10000000.00')  # $10 mln dan yuqori bo'lsa anomaliya


def _find_best_sanction_match(name: str, entity_type: str):
    """
    Berilgan ism yoki kompaniya nomini SanctionEntity bazasidan
    fuzzy matching (o'xshashlik foizi) orqali qidiradi.
    """
    entities = SanctionEntity.objects.filter(entity_type=entity_type)
    best_entity = None
    best_score = 0.0

    for entity in entities:
        score = fuzz.token_sort_ratio(name.lower(), entity.name.lower())
        if score > best_score:
            best_score = score
            best_entity = entity

    return best_entity, round(best_score, 2)


@transaction.atomic
def run_kyb_screening(application: BusinessApplication) -> BusinessApplication:
    """
    Asosiy KYB va Antifraud tekshiruv dvigateli.
    Barcha tekshiruvlar bitta transaction.atomic() ichida bajariladi.
    """
    total_risk_score = 0

    # 1. Sanctions Screening (egasi va kompaniya nomi bo'yicha)
    owner_match, owner_score = _find_best_sanction_match(
        application.owner_full_name, SanctionEntity.EntityType.INDIVIDUAL
    )
    company_match, company_score = _find_best_sanction_match(
        application.company_name, SanctionEntity.EntityType.COMPANY
    )

    if owner_score >= company_score:
        top_entity, top_score, target = owner_match, owner_score, 'owner'
    else:
        top_entity, top_score, target = company_match, company_score, 'company'

    sanctions_passed = True
    if top_score >= 85:
        total_risk_score += 80
        sanctions_passed = False
    elif top_score >= 70:
        total_risk_score += 40
        sanctions_passed = False

    ScreeningResult.objects.create(
        application=application,
        check_type=ScreeningResult.CheckType.SANCTIONS,
        matched_entity=top_entity.name if top_entity and top_score >= 70 else None,
        similarity_score=top_score,
        passed=sanctions_passed,
        details={
            'checked_target': target,
            'reason': top_entity.reason if top_entity and top_score >= 70 else 'No significant match',
        },
    )

    # 2. High-Risk Country Check
    country_code = application.country_code.upper()
    is_high_risk_country = country_code in HIGH_RISK_COUNTRIES
    if is_high_risk_country:
        total_risk_score += 35

    ScreeningResult.objects.create(
        application=application,
        check_type=ScreeningResult.CheckType.HIGH_RISK_COUNTRY,
        passed=not is_high_risk_country,
        details={
            'country_code': country_code,
            'flagged': is_high_risk_country,
        },
    )

    # 3. Turnover Anomaly Check
    is_turnover_anomaly = application.annual_turnover_usd > TURNOVER_THRESHOLD_USD
    if is_turnover_anomaly:
        total_risk_score += 25

    ScreeningResult.objects.create(
        application=application,
        check_type=ScreeningResult.CheckType.TURNOVER_ANOMALY,
        passed=not is_turnover_anomaly,
        details={
            'annual_turnover_usd': str(application.annual_turnover_usd),
            'threshold_usd': str(TURNOVER_THRESHOLD_USD),
        },
    )

    # Yakuniy ballni 100 bilan chegaralash
    final_score = min(total_risk_score, 100)

    # Decision Matrix
    if final_score >= 70:
        new_status = BusinessApplication.Status.REJECTED
    elif final_score >= 30:
        new_status = BusinessApplication.Status.MANUAL_REVIEW
    else:
        new_status = BusinessApplication.Status.APPROVED

    application.risk_score = final_score
    application.status = new_status
    application.save(update_fields=['risk_score', 'status', 'updated_at'])

    # O'chmas AuditLog yozish
    AuditLog.objects.create(
        application=application,
        action=f'AUTO_SCREENING_{new_status}',
        actor='SYSTEM',
        metadata={
            'risk_score': final_score,
            'status': new_status,
        },
    )

    return application