from django.urls import path, include
from rest_framework.routers import DefaultRouter
from records.views import EmissionRecordViewSet, ValidationFlagViewSet

router = DefaultRouter()
router.register('flags', ValidationFlagViewSet, basename='validation-flag')
router.register('', EmissionRecordViewSet, basename='emission-record')

urlpatterns = [
    path('', include(router.urls)),
]
