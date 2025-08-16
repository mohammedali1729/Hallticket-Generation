from django.contrib import admin
from .models import (HallTicket, HallTicketTemplate, HallTicketBatch, 
                    HallTicketHistory, HallTicketSettings)

@admin.register(HallTicketTemplate)
class HallTicketTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_default', 'created_at')
    list_filter = ('is_default',)
    search_fields = ('name',)

@admin.register(HallTicket)
class HallTicketAdmin(admin.ModelAdmin):
    list_display = ('ticket_number', 'student', 'exam', 'status', 'generated_at')
    list_filter = ('status', 'exam', 'generated_at')
    search_fields = ('student__roll_number', 'student__first_name', 'student__last_name')
    readonly_fields = ('ticket_id', 'ticket_number', 'created_at', 'updated_at')
    ordering = ('-created_at',)

@admin.register(HallTicketBatch)
class HallTicketBatchAdmin(admin.ModelAdmin):
    list_display = ('name', 'exam', 'status', 'total_tickets', 'completed_tickets', 'failed_tickets')
    list_filter = ('status', 'exam')
    readonly_fields = ('batch_id', 'started_at', 'completed_at')
    ordering = ('-started_at',)

@admin.register(HallTicketHistory)
class HallTicketHistoryAdmin(admin.ModelAdmin):
    list_display = ('hall_ticket', 'action', 'user', 'timestamp')
    list_filter = ('action', 'timestamp')
    search_fields = ('hall_ticket__student__roll_number',)
    readonly_fields = ('timestamp',)
    ordering = ('-timestamp',)

@admin.register(HallTicketSettings)
class HallTicketSettingsAdmin(admin.ModelAdmin):
    list_display = ('college_name', 'enable_email_notifications', 'enable_download_limit')
    
    def has_add_permission(self, request):
        # Ensure only one settings instance
        return not HallTicketSettings.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        return False