from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import IsManager
from .models import Reservation
from .serializers import ReservationSerializer


class ReservationViewSet(viewsets.ModelViewSet):
    queryset = Reservation.objects.select_related(
        'customer'
    ).all().order_by(
        '-reservation_date', '-reservation_time'
    )

    serializer_class = ReservationSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.action == 'destroy':
            return [IsAuthenticated(), IsManager()]

        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = super().get_queryset()

        reservation_date = self.request.query_params.get('date')
        status = self.request.query_params.get('status')

        if reservation_date:
            queryset = queryset.filter(reservation_date=reservation_date)

        if status:
            queryset = queryset.filter(status=status.upper())

        return queryset
