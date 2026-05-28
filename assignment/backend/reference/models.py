import uuid
from django.db import models

class EmissionFactor(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    category = models.CharField(max_length=50)
    subcategory = models.CharField(max_length=100)
    fuel_type = models.CharField(max_length=100, blank=True)
    
    region = models.CharField(max_length=100, default='global')
    year = models.IntegerField(default=2024)
    
    factor_value = models.DecimalField(max_digits=16, decimal_places=8)
    input_unit = models.CharField(max_length=50)
    output_unit = models.CharField(max_length=50, default='kgCO2e')
    
    source = models.CharField(max_length=255)
    source_url = models.URLField(blank=True)

    class Meta:
        unique_together = ('category', 'subcategory', 'region', 'year')

    def __str__(self):
        return f"{self.category}:{self.subcategory} ({self.year}) - {self.factor_value} {self.output_unit}/{self.input_unit}"

class UnitConversion(models.Model):
    from_unit = models.CharField(max_length=50)
    to_unit = models.CharField(max_length=50)
    factor = models.DecimalField(max_digits=20, decimal_places=10)
    category = models.CharField(max_length=50)

    class Meta:
        unique_together = ('from_unit', 'to_unit')

    def __str__(self):
        return f"{self.from_unit} -> {self.to_unit} (x{self.factor})"
