from rest_framework import serializers


class BalanceSerializer(serializers.Serializer):
    employeeId = serializers.IntegerField(source="employee_id")
    balance = serializers.FloatField()


