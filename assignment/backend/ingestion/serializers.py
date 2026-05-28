from rest_framework import serializers
from ingestion.models import DataSource, IngestionBatch

class DataSourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = DataSource
        fields = ['id', 'source_type', 'name', 'description', 'config', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']

class IngestionBatchSerializer(serializers.ModelSerializer):
    uploaded_by_username = serializers.CharField(source='uploaded_by.username', read_only=True)
    source_name = serializers.CharField(source='data_source.name', read_only=True)
    source_type = serializers.CharField(source='data_source.source_type', read_only=True)
    
    class Meta:
        model = IngestionBatch
        fields = [
            'id', 'data_source', 'source_name', 'source_type', 'uploaded_by', 
            'uploaded_by_username', 'original_filename', 'file', 'file_size_bytes', 
            'ingestion_method', 'status', 'total_rows', 'success_rows', 'failed_rows', 
            'flagged_rows', 'error_summary', 'started_at', 'completed_at', 'created_at'
        ]
        read_only_fields = [
            'id', 'uploaded_by', 'file_size_bytes', 'status', 'total_rows', 
            'success_rows', 'failed_rows', 'flagged_rows', 'error_summary', 
            'started_at', 'completed_at', 'created_at'
        ]
