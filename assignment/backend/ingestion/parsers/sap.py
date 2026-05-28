import csv
import io
from datetime import datetime
from decimal import Decimal
from records.models import EmissionRecord, ValidationFlag
from tenants.models import PlantCodeMapping
from ingestion.parsers.base import BaseParser, ParsingError
from ingestion.normalizers.units import normalize_unit, UnitConversionError

class SapParser(BaseParser):
    """
    Parses SAP exports (tab-separated/semicolon/comma values).
    Handles plant code mappings, material designations (German keywords),
    and German unit formats (TO, M3, L).
    """
    def read_file(self, file_content) -> list:
        # Detect delimiter: SAP flat files are usually tab-delimited
        decoded = file_content.decode('utf-8-sig', errors='replace')
        first_line = decoded.splitlines()[0] if decoded.splitlines() else ""
        
        delimiter = '\t'
        if ';' in first_line and first_line.count(';') > first_line.count('\t'):
            delimiter = ';'
        elif ',' in first_line and first_line.count(',') > first_line.count('\t'):
            delimiter = ','
            
        reader = csv.DictReader(io.StringIO(decoded), delimiter=delimiter)
        return list(reader)

    def parse_row(self, row, row_number: int) -> EmissionRecord:
        # Check standard headers or common fallback mapping
        werks = row.get('WERKS') or row.get('werks') or row.get('Plant') or row.get('plant')
        matnr = row.get('MATNR') or row.get('matnr') or row.get('Material') or row.get('material')
        maktx = row.get('MAKTX') or row.get('maktx') or row.get('Description') or row.get('description') or ""
        menge = row.get('MENGE') or row.get('menge') or row.get('Quantity') or row.get('quantity')
        meins = row.get('MEINS') or row.get('meins') or row.get('Unit') or row.get('unit')
        budat = row.get('BUDAT') or row.get('budat') or row.get('Posting Date') or row.get('date') or row.get('DATE')
        ebeln = row.get('EBELN') or row.get('ebeln') or row.get('PO') or ""

        if not werks or not menge or not meins:
            raise ParsingError(f"Missing required columns in SAP row. WERKS: {werks}, MENGE: {menge}, MEINS: {meins}")

        # Parse quantity
        try:
            raw_qty = Decimal(str(menge).replace(',', '').strip())
        except Exception:
            raise ParsingError(f"Invalid quantity '{menge}' in row.")

        # Parse date
        act_date = None
        if budat:
            for fmt in ('%d.%m.%Y', '%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y'):
                try:
                    act_date = datetime.strptime(budat.strip(), fmt).date()
                    break
                except ValueError:
                    continue
            if not act_date:
                raise ParsingError(f"Invalid date format '{budat}' in row.")

        # Resolve plant mapping for facility name
        facility_name = f"SAP Plant Code: {werks}"
        plant_mapping = PlantCodeMapping.objects.filter(tenant=self.tenant, plant_code=werks).first()
        if plant_mapping:
            facility_name = plant_mapping.facility_name

        # Resolve fuel type from material description/code
        fuel_type = 'diesel'
        category = EmissionRecord.Category.STATIONARY_COMBUSTION
        scope = EmissionRecord.Scope.SCOPE_1
        
        lower_desc = maktx.lower()
        if 'erdgas' in lower_desc or 'gas' in lower_desc or 'natural gas' in lower_desc:
            fuel_type = 'natural_gas'
            category = EmissionRecord.Category.STATIONARY_COMBUSTION
        elif 'benzin' in lower_desc or 'petrol' in lower_desc or 'gasoline' in lower_desc:
            fuel_type = 'petrol'
            category = EmissionRecord.Category.MOBILE_COMBUSTION
        elif 'heiz' in lower_desc or 'heating' in lower_desc or 'fuel oil' in lower_desc:
            fuel_type = 'heating_oil'
            category = EmissionRecord.Category.STATIONARY_COMBUSTION
        elif 'diesel' in lower_desc:
            fuel_type = 'diesel'
            if 'vehicle' in lower_desc or 'fleet' in lower_desc:
                category = EmissionRecord.Category.MOBILE_COMBUSTION

        # German standard units normalization
        standard_unit = 'L'
        if fuel_type == 'natural_gas':
            standard_unit = 'm3'
            
        german_unit_map = {
            'TO': 'TO', # Will conversion map TO -> kg
            'TON': 'TO',
            'L': 'L',
            'LTR': 'L',
            'M3': 'm3',
            'GAL': 'gal',
            'KG': 'kg'
        }
        resolved_meins = german_unit_map.get(meins.strip().upper(), meins.strip())

        try:
            norm_qty, norm_unit = normalize_unit(raw_qty, resolved_meins, standard_unit)
        except UnitConversionError as ue:
            # If unit conversion is not directly supported, fallback to raw units
            norm_qty, norm_unit = raw_qty, resolved_meins

        record = EmissionRecord(
            source_row_number=row_number,
            raw_data=row,
            scope=scope,
            category=category,
            activity_description=f"SAP Purchase {ebeln} - {maktx}".strip(),
            facility_code=werks,
            facility_name=facility_name,
            activity_date=act_date,
            period_start=act_date,
            period_end=act_date,
            raw_quantity=raw_qty,
            raw_unit=meins,
            normalized_quantity=norm_qty,
            normalized_unit=norm_unit,
            fuel_type=fuel_type,
            material_code=matnr or ""
        )

        return record
