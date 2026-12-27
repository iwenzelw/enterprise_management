from django.contrib import admin
from employees.models import Employee

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('id', 'full_name', 'object_unit', 'position', 'user', 'is_active')
    list_filter = ('object_unit__department', 'is_active')
    search_fields = ('full_name', 'position')
