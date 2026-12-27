from django.contrib import admin
from scheduling.models import Schedule, WorkEntry

@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ('id', 'object_unit', 'period_start', 'period_end')
    list_filter = ('object_unit__department',)

@admin.register(WorkEntry)
class WorkEntryAdmin(admin.ModelAdmin):
    list_display = ('id', 'schedule', 'employee', 'date', 'hours', 'shift')
    list_filter = ('schedule',)
