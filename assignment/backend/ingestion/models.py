import uuid
from django.db import models

class DataSource(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE, related_name='data_sources')
    
    class SourceType(models.TextChoices):
        SAP = 'sap', 'SAP Export'
        UTILITY = 'utility', 'Utility Data'
        TRAVEL = 'travel', 'Travel Platform'
        
    source_type = models.CharField(max_length=20, choices=SourceType.choices)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    config = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.source_type})"

class IngestionBatch(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE)
    data_source = models.ForeignKey(DataSource, on_delete=models.CASCADE, related_name='batches')
    uploaded_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True)
    
    original_filename = models.CharField(max_length=500)
    file = models.FileField(upload_to='uploads/raw/%Y/%m/')
    file_hash = models.CharField(max_length=64)
    file_size_bytes = models.IntegerField(default=0)
    
    class IngestionMethod(models.TextChoices):
        FILE_UPLOAD = 'file_upload', 'File Upload'
        API_PULL = 'api_pull', 'API Pull'
        MANUAL_ENTRY = 'manual_entry', 'Manual Entry'
        
    ingestion_method = models.CharField(max_length=20, choices=IngestionMethod.choices, default=IngestionMethod.FILE_UPLOAD)
    
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PROCESSING = 'processing', 'Processing'
        COMPLETED = 'completed', 'Completed'
        COMPLETED_WITH_ERRORS = 'completed_with_errors', 'Completed with Errors'
        FAILED = 'failed', 'Failed'
        
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.PENDING)
    
    total_rows = models.IntegerField(default=0)
    success_rows = models.IntegerField(default=0)
    failed_rows = models.IntegerField(default=0)
    flagged_rows = models.IntegerField(default=0)
    
    error_summary = models.JSONField(default=dict, blank=True)
    
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Batch {self.id} - {self.status}"
