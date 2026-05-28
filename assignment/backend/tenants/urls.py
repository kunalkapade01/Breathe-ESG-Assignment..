from django.urls import path, include
from rest_framework.routers import DefaultRouter
from tenants.views import TenantViewSet, PlantCodeMappingViewSet

router = DefaultRouter()
router.register('plants', PlantCodeMappingViewSet, basename='plant-code')
router.register('', TenantViewSet, basename='tenant')

urlpatterns = [
    path('', include(router.urls)),
]
