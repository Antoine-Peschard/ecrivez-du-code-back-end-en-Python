from rest_framework import serializers


class BalanceSerializer(serializers.Serializer):
    employee_id = serializers.IntegerField(source="employee_id")
    balance = serializers.FloatField()


