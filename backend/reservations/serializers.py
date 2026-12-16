from rest_framework import serializers
from .models import Reservation


class ReservationSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(
        source='customer.name',
        read_only=True
    )

    class Meta:
        model = Reservation
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at')

    def validate_number_of_guests(self, value):
        if value < 1:
            raise serializers.ValidationError(
                "Number of guests must be at least 1."
            )
        return value
