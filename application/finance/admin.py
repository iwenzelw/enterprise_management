from django.contrib import admin
from finance.models import PaymentRate, Payment, Payout, PettyCash

@admin.register(PaymentRate)
class PaymentRateAdmin(admin.ModelAdmin):
    list_display = ('id', 'scope_type', 'scope_id', 'rate', 'valid_from', 'valid_to')
    list_filter = ('scope_type',)

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('id', 'employee', 'rate', 'period_start', 'period_end', 'amount')
    list_filter = ('period_start',)

@admin.register(Payout)
class PayoutAdmin(admin.ModelAdmin):
    list_display = ('id', 'payment', 'date', 'accountant')

@admin.register(PettyCash)
class PettyCashAdmin(admin.ModelAdmin):
    list_display = ('id', 'employee', 'amount', 'accountant', 'issued_at')
