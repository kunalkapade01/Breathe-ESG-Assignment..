import csv
import io
import math
from datetime import datetime
from decimal import Decimal
from records.models import EmissionRecord, ValidationFlag
from ingestion.parsers.base import BaseParser, ParsingError
from ingestion.normalizers.units import normalize_unit, UnitConversionError

# Simple database of major airport coordinates (Lat, Lng) for Haversine lookup
AIRPORT_COORDINATES = {
    "JFK": (40.6413, -73.7781),
    "LAX": (33.9425, -118.4081),
    "LHR": (51.4700, -0.4543),
    "CDG": (49.0097, 2.5479),
    "FRA": (50.0379, 8.5622),
    "SIN": (1.3644, 103.9915),
    "HND": (35.5494, 139.7798),
    "DXB": (25.2532, 55.3657),
    "SFO": (37.6213, -122.3790),
    "ORD": (41.9742, -87.9073),
    "DEL": (28.5562, 77.1000),
    "BOM": (19.0896, 72.8656),
    "BLR": (13.1986, 77.7066),
    "AMS": (52.3105, 4.7683),
    "SYD": (-33.9461, 151.1772),
}

def calculate_haversine_distance(origin, destination):
    """Calculates the great-circle distance in kilometers between two airports."""
    orig = AIRPORT_COORDINATES.get(origin.strip().upper())
    dest = AIRPORT_COORDINATES.get(destination.strip().upper())
    
    if not orig or not dest:
        return None
        
    lat1, lon1 = map(math.radians, orig)
    lat2, lon2 = map(math.radians, dest)
    
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    r = 6371.0 # Radius of earth in kilometers
    return Decimal(str(c * r))

class TravelParser(BaseParser):
    """
    Parses corporate travel logs (e.g. Concur SAE export).
    Maps expense types to Scope 3 categories, computes flight distances
    using Airport codes lookup, and scales emissions by flight cabin class.
    """
    def read_file(self, file_content) -> list:
        decoded = file_content.decode('utf-8', errors='replace')
        reader = csv.DictReader(io.StringIO(decoded))
        return list(reader)

    def parse_row(self, row, row_number: int) -> EmissionRecord:
        report_id = row.get('report_id') or row.get('Report ID') or ""
        employee = row.get('employee_name') or row.get('Employee') or ""
        expense_type = row.get('expense_type') or row.get('Expense Type') or ""
        tx_date_str = row.get('transaction_date') or row.get('Date') or row.get('transaction_date')
        vendor = row.get('vendor_name') or row.get('Vendor') or ""
        origin = row.get('origin') or row.get('Origin') or ""
        destination = row.get('destination') or row.get('Destination') or ""
        distance_val = row.get('trip_distance') or row.get('Distance') or ""
        cabin_class = row.get('cabin_class') or row.get('Cabin Class') or ""
        nights_val = row.get('number_of_nights') or row.get('Nights') or ""

        if not expense_type or not tx_date_str:
            raise ParsingError(f"Missing mandatory expense columns: expense_type, transaction_date")

        # Parse date
        tx_date = None
        for fmt in ('%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y', '%d.%m.%Y'):
            try:
                tx_date = datetime.strptime(tx_date_str.strip(), fmt).date()
                break
            except ValueError:
                continue
        if not tx_date:
            raise ParsingError(f"Invalid transaction date '{tx_date_str}'")

        # Scope 3 Category mapping
        scope = EmissionRecord.Scope.SCOPE_3
        category = EmissionRecord.Category.BUSINESS_TRAVEL_GROUND
        raw_qty = Decimal('0')
        raw_unit = 'km'
        target_unit = 'km'
        fuel_type = 'car_rental'
        
        normalized_exp = expense_type.strip().upper()
        if 'AIR' in normalized_exp or 'FLIGHT' in normalized_exp:
            category = EmissionRecord.Category.BUSINESS_TRAVEL_FLIGHT
            # Calculate or parse flight distance
            calc_dist = None
            if distance_val:
                try:
                    calc_dist = Decimal(str(distance_val).replace(',', '').strip())
                except ValueError:
                    pass
            if not calc_dist and origin and destination:
                calc_dist = calculate_haversine_distance(origin, destination)
                
            if not calc_dist:
                calc_dist = Decimal('500.0') # Fallback warning handled in validation
                
            raw_qty = calc_dist
            raw_unit = 'km'
            target_unit = 'km'
            fuel_type = 'flight'
            
        elif 'HOTEL' in normalized_exp or 'LODGING' in normalized_exp:
            category = EmissionRecord.Category.BUSINESS_TRAVEL_HOTEL
            try:
                raw_qty = Decimal(str(nights_val or '1').strip())
            except ValueError:
                raw_qty = Decimal('1')
            raw_unit = 'night'
            target_unit = 'room-nights'
            fuel_type = 'hotel_stay'
            
        elif 'CAR' in normalized_exp or 'RENTAL' in normalized_exp or 'TAXI' in normalized_exp or 'UBER' in normalized_exp:
            category = EmissionRecord.Category.BUSINESS_TRAVEL_GROUND
            try:
                raw_qty = Decimal(str(distance_val or '20.0').strip())
            except ValueError:
                raw_qty = Decimal('20.0')
            raw_unit = 'km'
            target_unit = 'km'
            fuel_type = 'car_rental'

        # Convert travel units (e.g. miles -> km)
        try:
            norm_qty, norm_unit = normalize_unit(raw_qty, raw_unit, target_unit)
        except UnitConversionError:
            norm_qty, norm_unit = raw_qty, raw_unit

        record = EmissionRecord(
            source_row_number=row_number,
            raw_data=row,
            scope=scope,
            category=category,
            activity_description=f"Corporate Travel expense {report_id} by {employee} - {vendor}",
            facility_code="travel_cost_center",
            facility_name="Corporate Travel",
            activity_date=tx_date,
            period_start=tx_date,
            period_end=tx_date,
            raw_quantity=raw_qty,
            raw_unit=raw_unit,
            normalized_quantity=norm_qty,
            normalized_unit=norm_unit,
            fuel_type=fuel_type,
            origin=origin,
            destination=destination,
            travel_class=cabin_class or "ECONOMY"
        )
        
        return record
