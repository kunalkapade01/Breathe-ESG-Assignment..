from rest_framework import viewsets
from tenants.models import Tenant, PlantCodeMapping
from tenants.serializers import TenantSerializer, PlantCodeMappingSerializer

class TenantViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TenantSerializer

    def get_queryset(self):
        # Users only see their own tenant in tenant details
        if self.request.user.tenant:
            return Tenant.objects.filter(id=self.request.user.tenant.id)
        return Tenant.objects.none()

class PlantCodeMappingViewSet(viewsets.ModelViewSet):
    serializer_class = PlantCodeMappingSerializer

    def get_queryset(self):
        if self.request.user.tenant:
            return PlantCodeMapping.objects.filter(tenant=self.request.user.tenant)
        return PlantCodeMapping.objects.none()

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.user.tenant)
