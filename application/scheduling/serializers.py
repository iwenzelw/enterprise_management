from rest_framework import serializers

from scheduling.models import Schedule, WorkEntry

class WorkEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkEntry
        fields = ['id', 'employee', 'date', 'hours', 'shift']

class ScheduleSerializer(serializers.ModelSerializer):
    entries = WorkEntrySerializer(many=True, read_only=True)

    class Meta:
        model = Schedule
        fields = ['id', 'object_unit', 'period_start', 'period_end', 'entries']
