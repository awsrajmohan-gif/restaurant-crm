from rest_framework import viewsets

from accounts.permissions import IsManager, IsManagerOrStaff
from .models import Order
from .serializers import OrderSerializer


class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.prefetch_related(
        'items__menu_item'
    ).select_related('customer').all().order_by('-created_at')

    serializer_class = OrderSerializer

    def get_permissions(self):
        if self.action == 'destroy':
            return [IsManagerOrStaff(), IsManager()]

        return [IsManagerOrStaff()]

    def get_queryset(self):
        queryset = super().get_queryset()

        status = self.request.query_params.get('status')
        order_number = self.request.query_params.get('order_number')

        if status:
            queryset = queryset.filter(status=status.upper())

        if order_number:
            queryset = queryset.filter(order_number=order_number)

        return queryset
