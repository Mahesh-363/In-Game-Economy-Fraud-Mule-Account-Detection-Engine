from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    TransactionIngestView, DashboardMetricsView, MuleNetworkGraphView,
    CaseTriageViewSet, SecurityAuditLogViewSet, FraudSimulationView
)

router = DefaultRouter()
router.register(r'dashboard/cases', CaseTriageViewSet, basename='case-triage')
router.register(r'dashboard/audit-logs', SecurityAuditLogViewSet, basename='audit-log')

urlpatterns = [
    path('', include(router.urls)),
    path('transactions/ingest/', TransactionIngestView.as_view(), name='transaction-ingest'),
    path('dashboard/metrics/', DashboardMetricsView.as_view(), name='dashboard-metrics'),
    path('dashboard/graph/', MuleNetworkGraphView.as_view(), name='dashboard-graph'),
    path('simulate/', FraudSimulationView.as_view(), name='fraud-simulate'),
]
