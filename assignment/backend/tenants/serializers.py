from rest_framework import serializers
from tenants.models import Tenant, PlantCodeMapping

class TenantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tenant
        fields = '__all__'

class PlantCodeMappingSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlantCodeMapping
        fields = '__all__'
