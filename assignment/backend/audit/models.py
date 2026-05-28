import uuid
from django.db import models

class AuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE)
    
    record = models.ForeignKey('records.EmissionRecord', on_delete=models.SET_NULL, null=True, blank=True, related_name='audit_logs')
    batch = models.ForeignKey('ingestion.IngestionBatch', on_delete=models.SET_NULL, null=True, blank=True)
    
    class Action(models.TextChoices):
        RECORD_CREATED = 'record_created', 'Record Created'
        RECORD_UPDATED = 'record_updated', 'Record Updated'
        RECORD_APPROVED = 'record_approved', 'Record Approved'
        RECORD_REJECTED = 'record_rejected', 'Record Rejected'
        RECORD_FLAGGED = 'record_flagged', 'Record Flagged'
        RECORD_LOCKED = 'record_locked', 'Record Locked'
        RECORD_UNLOCKED = 'record_unlocked', 'Record Unlocked'
        BATCH_UPLOADED = 'batch_uploaded', 'Batch Uploaded'
        BATCH_COMPLETED = 'batch_completed', 'Batch Completed'
        FLAG_RESOLVED = 'flag_resolved', 'Flag Resolved'
        BULK_APPROVE = 'bulk_approve', 'Bulk Approve'
        BULK_REJECT = 'bulk_reject', 'Bulk Reject'
        
    action = models.CharField(max_length=30, choices=Action.choices)
    
    user = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    field_changed = models.CharField(max_length=100, blank=True)
    old_value = models.TextField(blank=True)
    new_value = models.TextField(blank=True)
    
    notes = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.user} - {self.action} - {self.timestamp}"
