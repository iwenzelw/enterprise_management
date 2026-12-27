from django.contrib import admin
from access.models import Assignment

@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'scope_type', 'scope_id')
    list_filter = ('scope_type',)
    search_fields = ('user__username',)
