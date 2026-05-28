import csv
import io
import hashlib
from abc import ABC, abstractmethod
from decimal import Decimal
from django.utils import timezone
from records.models import EmissionRecord, ValidationFlag
from ingestion.validators.checks import run_validation_checks
from ingestion.normalizers.emissions import calculate_co2e

class ParsingError(Exception):
    pass

class BaseParser(ABC):
    """
    Abstract template method parser. Handles high-level lifecycle:
    reading file, parsing rows, applying conversions, running checks,
    bulk database insertions, and statistics tracking.
    """
    def __init__(self, batch, tenant):
        self.batch = batch
        self.tenant = tenant
        self.errors = []
        self.records = []
        self.all_flags = []

    def process(self, file_content) -> dict:
        self.batch.status = 'processing'
        self.batch.started_at = timezone.now()
        self.batch.save()
        
        rows = self.read_file(file_content)
        self.batch.total_rows = len(rows)
        
        for i, row in enumerate(rows, 1):
            try:
                record = self.parse_row(row, row_number=i)
                if record:
                    record.tenant = self.tenant
                    record.batch = self.batch
                    record.data_source = self.batch.data_source
                    
                    # Compute CO2e emissions
                    calculate_co2e(record)
                    
                    # Validate
                    flags = run_validation_checks(record, self.batch)
                    
                    self.records.append((record, flags))
            except Exception as e:
                self.errors.append({
                    'row': i,
                    'error': str(e),
                    'raw': row
                })

        # Save to database
        saved_records = []
        for rec, flags in self.records:
            rec.save()  # Individual save to get ID for foreign keys
            saved_records.append(rec)
            for flag in flags:
                flag.record = rec
                self.all_flags.append(flag)

        if self.all_flags:
            ValidationFlag.objects.bulk_create(self.all_flags)

        # Update batch status
        self.batch.success_rows = len(saved_records)
        self.batch.failed_rows = len(self.errors)
        self.batch.flagged_rows = len([f for f in self.all_flags if f.severity != 'info'])
        self.batch.error_summary = {
            'parsing_failures': len(self.errors),
            'flags_generated': len(self.all_flags)
        }
        
        if self.errors:
            self.batch.status = 'completed_with_errors'
        else:
            self.batch.status = 'completed'
            
        self.batch.completed_at = timezone.now()
        self.batch.save()
        
        return {
            'total': self.batch.total_rows,
            'success': self.batch.success_rows,
            'failed': self.batch.failed_rows,
            'flagged': self.batch.flagged_rows,
            'errors': self.errors[:50]  # Cap errors in response
        }

    @abstractmethod
    def read_file(self, file_content) -> list:
        pass

    @abstractmethod
    def parse_row(self, row, row_number: int) -> EmissionRecord:
        pass
