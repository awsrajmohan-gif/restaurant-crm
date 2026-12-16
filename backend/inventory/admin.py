from django.contrib import admin
from .models import InventoryItem, PurchaseRequest, PurchaseOrder


@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'quantity', 'unit', 'minimum_quantity', 'updated_at')
    search_fields = ('name',)


@admin.register(PurchaseRequest)
class PurchaseRequestAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'inventory_item', 'requested_quantity',
        'status', 'requested_by', 'created_at'
    )
    list_filter = ('status',)


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ('po_number', 'purchase_request', 'supplier_name', 'created_at')
