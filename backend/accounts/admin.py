from django.contrib import admin
from .models import StaffProfile


@admin.register(StaffProfile)
class StaffProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'role', 'created_at')
    list_filter = ('role',)
    search_fields = ('user__username', 'user__email', 'phone')
