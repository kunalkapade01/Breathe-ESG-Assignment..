from decimal import Decimal
from django.core.management.base import BaseCommand
from reference.models import EmissionFactor, UnitConversion
from tenants.models import Tenant, PlantCodeMapping

class Command(BaseCommand):
    help = 'Seeds initial reference data: emission factors, unit conversions, a sample tenant and plant mapping.'

    def handle(self, *args, **kwargs):
        self.stdout.write("Seeding reference data...")
        
        # 1. Seed Tenant
        tenant, created = Tenant.objects.get_or_create(
            slug='acme-corp',
            defaults={
                'name': 'Acme Corporation',
                'industry': 'Manufacturing',
                'reporting_year': 2024
            }
        )
        if created:
            self.stdout.write(f"Created tenant '{tenant.name}'")
            
        # Seed Plant Code Mapping
        PlantCodeMapping.objects.get_or_create(
            tenant=tenant,
            plant_code='1000',
            defaults={
                'facility_name': 'Hamburg Manufacturing Plant (Germany)',
                'country': 'Germany',
                'city': 'Hamburg'
            }
        )
        PlantCodeMapping.objects.get_or_create(
            tenant=tenant,
            plant_code='2000',
            defaults={
                'facility_name': 'New Jersey Warehouse (US)',
                'country': 'United States',
                'city': 'Newark'
            }
        )

        # 2. Seed Emission Factors
        factors = [
            # Fuel
            {"category": "fuel", "subcategory": "diesel", "factor_value": Decimal("2.70458"), "input_unit": "L", "source": "DEFRA 2024"},
            {"category": "fuel", "subcategory": "petrol", "factor_value": Decimal("2.31440"), "input_unit": "L", "source": "DEFRA 2024"},
            {"category": "fuel", "subcategory": "natural_gas", "factor_value": Decimal("2.02130"), "input_unit": "m3", "source": "DEFRA 2024"},
            {"category": "fuel", "subcategory": "heating_oil", "factor_value": Decimal("2.54030"), "input_unit": "L", "source": "DEFRA 2024"},
            # Electricity
            {"category": "electricity", "subcategory": "grid_average", "region": "global", "factor_value": Decimal("0.43280"), "input_unit": "kWh", "source": "IEA 2024 Global Average"},
            {"category": "electricity", "subcategory": "grid_average", "region": "US", "factor_value": Decimal("0.37170"), "input_unit": "kWh", "source": "EPA eGRID 2024"},
            {"category": "electricity", "subcategory": "grid_average", "region": "UK", "factor_value": Decimal("0.20700"), "input_unit": "kWh", "source": "DEFRA 2024"},
            # Travel
            {"category": "travel", "subcategory": "short_haul_flight_economy", "factor_value": Decimal("0.15553"), "input_unit": "km", "source": "DEFRA 2024"},
            {"category": "travel", "subcategory": "long_haul_flight_economy", "factor_value": Decimal("0.14615"), "input_unit": "km", "source": "DEFRA 2024"},
            {"category": "travel", "subcategory": "long_haul_flight_business", "factor_value": Decimal("0.42380"), "input_unit": "km", "source": "DEFRA 2024"},
            {"category": "travel", "subcategory": "hotel_night", "factor_value": Decimal("20.60000"), "input_unit": "night", "source": "DEFRA 2024"},
            {"category": "travel", "subcategory": "car_rental", "factor_value": Decimal("0.17140"), "input_unit": "km", "source": "DEFRA 2024"},
            {"category": "travel", "subcategory": "taxi", "factor_value": Decimal("0.20870"), "input_unit": "km", "source": "DEFRA 2024"},
            {"category": "travel", "subcategory": "rail", "factor_value": Decimal("0.03549"), "input_unit": "km", "source": "DEFRA 2024"}
        ]
        
        for f in factors:
            EmissionFactor.objects.update_or_create(
                category=f["category"],
                subcategory=f["subcategory"],
                region=f.get("region", "global"),
                year=2024,
                defaults={
                    "factor_value": f["factor_value"],
                    "input_unit": f["input_unit"],
                    "source": f["source"]
                }
            )

        # 3. Seed Unit Conversions
        conversions = [
            ("gal", "L", Decimal("3.78541"), "volume"),
            ("m3", "L", Decimal("1000.0"), "volume"),
            ("bbl", "L", Decimal("158.987"), "volume"),
            ("TO", "kg", Decimal("1000.0"), "mass"),
            ("ton", "kg", Decimal("1000.0"), "mass"),
            ("t", "kg", Decimal("1000.0"), "mass"),
            ("lb", "kg", Decimal("0.453592"), "mass"),
            ("MWh", "kWh", Decimal("1000.0"), "energy"),
            ("therm", "kWh", Decimal("29.3001"), "energy"),
            ("GJ", "kWh", Decimal("277.778"), "energy"),
            ("MMBTU", "kWh", Decimal("293.071"), "energy"),
            ("mi", "km", Decimal("1.60934"), "distance"),
            ("mile", "km", Decimal("1.60934"), "distance"),
            ("nmi", "km", Decimal("1.852"), "distance")
        ]
        
        for from_u, to_u, factor, cat in conversions:
            UnitConversion.objects.update_or_create(
                from_unit=from_u,
                to_unit=to_u,
                defaults={
                    "factor": factor,
                    "category": cat
                }
            )

        self.stdout.write(self.style.SUCCESS("Reference data successfully seeded!"))
