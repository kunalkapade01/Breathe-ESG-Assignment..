from rest_framework import serializers
from records.models import EmissionRecord, ValidationFlag

class ValidationFlagSerializer(serializers.ModelSerializer):
    resolved_by_username = serializers.CharField(source='resolved_by.username', read_only=True)
    
    class Meta:
        model = ValidationFlag
        fields = '__all__'
        read_only_fields = ['id', 'resolved_by', 'resolved_at']

class EmissionRecordSerializer(serializers.ModelSerializer):
    validation_flags = ValidationFlagSerializer(many=True, read_only=True)
    reviewed_by_username = serializers.CharField(source='reviewed_by.username', read_only=True)
    locked_by_username = serializers.CharField(source='locked_by.username', read_only=True)
    source_name = serializers.CharField(source='data_source.name', read_only=True)
    
    class Meta:
        model = EmissionRecord
        fields = '__all__'
        read_only_fields = [
            'id', 'tenant', 'batch', 'data_source', 'source_row_number', 'raw_data',
            'emission_factor', 'emission_factor_unit', 'emission_factor_source', 'co2e_kg',
            'reviewed_by', 'reviewed_at', 'is_locked', 'locked_by', 'locked_at'
        ]
