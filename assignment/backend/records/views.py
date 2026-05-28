from django.utils import timezone
from rest_framework import viewsets, status, decorators
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from records.models import EmissionRecord, ValidationFlag
from records.serializers import EmissionRecordSerializer, ValidationFlagSerializer
from audit.models import AuditLog

class EmissionRecordViewSet(viewsets.ModelViewSet):
    serializer_class = EmissionRecordSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['scope', 'category', 'review_status', 'batch', 'is_locked']

    def get_queryset(self):
        if self.request.user.tenant:
            return EmissionRecord.objects.filter(tenant=self.request.user.tenant).prefetch_related('validation_flags')
        return EmissionRecord.objects.none()

    def perform_update(self, serializer):
        record = self.get_object()
        if record.is_locked:
            raise PermissionError("Cannot edit locked records.")
            
        old_record = EmissionRecord.objects.get(id=record.id)
        saved_record = serializer.save()
        
        # Log update details in audit log
        changed_fields = []
        for field in serializer.validated_data.keys():
            old_val = getattr(old_record, field)
            new_val = getattr(saved_record, field)
            if old_val != new_val:
                AuditLog.objects.create(
                    tenant=self.request.user.tenant,
                    record=saved_record,
                    action=AuditLog.Action.RECORD_UPDATED,
                    user=self.request.user,
                    field_changed=field,
                    old_value=str(old_val),
                    new_value=str(new_val)
                )

    @decorators.action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        record = self.get_object()
        if record.is_locked:
            return Response({"error": "Cannot approve locked records."}, status=status.HTTP_400_BAD_REQUEST)
            
        record.review_status = EmissionRecord.ReviewStatus.APPROVED
        record.reviewed_by = request.user
        record.reviewed_at = timezone.now()
        record.save()
        
        AuditLog.objects.create(
            tenant=request.user.tenant,
            record=record,
            action=AuditLog.Action.RECORD_APPROVED,
            user=request.user,
            notes=request.data.get("notes", "")
        )
        return Response(EmissionRecordSerializer(record).data)

    @decorators.action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        record = self.get_object()
        if record.is_locked:
            return Response({"error": "Cannot reject locked records."}, status=status.HTTP_400_BAD_REQUEST)
            
        notes = request.data.get("notes")
        if not notes:
            return Response({"error": "Rejection requires explanatory notes."}, status=status.HTTP_400_BAD_REQUEST)
            
        record.review_status = EmissionRecord.ReviewStatus.REJECTED
        record.reviewed_by = request.user
        record.reviewed_at = timezone.now()
        record.review_notes = notes
        record.save()
        
        AuditLog.objects.create(
            tenant=request.user.tenant,
            record=record,
            action=AuditLog.Action.RECORD_REJECTED,
            user=request.user,
            notes=notes
        )
        return Response(EmissionRecordSerializer(record).data)

    @decorators.action(detail=True, methods=['post'])
    def flag(self, request, pk=None):
        record = self.get_object()
        if record.is_locked:
            return Response({"error": "Cannot flag locked records."}, status=status.HTTP_400_BAD_REQUEST)
            
        record.review_status = EmissionRecord.ReviewStatus.FLAGGED
        record.save()
        
        AuditLog.objects.create(
            tenant=request.user.tenant,
            record=record,
            action=AuditLog.Action.RECORD_FLAGGED,
            user=request.user,
            notes=request.data.get("notes", "")
        )
        return Response(EmissionRecordSerializer(record).data)

    @decorators.action(detail=True, methods=['post'])
    def lock(self, request, pk=None):
        record = self.get_object()
        if request.user.role != 'admin':
            return Response({"error": "Only admins are authorized to lock records for audits."}, status=status.HTTP_403_FORBIDDEN)
            
        if record.review_status != EmissionRecord.ReviewStatus.APPROVED:
            return Response({"error": "Only approved records can be locked."}, status=status.HTTP_400_BAD_REQUEST)
            
        record.is_locked = True
        record.locked_by = request.user
        record.locked_at = timezone.now()
        record.save()
        
        AuditLog.objects.create(
            tenant=request.user.tenant,
            record=record,
            action=AuditLog.Action.RECORD_LOCKED,
            user=request.user
        )
        return Response(EmissionRecordSerializer(record).data)

    @decorators.action(detail=False, methods=['post'], url_path='bulk-action')
    def bulk_action(self, request):
        record_ids = request.data.get("record_ids", [])
        action = request.data.get("action")  # 'approve', 'reject', 'lock'
        notes = request.data.get("notes", "")
        
        if not record_ids or not action:
            return Response({"error": "Both 'record_ids' and 'action' are required."}, status=status.HTTP_400_BAD_REQUEST)
            
        records = self.get_queryset().filter(id__in=record_ids, is_locked=False)
        updated_count = 0
        
        for record in records:
            if action == 'approve':
                record.review_status = EmissionRecord.ReviewStatus.APPROVED
                record.reviewed_by = request.user
                record.reviewed_at = timezone.now()
                record.save()
                AuditLog.objects.create(tenant=request.user.tenant, record=record, action=AuditLog.Action.RECORD_APPROVED, user=request.user, notes=notes)
                updated_count += 1
            elif action == 'reject':
                if not notes:
                    return Response({"error": "Rejections require notes."}, status=status.HTTP_400_BAD_REQUEST)
                record.review_status = EmissionRecord.ReviewStatus.REJECTED
                record.reviewed_by = request.user
                record.reviewed_at = timezone.now()
                record.review_notes = notes
                record.save()
                AuditLog.objects.create(tenant=request.user.tenant, record=record, action=AuditLog.Action.RECORD_REJECTED, user=request.user, notes=notes)
                updated_count += 1
            elif action == 'lock':
                if request.user.role != 'admin':
                    return Response({"error": "Only admins can perform bulk locks."}, status=status.HTTP_403_FORBIDDEN)
                if record.review_status == EmissionRecord.ReviewStatus.APPROVED:
                    record.is_locked = True
                    record.locked_by = request.user
                    record.locked_at = timezone.now()
                    record.save()
                    AuditLog.objects.create(tenant=request.user.tenant, record=record, action=AuditLog.Action.RECORD_LOCKED, user=request.user)
                    updated_count += 1
                    
        return Response({"message": f"Successfully performed bulk '{action}' on {updated_count} records."})

    @decorators.action(detail=False, methods=['get'], url_path='dashboard-summary')
    def dashboard_summary(self, request):
        from django.db.models import Sum, Count
        
        queryset = self.get_queryset()
        
        # Total emissions approved vs overall
        total_co2e = queryset.aggregate(total=Sum('co2e_kg'))['total'] or 0
        approved_co2e = queryset.filter(review_status=EmissionRecord.ReviewStatus.APPROVED).aggregate(total=Sum('co2e_kg'))['total'] or 0
        
        # Scopes breakdown
        scopes_agg = queryset.values('scope').annotate(
            total_co2e=Sum('co2e_kg'),
            count=Count('id')
        )
        
        # Categories breakdown
        categories_agg = queryset.values('category').annotate(
            total_co2e=Sum('co2e_kg'),
            count=Count('id')
        )
        
        # Status counts
        status_agg = queryset.values('review_status').annotate(
            count=Count('id')
        )
        
        # Recent activity (latest 5 logs)
        recent_logs = AuditLog.objects.filter(tenant=request.user.tenant).order_by('-timestamp')[:5]
        from audit.serializers import AuditLogSerializer
        serialized_logs = AuditLogSerializer(recent_logs, many=True).data

        # Total counts
        total_records = queryset.count()
        flagged_records = queryset.filter(review_status=EmissionRecord.ReviewStatus.FLAGGED).count()
        pending_records = queryset.filter(review_status=EmissionRecord.ReviewStatus.PENDING).count()
        approved_records = queryset.filter(review_status=EmissionRecord.ReviewStatus.APPROVED).count()
        locked_records = queryset.filter(is_locked=True).count()
        
        return Response({
            "total_co2e_kg": total_co2e,
            "approved_co2e_kg": approved_co2e,
            "total_records": total_records,
            "flagged_records": flagged_records,
            "pending_records": pending_records,
            "approved_records": approved_records,
            "locked_records": locked_records,
            "scopes": list(scopes_agg),
            "categories": list(categories_agg),
            "statuses": list(status_agg),
            "recent_activity": serialized_logs
        })


class ValidationFlagViewSet(viewsets.ModelViewSet):
    serializer_class = ValidationFlagSerializer

    def get_queryset(self):
        if self.request.user.tenant:
            return ValidationFlag.objects.filter(batch__tenant=self.request.user.tenant)
        return ValidationFlag.objects.none()

    @decorators.action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        flag = self.get_object()
        note = request.data.get("resolution_note", "")
        
        flag.is_resolved = True
        flag.resolved_by = request.user
        flag.resolved_at = timezone.now()
        flag.resolution_note = note
        flag.save()
        
        AuditLog.objects.create(
            tenant=request.user.tenant,
            record=flag.record,
            action=AuditLog.Action.FLAG_RESOLVED,
            user=request.user,
            notes=f"Resolved issue {flag.flag_type} on field {flag.field_name}. Notes: {note}"
        )
        return Response(ValidationFlagSerializer(flag).data)
