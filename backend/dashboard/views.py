from django.utils import timezone
from django.db.models import Sum
from rest_framework.views import APIView
from rest_framework.response import Response
from accounts.permissions import IsManagerOrStaff

from customers.models import Customer
from reservations.models import Reservation
from orders.models import Order


class DashboardView(APIView):
    permission_classes = [IsManagerOrStaff]
    def get(self, request):
        today = timezone.localdate()

        total_customers = Customer.objects.count()

        todays_orders = Order.objects.filter(
            created_at__date=today
        ).count()

        todays_reservations = Reservation.objects.filter(
            reservation_date=today
        ).count()

        todays_sales = Order.objects.filter(
            created_at__date=today,
            status='COMPLETED'
        ).aggregate(total=Sum('total_amount'))['total'] or 0

        pending_orders = Order.objects.filter(
            status='PENDING'
        ).count()

        preparing_orders = Order.objects.filter(
            status='PREPARING'
        ).count()

        return Response({
            'total_customers': total_customers,
            'todays_orders': todays_orders,
            'todays_reservations': todays_reservations,
            'todays_sales': todays_sales,
            'pending_orders': pending_orders,
            'preparing_orders': preparing_orders,
        })
