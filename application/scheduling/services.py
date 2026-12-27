"""Доменные сервисы для графиков."""
from scheduling.models import Schedule, WorkEntry

def create_schedule(*, object_unit, period_start, period_end, actor):
    """Создать график для объекта."""
    # TODO: проверить, что actor имеет can_schedule и объект в его скоупе
    return Schedule.objects.create(
        object_unit=object_unit, period_start=period_start, period_end=period_end,
    )

def add_work_entry(*, schedule, employee, date, hours=0, shift=''):
    """Проставить смену/часы сотруднику в графике."""
    # TODO: проверить, что employee.object_unit == schedule.object_unit
    return WorkEntry.objects.create(
        schedule=schedule, employee=employee, date=date, hours=hours, shift=shift,
    )
