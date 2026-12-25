from django.urls import path
from kyb.views import (
    ApplicationAuditLogsView,
    BusinessApplicationCreateView,
    BusinessApplicationDetailView,
    ManualDecisionView,
)

urlpatterns = [
    path('kyb/applications/', BusinessApplicationCreateView.as_view(), name='kyb-create'),
    path('kyb/applications/<uuid:pk>/', BusinessApplicationDetailView.as_view(), name='kyb-detail'),
    path('kyb/applications/<uuid:pk>/decision/', ManualDecisionView.as_view(), name='kyb-decision'),
    path('kyb/applications/<uuid:pk>/audit-logs/', ApplicationAuditLogsView.as_view(), name='kyb-audit-logs'),
]