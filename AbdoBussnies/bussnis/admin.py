from django.contrib import admin
from .models import Service, EscrowAccount, Transaction, Payment, Dispute

@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ['name', 'code']
    search_fields = ['name']
    list_filter = ['name']

@admin.register(EscrowAccount)
class EscrowAccountAdmin(admin.ModelAdmin):
    list_display = ['user', 'balance', 'created_at']
    search_fields = ['user__username', 'user__email']
    list_filter = ['created_at']
    readonly_fields = ['created_at', 'updated_at']

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['transaction_id', 'buyer', 'seller', 'amount', 'status', 'created_at']
    search_fields = ['transaction_id', 'buyer__username', 'seller__username']
    list_filter = ['status', 'created_at', 'service']
    readonly_fields = ['transaction_id', 'created_at', 'updated_at', 'completed_at']
    raw_id_fields = ['buyer', 'seller', 'service']
    
    fieldsets = (
        ('معلومات المعاملة', {
            'fields': ('transaction_id', 'buyer', 'seller', 'amount', 'status')
        }),
        ('تفاصيل الخدمة', {
            'fields': ('service', 'description', 'delivery_deadline')
        }),
        ('ملاحظات', {
            'fields': ('buyer_notes', 'seller_notes')
        }),
        ('التواريخ', {
            'fields': ('created_at', 'updated_at', 'completed_at')
        }),
    )

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['transaction', 'amount', 'status', 'payment_method', 'created_at']
    search_fields = ['transaction__transaction_id']
    list_filter = ['status', 'payment_method', 'created_at']
    readonly_fields = ['created_at', 'completed_at']
    raw_id_fields = ['transaction']

@admin.register(Dispute)
class DisputeAdmin(admin.ModelAdmin):
    list_display = ['transaction', 'created_by', 'status', 'created_at']
    search_fields = ['transaction__transaction_id', 'created_by__username']
    list_filter = ['status', 'created_at']
    readonly_fields = ['created_at', 'resolved_at']
    raw_id_fields = ['transaction', 'created_by']
