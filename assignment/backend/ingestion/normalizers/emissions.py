from decimal import Decimal
from reference.models import EmissionFactor

def calculate_co2e(record):
    """
    Looks up appropriate EmissionFactor and computes kgCO2e.
    Sets the emission_factor, emission_factor_unit, emission_factor_source, and co2e_kg
    fields on the record.
    """
    category_map = {
        'stationary_combustion': 'fuel',
        'mobile_combustion': 'fuel',
        'purchased_electricity': 'electricity',
        'purchased_goods': 'fuel', # or generic factor
        'business_travel_flight': 'travel',
        'business_travel_hotel': 'travel',
        'business_travel_ground': 'travel',
    }
    
    factor_category = category_map.get(record.category, 'fuel')
    
    # Subcategory mapping rules
    if record.category in ['stationary_combustion', 'mobile_combustion']:
        factor_subcategory = record.fuel_type.lower() if record.fuel_type else 'diesel'
    elif record.category == 'purchased_electricity':
        factor_subcategory = 'grid_average'
    elif record.category == 'business_travel_flight':
        # Flight short vs long haul based on distance
        dist = record.distance_km or Decimal('0')
        if dist < 3700:
            factor_subcategory = 'short_haul_flight_economy'
        else:
            if record.travel_class and record.travel_class.lower() == 'business':
                factor_subcategory = 'long_haul_flight_business'
            else:
                factor_subcategory = 'long_haul_flight_economy'
    elif record.category == 'business_travel_hotel':
        factor_subcategory = 'hotel_night'
    elif record.category == 'business_travel_ground':
        factor_subcategory = record.fuel_type.lower() if record.fuel_type else 'car_rental'
    else:
        factor_subcategory = 'diesel'

    # Region resolving (e.g. from plant code or fallback)
    region = 'global'
    if record.facility_name and 'US' in record.facility_name:
        region = 'US'
    elif record.facility_name and ('UK' in record.facility_name or 'Hamburg' not in record.facility_name):
        # Just simple mapping rule
        pass

    # Query matching factor
    factor = EmissionFactor.objects.filter(
        category=factor_category,
        subcategory=factor_subcategory,
        year__lte=record.activity_date.year if record.activity_date else 2024
    ).order_by('-year').first()
    
    # Fallback to global/any year
    if not factor:
        factor = EmissionFactor.objects.filter(
            category=factor_category,
            subcategory=factor_subcategory
        ).order_by('-year').first()
        
    if not factor:
        # Provide a general fallback
        factor = EmissionFactor.objects.filter(
            category=factor_category
        ).order_by('-year').first()

    if factor:
        co2e = Decimal(str(record.normalized_quantity)) * factor.factor_value
        record.emission_factor = factor.factor_value
        record.emission_factor_unit = f"{factor.output_unit}/{factor.input_unit}"
        record.emission_factor_source = factor.source
        record.co2e_kg = co2e
        return co2e
        
    # Default fallback calculation if no seed data found
    record.emission_factor = Decimal('2.5')
    record.emission_factor_unit = "kgCO2e/unit"
    record.emission_factor_source = "System Default Fallback"
    record.co2e_kg = Decimal(str(record.normalized_quantity)) * Decimal('2.5')
    return record.co2e_kg
