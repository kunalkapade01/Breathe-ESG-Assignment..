from decimal import Decimal

class UnitConversionError(Exception):
    pass

# Unit conversion factors to standard targets:
# Fuels -> L (liquids) or kg (solids/gases)
# Electricity -> kWh
# Distance -> km
# Hotels -> room_nights
UNIT_CONVERSIONS = {
    # Volume -> L
    ('gal', 'L'): Decimal('3.78541'),
    ('GAL', 'L'): Decimal('3.78541'),
    ('m3', 'L'): Decimal('1000.0'),
    ('M3', 'L'): Decimal('1000.0'),
    ('bbl', 'L'): Decimal('158.987'),
    ('BBL', 'L'): Decimal('158.987'),
    
    # Mass -> kg
    ('TO', 'kg'): Decimal('1000.0'),      # SAP Metric Ton (Tonnen)
    ('ton', 'kg'): Decimal('1000.0'),
    ('t', 'kg'): Decimal('1000.0'),
    ('lb', 'kg'): Decimal('0.453592'),
    ('LB', 'kg'): Decimal('0.453592'),
    
    # Energy -> kWh
    ('MWh', 'kWh'): Decimal('1000.0'),
    ('MWH', 'kWh'): Decimal('1000.0'),
    ('therm', 'kWh'): Decimal('29.3001'),
    ('therms', 'kWh'): Decimal('29.3001'),
    ('GJ', 'kWh'): Decimal('277.778'),
    ('MMBTU', 'kWh'): Decimal('293.071'),
    
    # Distance -> km
    ('mi', 'km'): Decimal('1.60934'),
    ('mile', 'km'): Decimal('1.60934'),
    ('miles', 'km'): Decimal('1.60934'),
    ('nmi', 'km'): Decimal('1.852'),     # Nautical miles
}

def normalize_unit(value, from_unit, target_unit):
    """
    Normalizes quantity values from a source unit to a target unit.
    Returns (normalized_value, normalized_unit).
    """
    if not from_unit:
        raise UnitConversionError("Source unit is empty.")
    
    clean_from = from_unit.strip().lower()
    clean_target = target_unit.strip().lower()
    
    if clean_from == clean_target:
        return Decimal(str(value)), target_unit
        
    # Check direct conversion
    for (f, t), factor in UNIT_CONVERSIONS.items():
        if f.lower() == clean_from and t.lower() == clean_target:
            return Decimal(str(value)) * factor, target_unit
            
    # Check inverse conversion
    for (f, t), factor in UNIT_CONVERSIONS.items():
        if f.lower() == clean_target and t.lower() == clean_from:
            return Decimal(str(value)) / factor, target_unit
            
    raise UnitConversionError(f"No conversion path found from '{from_unit}' to '{target_unit}'")
