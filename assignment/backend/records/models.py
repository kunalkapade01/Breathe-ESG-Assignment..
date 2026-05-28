import uuid
from django.db import models

class EmissionRecord(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE, related_name='emission_records')
    batch = models.ForeignKey('ingestion.IngestionBatch', on_delete=models.CASCADE, related_name='records')
    data_source = models.ForeignKey('ingestion.DataSource', on_delete=models.CASCADE)
    
    source_row_number = models.IntegerField()
    raw_data = models.JSONField()
    
    class Scope(models.TextChoices):
        SCOPE_1 = 'scope_1', 'Scope 1 – Direct'
        SCOPE_2 = 'scope_2', 'Scope 2 – Indirect (Energy)'
        SCOPE_3 = 'scope_3', 'Scope 3 – Other Indirect'
        
    scope = models.CharField(max_length=10, choices=Scope.choices, db_index=True)
    
    class Category(models.TextChoices):
        STATIONARY_COMBUSTION = 'stationary_combustion', 'Stationary Combustion'
        MOBILE_COMBUSTION = 'mobile_combustion', 'Mobile Combustion'
        PURCHASED_ELECTRICITY = 'purchased_electricity', 'Purchased Electricity'
        PURCHASED_GOODS = 'purchased_goods', 'Purchased Goods & Services'
        BUSINESS_TRAVEL_FLIGHT = 'business_travel_flight', 'Business Travel – Flights'
        BUSINESS_TRAVEL_HOTEL = 'business_travel_hotel', 'Business Travel – Hotels'
        BUSINESS_TRAVEL_GROUND = 'business_travel_ground', 'Business Travel – Ground'
        
    category = models.CharField(max_length=40, choices=Category.choices, db_index=True)
    
    activity_description = models.CharField(max_length=500, blank=True)
    facility_code = models.CharField(max_length=50, blank=True)
    facility_name = models.CharField(max_length=255, blank=True)
    
    activity_date = models.DateField(null=True, blank=True)
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    
    raw_quantity = models.DecimalField(max_digits=20, decimal_places=6)
    raw_unit = models.CharField(max_length=50)
    
    normalized_quantity = models.DecimalField(max_digits=20, decimal_places=6)
    normalized_unit = models.CharField(max_length=50)
    
    emission_factor = models.DecimalField(max_digits=16, decimal_places=8, null=True, blank=True)
    emission_factor_unit = models.CharField(max_length=100, blank=True)
    emission_factor_source = models.CharField(max_length=255, blank=True)
    
    co2e_kg = models.DecimalField(max_digits=16, decimal_places=4, null=True, blank=True)
    
    fuel_type = models.CharField(max_length=100, blank=True)
    material_code = models.CharField(max_length=50, blank=True)
    
    origin = models.CharField(max_length=10, blank=True)
    destination = models.CharField(max_length=10, blank=True)
    travel_class = models.CharField(max_length=50, blank=True)
    distance_km = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    
    class ReviewStatus(models.TextChoices):
        PENDING = 'pending', 'Pending Review'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Rejected'
        FLAGGED = 'flagged', 'Flagged for Review'
        
    review_status = models.CharField(max_length=20, choices=ReviewStatus.choices, default=ReviewStatus.PENDING, db_index=True)
    reviewed_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_records')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True)
    
    is_locked = models.BooleanField(default=False, db_index=True)
    locked_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='locked_records')
    locked_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Record {self.id} - {self.category} - {self.co2e_kg} kg CO2e"

class ValidationFlag(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    record = models.ForeignKey(EmissionRecord, on_delete=models.CASCADE, related_name='validation_flags')
    batch = models.ForeignKey('ingestion.IngestionBatch', on_delete=models.CASCADE)
    
    field_name = models.CharField(max_length=100)
    
    class FlagType(models.TextChoices):
        MISSING_VALUE = 'missing_value', 'Missing Value'
        INVALID_FORMAT = 'invalid_format', 'Invalid Format'
        UNIT_MISMATCH = 'unit_mismatch', 'Unit Mismatch'
        SUSPICIOUS_VALUE = 'suspicious_value', 'Suspicious Value'
        DUPLICATE = 'duplicate', 'Potential Duplicate'
        UNMAPPED_CODE = 'unmapped_code', 'Unmapped Code'
        DATE_OUT_OF_RANGE = 'date_out_of_range', 'Date Out of Range'
        NEGATIVE_QUANTITY = 'negative_quantity', 'Negative Quantity'
        
    flag_type = models.CharField(max_length=30, choices=FlagType.choices)
    
    class Severity(models.TextChoices):
        ERROR = 'error', 'Error'
        WARNING = 'warning', 'Warning'
        INFO = 'info', 'Info'
        
    severity = models.CharField(max_length=10, choices=Severity.choices)
    message = models.TextField()
    
    is_resolved = models.BooleanField(default=False)
    resolved_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolution_note = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
