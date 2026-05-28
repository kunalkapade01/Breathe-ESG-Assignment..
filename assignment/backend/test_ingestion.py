import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')
django.setup()

from django.core.files.uploadedfile import SimpleUploadedFile
from tenants.models import Tenant
from ingestion.models import DataSource, IngestionBatch
from records.models import EmissionRecord, ValidationFlag
from ingestion.parsers.sap import SapParser
from ingestion.parsers.utility import UtilityParser
from ingestion.parsers.travel import TravelParser

def test_parsers():
    print("==================================================")
    print("Testing Ingestion Parsers & Normalization Engine")
    print("==================================================")

    tenant = Tenant.objects.get(slug='acme-corp')
    
    # 1. Test SAP Ingestion
    print("\n[1/3] Testing SAP Fuel Parser...")
    sap_src, _ = DataSource.objects.get_or_create(
        tenant=tenant,
        source_type=DataSource.SourceType.SAP,
        name='Test SAP Source'
    )
    sap_path = '../sample_data/sap_fuel_procurement.csv'
    with open(sap_path, 'rb') as f:
        content = f.read()
    
    sap_batch = IngestionBatch.objects.create(
        tenant=tenant,
        data_source=sap_src,
        original_filename='sap_fuel_procurement.csv',
        status=IngestionBatch.Status.PENDING,
        file_hash='sap_mock_hash'
    )
    
    sap_parser = SapParser(sap_batch, tenant)
    sap_results = sap_parser.process(content)
    print(f"SAP results: Total={sap_results['total']}, Success={sap_results['success']}, Failed={sap_results['failed']}, Flagged={sap_results['flagged']}")

    # 2. Test Utility Ingestion
    print("\n[2/3] Testing Utility Electricity Parser...")
    util_src, _ = DataSource.objects.get_or_create(
        tenant=tenant,
        source_type=DataSource.SourceType.UTILITY,
        name='Test Utility Source'
    )
    util_path = '../sample_data/utility_electricity.csv'
    with open(util_path, 'rb') as f:
        content = f.read()
        
    util_batch = IngestionBatch.objects.create(
        tenant=tenant,
        data_source=util_src,
        original_filename='utility_electricity.csv',
        status=IngestionBatch.Status.PENDING,
        file_hash='util_mock_hash'
    )
    
    util_parser = UtilityParser(util_batch, tenant)
    util_results = util_parser.process(content)
    print(f"Utility results: Total={util_results['total']}, Success={util_results['success']}, Failed={util_results['failed']}, Flagged={util_results['flagged']}")

    # 3. Test Travel Ingestion
    print("\n[3/3] Testing Concur Travel Parser...")
    travel_src, _ = DataSource.objects.get_or_create(
        tenant=tenant,
        source_type=DataSource.SourceType.TRAVEL,
        name='Test Travel Source'
    )
    travel_path = '../sample_data/travel_concur_sae.csv'
    with open(travel_path, 'rb') as f:
        content = f.read()
        
    travel_batch = IngestionBatch.objects.create(
        tenant=tenant,
        data_source=travel_src,
        original_filename='travel_concur_sae.csv',
        status=IngestionBatch.Status.PENDING,
        file_hash='travel_mock_hash'
    )
    
    travel_parser = TravelParser(travel_batch, tenant)
    travel_results = travel_parser.process(content)
    print(f"Travel results: Total={travel_results['total']}, Success={travel_results['success']}, Failed={travel_results['failed']}, Flagged={travel_results['flagged']}")

    # 4. Review results in database
    print("\n==================================================")
    print("Database Normalization Summary")
    print("==================================================")
    records = EmissionRecord.objects.filter(tenant=tenant)
    print(f"Total EmissionRecords stored: {records.count()}")
    
    scope1 = records.filter(scope=EmissionRecord.Scope.SCOPE_1)
    scope2 = records.filter(scope=EmissionRecord.Scope.SCOPE_2)
    scope3 = records.filter(scope=EmissionRecord.Scope.SCOPE_3)
    
    print(f"Scope 1: {scope1.count()} records")
    print(f"Scope 2: {scope2.count()} records")
    print(f"Scope 3: {scope3.count()} records")
    
    flags = ValidationFlag.objects.filter(batch__tenant=tenant)
    print(f"Validation warnings/errors flagged: {flags.count()}")
    for flag in flags[:5]:
        print(f" - [{flag.severity.upper()}] Row {flag.record.source_row_number} (Field '{flag.field_name}'): {flag.message}")
        
    print("\nParser test execution successful!")

if __name__ == '__main__':
    test_parsers()
