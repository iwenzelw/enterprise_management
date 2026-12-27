"""Контроллер финансового раздела Рабочей области (/work/finance/).

ВАЖНО ПО АРХИТЕКТУРЕ:
В этом файле НЕТ финансовых расчётов (формул, умножения часов/дней, переноса долга).
Вся математика вынесена в сервисный слой: application/finance/services.py.
Задача этого контроллера (View) — только:
1. Проверить право доступа к разделу (dispatch).
2. Собрать данные из БД с учётом области видимости (scoping) для отрисовки шаблона (get_context_data).
3. Принять ввод из HTML-форм, передать в функции finance/services.py и показать уведомление (post).
"""

from datetime import date

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import TemplateView

from access.permissions import Permission, has_permission
from access.scoping import scope_employees, scope_objects
from finance.models import Payment, PaymentRate, Payout, PettyCash
from finance.services import (
    close_petty_cash_report,
    issue_petty_cash,
    make_payout,
    recalculate_employee_period,
    set_rate,
)

class WorkFinanceView(LoginRequiredMixin, TemplateView):
    """Экран ставок (Оклад / Почасовая / Дневная), расчётных ведомостей, выплат и подотчёта."""

    template_name = 'work/finance/index.html'

    def dispatch(self, request, *args, **kwargs):
        """Шаг 1 жизненного цикла запроса: проверка авторизации и прав входа в раздел Финансы."""
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        # В раздел пускаем тех, у кого есть хотя бы одно финансовое право или право полного просмотра
        can_view = any(
            has_permission(request.user, p)
            for p in (Permission.SET_RATES, Permission.PAYOUT, Permission.PETTY_CASH, Permission.VIEW_ALL)
        )
        if not can_view:
            messages.error(request, 'У вас нет доступа к финансовому разделу.')
            return redirect('work_dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        """Шаг 2 (GET-запрос): подготовка данных для HTML-шаблонов (_rates, _payments, _petty_cash)."""
        ctx = super().get_context_data(**kwargs)
        user = self.request.user

        # Режем список сотрудников и объектов строго по области видимости текущего пользователя
        employees_qs = scope_employees(user).select_related('object_unit__department').order_by('full_name')
        objects_qs = scope_objects(user).select_related('department').order_by('department__name', 'name')

        # Словари {id: название}, чтобы в таблице ставок выводить имена, а не числовые ID
        obj_map = {o.id: f'{o.department.name} / {o.name}' for o in objects_qs}
        emp_map = {e.id: e.full_name for e in employees_qs}

        rates = list(PaymentRate.objects.all().order_by('-id'))
        for r in rates:
            if r.scope_type == PaymentRate.ScopeType.OBJECT_UNIT:
                r.target_label = f'Объект: {obj_map.get(r.scope_id, f"ID {r.scope_id}")}'
            else:
                r.target_label = f'Сотрудник: {emp_map.get(r.scope_id, f"ID {r.scope_id}")}'

        # Загружаем ведомости и подотчётные суммы только по доступным пользователю сотрудникам
        emp_ids = employees_qs.values_list('id', flat=True)
        payments = (
            Payment.objects.filter(employee_id__in=emp_ids)
            .select_related('employee__object_unit', 'rate')
            .prefetch_related('payouts__accountant')
            .order_by('-period_start', 'employee__full_name')
        )
        petty_cash_list = (
            PettyCash.objects.filter(employee_id__in=emp_ids)
            .select_related('employee', 'accountant')
            .order_by('-issued_at', '-id')
        )

        today = date.today()
        ctx.update({
            'rates_list': rates,
            'rate_types': PaymentRate.RateType.choices,  # Варианты: Почасовая, Посуточная, Оклад
            'payments_list': payments,
            'petty_cash_list': petty_cash_list,
            'employees_list': employees_qs,
            'objects_list': objects_qs,
            'payout_types': Payout.PayoutType.choices,   # Варианты: Аванс, Зарплата, Премия
            'can_set_rates': has_permission(user, Permission.SET_RATES),
            'can_payout': has_permission(user, Permission.PAYOUT),
            'can_petty_cash': has_permission(user, Permission.PETTY_CASH),
            'default_start': today.replace(day=1).isoformat(),
            'default_end': today.isoformat(),
            'today_iso': today.isoformat(),
        })
        return ctx

    def post(self, request, *args, **kwargs):
        """Шаг 3 (POST-запрос): маршрутизация нажатой кнопки формы в метод _action_<имя>."""
        action = request.POST.get('action')
        handler = getattr(self, f'_action_{action}', None)
        if handler:
            try:
                handler(request)
            except (ValidationError, PermissionDenied, ValueError) as exc:
                # Любая ошибка валидации или прав из services.py красиво показывается пользователю
                messages.error(request, str(exc))
        return redirect('work_finance')

    def _action_create_rate(self, request):
        """Вызывает finance.services.set_rate для сохранения новой ставки."""
        target = request.POST.get('rate_target', '')
        rate_type = request.POST.get('rate_type', PaymentRate.RateType.HOURLY)
        valid_from_raw = request.POST.get('valid_from', '').strip()

        if target.startswith('obj:'):
            scope_type = PaymentRate.ScopeType.OBJECT_UNIT
            scope_id = int(target.split(':', 1)[1])
        elif target.startswith('emp:'):
            scope_type = PaymentRate.ScopeType.EMPLOYEE
            scope_id = int(target.split(':', 1)[1])
        else:
            raise ValidationError('Выберите объект или сотрудника для назначения ставки.')

        rate_obj = set_rate(
            request.user,
            scope_type=scope_type,
            scope_id=scope_id,
            rate_type=rate_type,
            rate=request.POST.get('rate'),
            valid_from=date.fromisoformat(valid_from_raw) if valid_from_raw else None,
        )
        messages.success(
            request,
            f'Ставка {rate_obj.rate} руб. ({rate_obj.get_rate_type_display()}) сохранена.',
        )

    def _action_accrue_payment(self, request):
        """Вызывает finance.services.recalculate_employee_period для расчёта ведомости за период."""
        if not has_permission(request.user, Permission.SET_RATES):
            raise PermissionDenied('Недостаточно прав для формирования начислений.')

        emp = get_object_or_404(scope_employees(request.user), pk=int(request.POST.get('employee_id', 0)))
        start_raw = request.POST.get('period_start', '').strip()
        end_raw = request.POST.get('period_end', '').strip()
        if not (start_raw and end_raw):
            raise ValidationError('Укажите даты начала и окончания периода.')

        payment = recalculate_employee_period(
            emp,
            date.fromisoformat(start_raw),
            date.fromisoformat(end_raw),
            actor=request.user,
            bonus=request.POST.get('bonus', '0'),
            deduction=request.POST.get('deduction', '0'),
            comment=request.POST.get('comment', ''),
        )
        messages.success(request, f'Ведомость для «{emp.full_name}» обновлена: к выплате {payment.total_payable} руб.')

    def _action_make_payout(self, request):
        """Вызывает finance.services.make_payout для проведения аванса или зарплаты с датой."""
        payment = get_object_or_404(Payment, pk=request.POST.get('payment_id'))
        date_raw = request.POST.get('date', '').strip()
        if not date_raw:
            raise ValidationError('Укажите дату выплаты.')

        payout = make_payout(
            request.user,
            payment=payment,
            amount=request.POST.get('amount'),
            payout_date=date.fromisoformat(date_raw),
            payout_type=request.POST.get('payout_type', Payout.PayoutType.SALARY),
            comment=request.POST.get('comment', ''),
        )
        messages.success(request, f'{payout.get_payout_type_display()} {payout.amount} руб. от {payout.date} проведён.')

    def _action_issue_petty_cash(self, request):
        """Вызывает finance.services.issue_petty_cash для выдачи подотчётных средств."""
        emp = get_object_or_404(scope_employees(request.user), pk=int(request.POST.get('employee_id', 0)))
        date_raw = request.POST.get('issued_at', '').strip()
        if not date_raw:
            raise ValidationError('Укажите дату выдачи подотчёта.')

        pc = issue_petty_cash(
            request.user,
            employee=emp,
            amount=request.POST.get('amount'),
            issued_at=date.fromisoformat(date_raw),
            report=request.POST.get('report', ''),
        )
        messages.success(request, f'Выдано в подотчёт {pc.amount} руб. ({emp.full_name}).')

    def _action_close_petty_cash(self, request):
        """Вызывает finance.services.close_petty_cash_report для приёма отчёта по подотчёту."""
        pc = get_object_or_404(PettyCash, pk=request.POST.get('petty_cash_id'))
        date_raw = request.POST.get('reported_at', '').strip()
        if not date_raw:
            raise ValidationError('Укажите дату сдачи отчёта.')

        close_petty_cash_report(
            request.user,
            petty_cash=pc,
            spent_amount=request.POST.get('spent_amount', '0'),
            reported_at=date.fromisoformat(date_raw),
            report=request.POST.get('report', ''),
        )
        messages.success(request, f'Отчёт по подотчёту №{pc.id} принят.')
