import hashlib
import secrets
from datetime import timedelta

from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsManager, IsManagerOrStaff
from .models import InventoryItem, PurchaseRequest
from .serializers import InventoryItemSerializer, PurchaseRequestSerializer
from .services import process_purchase_approval


class InventoryItemViewSet(viewsets.ModelViewSet):
    queryset = InventoryItem.objects.all().order_by('name')
    serializer_class = InventoryItemSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), IsManager()]

        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = super().get_queryset()
        search = self.request.query_params.get('search', '').strip()

        if search:
            queryset = queryset.filter(name__icontains=search)

        return queryset


class PurchaseRequestViewSet(viewsets.ModelViewSet):
    queryset = PurchaseRequest.objects.select_related(
        'inventory_item', 'requested_by', 'approved_by'
    ).order_by('-created_at')

    serializer_class = PurchaseRequestSerializer
    permission_classes = [IsAuthenticated, IsManagerOrStaff]

    http_method_names = ['get', 'post', 'head', 'options']

    def perform_create(self, serializer):
        serializer.save(requested_by=self.request.user)

    @action(detail=True, methods=['post'], url_path='approval-link')
    def create_approval_link(self, request, pk=None):
        purchase_request = self.get_object()

        if purchase_request.status != 'PENDING_APPROVAL':
            return Response(
                {'error': 'Only pending requests can be sent for approval.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        token = secrets.token_urlsafe(32)

        purchase_request.approval_token_hash = hashlib.sha256(
            token.encode()
        ).hexdigest()

        purchase_request.approval_token_expires_at = (
            timezone.now() + timedelta(hours=24)
        )

        purchase_request.approval_token_used_at = None

        purchase_request.save(update_fields=[
            'approval_token_hash',
            'approval_token_expires_at',
            'approval_token_used_at'
        ])

        return Response({
            'purchase_request_id': purchase_request.id,
            'approval_token': token,
            'expires_at': purchase_request.approval_token_expires_at
        })

    @action(
        detail=False,
        methods=['get'],
        url_path='pending-approvals',
        permission_classes=[IsAuthenticated, IsManager]
    )
    def pending_approvals(self, request):
        pending_requests = self.get_queryset().filter(
            status='PENDING_APPROVAL'
        )

        serializer = self.get_serializer(pending_requests, many=True)
        return Response(serializer.data)

    @action(
        detail=True,
        methods=['post'],
        url_path='approval-decision',
        permission_classes=[IsAuthenticated, IsManager]
    )
    def approval_decision(self, request, pk=None):
        decision = request.data.get('decision')

        if decision not in ['approve', 'reject']:
            return Response(
                {'error': 'Decision must be approve or reject.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            result = process_purchase_approval(
                purchase_request_id=pk,
                decision=decision,
                approved_by=request.user
            )
        except PurchaseRequest.DoesNotExist:
            return Response(
                {'error': 'Purchase request not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        if not result['success']:
            return Response(
                result,
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(result, status=status.HTTP_200_OK)
