from django.urls import path, include
from rest_framework.routers import DefaultRouter
from ingestion.views import DataSourceViewSet, IngestionBatchViewSet, FileUploadView, IngestionBatchErrorsView

router = DefaultRouter()
router.register('sources', DataSourceViewSet, basename='data-source')
router.register('batches', IngestionBatchViewSet, basename='ingestion-batch')

urlpatterns = [
    path('upload/', FileUploadView.as_view(), name='file-upload'),
    path('batches/<uuid:batch_id>/errors/', IngestionBatchErrorsView.as_view(), name='batch-errors'),
    path('', include(router.urls)),
]
