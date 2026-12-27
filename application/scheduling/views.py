"""Пример ViewSet с фильтрацией по скоупу.

Ключевое:
  - `get_queryset()` прогоняет qs через `scope_schedules(qs, user)`;
  - чтение — любому авторизованному (в пределах скоупа);
  - запись — только имеющим `can_schedule`.
"""
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from access.permissions import CanSchedule
from access.scoping import scope_schedules
from scheduling.models import Schedule
from scheduling.serializers import ScheduleSerializer

class ScheduleViewSet(viewsets.ModelViewSet):
    serializer_class = ScheduleSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]
        return [IsAuthenticated(), CanSchedule()]

    def get_queryset(self):
        qs = Schedule.objects.select_related('object_unit').prefetch_related('entries')
        return scope_schedules(qs, self.request.user)
