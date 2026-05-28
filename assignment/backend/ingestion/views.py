import hashlib
from django.utils import timezone
from rest_framework import viewsets, status, views
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from ingestion.models import DataSource, IngestionBatch
from ingestion.serializers import DataSourceSerializer, IngestionBatchSerializer

# Dynamic Parser Imports
from ingestion.parsers.sap import SapParser
from ingestion.parsers.utility import UtilityParser
from ingestion.parsers.travel import TravelParser

class DataSourceViewSet(viewsets.ModelViewSet):
    serializer_class = DataSourceSerializer

    def get_queryset(self):
        if self.request.user.tenant:
            return DataSource.objects.filter(tenant=self.request.user.tenant)
        return DataSource.objects.none()

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.user.tenant)

class IngestionBatchViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = IngestionBatchSerializer

    def get_queryset(self):
        if self.request.user.tenant:
            return IngestionBatch.objects.filter(tenant=self.request.user.tenant).order_by('-created_at')
        return IngestionBatch.objects.none()

class FileUploadView(views.APIView):
    parser_classes = (MultiPartParser, FormParser)

    def post(self, request, *args, **kwargs):
        file_obj = request.FILES.get('file')
        source_id = request.data.get('source_id')
        
        if not file_obj or not source_id:
            return Response(
                {"error": "Both 'file' and 'source_id' are required fields."},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        tenant = request.user.tenant
        if not tenant:
            return Response(
                {"error": "User is not associated with a tenant."},
                status=status.HTTP_403_FORBIDDEN
            )
            
        try:
            source = DataSource.objects.get(id=source_id, tenant=tenant)
        except DataSource.DoesNotExist:
            return Response(
                {"error": "DataSource not found or does not belong to this tenant."},
                status=status.HTTP_404_NOT_FOUND
            )

        # Compute file hash to detect duplicates
        file_content = file_obj.read()
        file_hash = hashlib.sha256(file_content).hexdigest()
        file_obj.seek(0) # Reset stream pointer
        
        # Check duplicate
        duplicate = IngestionBatch.objects.filter(tenant=tenant, file_hash=file_hash).first()
        if duplicate:
            return Response({
                "warning": "This file has already been ingested in a prior batch.",
                "duplicate_batch_id": duplicate.id,
                "status": duplicate.status
            }, status=status.HTTP_409_CONFLICT)

        # Create batch record
        batch = IngestionBatch.objects.create(
            tenant=tenant,
            data_source=source,
            uploaded_by=request.user,
            original_filename=file_obj.name,
            file=file_obj,
            file_hash=file_hash,
            file_size_bytes=len(file_content),
            status=IngestionBatch.Status.PENDING
        )

        # Run parser based on source type
        try:
            if source.source_type == DataSource.SourceType.SAP:
                parser = SapParser(batch, tenant)
            elif source.source_type == DataSource.SourceType.UTILITY:
                parser = UtilityParser(batch, tenant)
            elif source.source_type == DataSource.SourceType.TRAVEL:
                parser = TravelParser(batch, tenant)
            else:
                raise ValueError("Unsupported source type configured.")
                
            results = parser.process(file_content)
            
            return Response({
                "message": "File parsed successfully",
                "batch_id": batch.id,
                "results": results
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            batch.status = IngestionBatch.Status.FAILED
            batch.error_summary = {"system_exception": str(e)}
            batch.completed_at = timezone.now()
            batch.save()
            
            return Response({
                "error": f"Parsing execution failed: {str(e)}",
                "batch_id": batch.id
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
class IngestionBatchErrorsView(views.APIView):
    def get(self, request, batch_id, *args, **kwargs):
        tenant = request.user.tenant
        try:
            batch = IngestionBatch.objects.get(id=batch_id, tenant=tenant)
            # Re-read raw logs or construct error statistics
            return Response({
                "batch_id": batch.id,
                "error_summary": batch.error_summary,
                "failed_rows_count": batch.failed_rows
            })
        except IngestionBatch.DoesNotExist:
            return Response({"error": "Batch not found"}, status=status.HTTP_404_NOT_FOUND)
