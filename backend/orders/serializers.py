import uuid
from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    menu_item_name = serializers.CharField(
        source='menu_item.name',
        read_only=True
    )

    class Meta:
        model = OrderItem
        fields = [
            'id',
            'menu_item',
            'menu_item_name',
            'quantity',
            'unit_price',
        ]
        read_only_fields = ['id', 'unit_price']

    def validate_quantity(self, value):
        if value < 1:
            raise serializers.ValidationError(
                "Quantity must be at least 1."
            )
        return value


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, allow_empty=False)

    class Meta:
        model = Order
        fields = [
            'id',
            'order_number',
            'customer',
            'status',
            'total_amount',
            'notes',
            'items',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'order_number',
            'total_amount',
            'created_at',
            'updated_at',
        ]

    @transaction.atomic
    def create(self, validated_data):
        items_data = validated_data.pop('items')

        order = Order.objects.create(
            order_number=f"T-{uuid.uuid4().hex[:12]}",
            total_amount=Decimal('0.00'),
            **validated_data
        )

        total = Decimal('0.00')

        for item_data in items_data:
            menu_item = item_data['menu_item']
            quantity = item_data['quantity']

            if not menu_item.is_available:
                raise serializers.ValidationError(
                    f"{menu_item.name} is currently unavailable."
                )

            unit_price = menu_item.price

            OrderItem.objects.create(
                order=order,
                menu_item=menu_item,
                quantity=quantity,
                unit_price=unit_price
            )

            total += unit_price * quantity

        order.order_number = f"ORD-{order.id:06d}"
        order.total_amount = total
        order.save(update_fields=['order_number', 'total_amount'])

        return order

    def update(self, instance, validated_data):
        unexpected_fields = set(validated_data.keys()) - {'status'}

        if unexpected_fields:
            raise serializers.ValidationError(
                "Only order status can be updated."
            )

        new_status = validated_data.get('status', instance.status)

        allowed_transitions = {
            'PENDING': ['PREPARING', 'CANCELLED'],
            'PREPARING': ['READY', 'CANCELLED'],
            'READY': ['COMPLETED', 'CANCELLED'],
            'COMPLETED': [],
            'CANCELLED': [],
        }

        if (
            new_status != instance.status
            and new_status not in allowed_transitions[instance.status]
        ):
            raise serializers.ValidationError({
                'status': (
                    f"Cannot change status from "
                    f"{instance.status} to {new_status}."
                )
            })

        instance.status = new_status
        instance.save(update_fields=['status', 'updated_at'])

        return instance
