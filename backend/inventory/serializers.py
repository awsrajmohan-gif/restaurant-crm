from decimal import Decimal

from rest_framework import serializers

from .models import InventoryItem, PurchaseRequest


class InventoryItemSerializer(serializers.ModelSerializer):
    is_low_stock = serializers.SerializerMethodField()

    class Meta:
        model = InventoryItem
        fields = '__all__'
        read_only_fields = ('id', 'updated_at', 'is_low_stock')

    def get_is_low_stock(self, obj):
        return obj.quantity < obj.minimum_quantity


class PurchaseRequestSerializer(serializers.ModelSerializer):
    requested_quantity = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01")
    )

    purchase_order_number = serializers.SerializerMethodField()
    inventory_quantity = serializers.DecimalField(
        source='inventory_item.quantity',
        max_digits=10,
        decimal_places=2,
        read_only=True
    )
    inventory_unit = serializers.CharField(
        source='inventory_item.unit',
        read_only=True
    )

    class Meta:
        model = PurchaseRequest
        fields = [
            'id',
            'inventory_item',
            'requested_quantity',
            'status',
            'requested_by',
            'approved_by',
            'created_at',
            'approved_at',
            'purchase_order_number',
            'inventory_quantity',
            'inventory_unit',
        ]
        read_only_fields = [
            'id',
            'status',
            'requested_by',
            'approved_by',
            'created_at',
            'approved_at',
            'purchase_order_number',
            'inventory_quantity',
            'inventory_unit',
        ]

    def get_purchase_order_number(self, obj):
        try:
            return obj.purchase_order.po_number
        except Exception:
            return None
