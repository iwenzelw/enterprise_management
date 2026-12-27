"""Общие утилиты валидации дат, булевых параметров и округления денежных сумм."""

from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from django.core.exceptions import ValidationError

def round_money(value: Decimal) -> Decimal:
    """Округляет денежную сумму до копеек по банковским правилам."""
    return value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

def parse_period(start_raw: str | None, end_raw: str | None) -> tuple[date, date]:
    """Проверяет и преобразует строковые даты начала и конца периода в date."""
    s_raw = (start_raw or '').strip()
    e_raw = (end_raw or '').strip()
    if not s_raw or not e_raw:
        raise ValidationError('Укажите даты начала и окончания периода.')
    try:
        p_start = date.fromisoformat(s_raw)
        p_end = date.fromisoformat(e_raw)
    except ValueError as exc:
        raise ValidationError('Некорректный формат даты (ожидается ГГГГ-ММ-ДД).') from exc
    if p_start > p_end:
        raise ValidationError('Дата начала периода не может быть позже даты окончания.')
    return p_start, p_end

def parse_bool(value) -> bool:
    """Преобразует строковое значение из формы/запроса в bool."""
    if isinstance(value, bool):
        return value
    return str(value or '').strip().lower() in ('1', 'true', 'yes', 'on', 'да')
