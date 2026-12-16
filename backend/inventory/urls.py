from rest_framework.routers import DefaultRouter
from .views import InventoryItemViewSet, PurchaseRequestViewSet

router = DefaultRouter()
router.register('inventory', InventoryItemViewSet, basename='inventory')
router.register('purchase-requests', PurchaseRequestViewSet, basename='purchase-request')

urlpatterns = router.urls
