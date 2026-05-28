from rest_framework import viewsets
from audit.models import AuditLog
from audit.serializers import AuditLogSerializer

class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer

    def get_queryset(self):
        if self.request.user.tenant:
            return AuditLog.objects.filter(tenant=self.request.user.tenant).order_by('-timestamp')
        return AuditLog.objects.none()
