from django.contrib import admin
from organization.models import Department, ObjectUnit

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'company', 'is_deleted')
    list_filter = ('company', 'is_deleted')
    search_fields = ('name',)

@admin.register(ObjectUnit)
class ObjectUnitAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'department', 'is_deleted')
    list_filter = ('department__company', 'is_deleted')
    search_fields = ('name',)
