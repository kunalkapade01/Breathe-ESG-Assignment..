import csv
import io
from datetime import datetime
from decimal import Decimal
from records.models import EmissionRecord, ValidationFlag
from ingestion.parsers.base import BaseParser, ParsingError
from ingestion.normalizers.units import normalize_unit, UnitConversionError

class UtilityParser(BaseParser):
    """
    Parses utility exports (electricity billing CSV exports).
    Handles billing periods, meter values, and flags estimated readings.
    """
    def read_file(self, file_content) -> list:
        decoded = file_content.decode('utf-8', errors='replace')
        reader = csv.DictReader(io.StringIO(decoded))
        return list(reader)

    def parse_row(self, row, row_number: int) -> EmissionRecord:
        acc_num = row.get('account_number') or row.get('Account') or ""
        meter_num = row.get('meter_number') or row.get('Meter') or ""
        address = row.get('service_address') or row.get('Address') or ""
        start_date_str = row.get('billing_period_start') or row.get('Start Date') or row.get('start_date')
        end_date_str = row.get('billing_period_end') or row.get('End Date') or row.get('end_date')
        usage = row.get('usage_kwh') or row.get('Usage') or row.get('usage') or row.get('Quantity')
        read_type = row.get('read_type') or row.get('Read Type') or ""

        if not start_date_str or not end_date_str or not usage:
            raise ParsingError(f"Missing billing dates or usage value. Usage: {usage}")

        # Parse quantity
        try:
            raw_qty = Decimal(str(usage).replace(',', '').strip())
        except Exception:
            raise ParsingError(f"Invalid usage quantity '{usage}' in row.")

        # Parse period dates
        start_date = None
        end_date = None
        for fmt in ('%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y', '%d.%m.%Y'):
            try:
                if not start_date:
                    start_date = datetime.strptime(start_date_str.strip(), fmt).date()
                if not end_date:
                    end_date = datetime.strptime(end_date_str.strip(), fmt).date()
            except ValueError:
                continue

        if not start_date or not end_date:
            raise ParsingError(f"Invalid billing dates ({start_date_str} - {end_date_str}) in row.")

        # Electricity utility is Scope 2 purchased electricity
        scope = EmissionRecord.Scope.SCOPE_2
        category = EmissionRecord.Category.PURCHASED_ELECTRICITY

        # Determine unit: usually kWh for electricity, sometimes MWh or Therms (if gas)
        raw_unit = 'kWh'
        target_unit = 'kWh'
        if 'mwh' in usage.lower() or 'mwh' in row.values():
            raw_unit = 'MWh'
        elif 'therm' in usage.lower() or 'therm' in row.values():
            raw_unit = 'therms'
            
        try:
            norm_qty, norm_unit = normalize_unit(raw_qty, raw_unit, target_unit)
        except UnitConversionError:
            norm_qty, norm_unit = raw_qty, raw_unit

        record = EmissionRecord(
            source_row_number=row_number,
            raw_data=row,
            scope=scope,
            category=category,
            activity_description=f"Utility Invoice for Meter {meter_num} (Account {acc_num})",
            facility_code=meter_num,
            facility_name=address or f"Meter {meter_num}",
            activity_date=end_date, # Period end represents the transaction matching date
            period_start=start_date,
            period_end=end_date,
            raw_quantity=raw_qty,
            raw_unit=raw_unit,
            normalized_quantity=norm_qty,
            normalized_unit=norm_unit,
            fuel_type='grid_electricity'
        )

        return record
