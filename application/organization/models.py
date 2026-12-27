from django.db import models
from core.models import Company, SoftDeleteModel, TimeStampedModel

class Department(TimeStampedModel, SoftDeleteModel):
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name='departments',
        verbose_name='Компания',
    )
    name = models.CharField('Название', max_length=255)

    class Meta:
        verbose_name = 'Подразделение'
        verbose_name_plural = 'Подразделения'
        unique_together = ('company', 'name')

    def __str__(self):
        return f'{self.company} / {self.name}'

class ObjectUnit(TimeStampedModel, SoftDeleteModel):
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='objects',
        verbose_name='Подразделение',
    )
    name = models.CharField('Название', max_length=255)
    address = models.CharField('Адрес', max_length=255, blank=True, default='')

    class Meta:
        verbose_name = 'Объект'
        verbose_name_plural = 'Объекты'
        unique_together = ('department', 'name')

    def __str__(self):
        return f'{self.department.name} / {self.name}'
