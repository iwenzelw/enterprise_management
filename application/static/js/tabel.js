/**
 * Интерактивный модуль табеля Т-13:
 * 1. Подсветка ячеек при вводе часов и кодов (В, П, Б, ОТ, К, НН).
 * 2. Мгновенный пересчёт итогов строки («Дни / Ч.» и «Начислено ₽») на лету.
 * 3. Печать формы Т-13 по кнопке [data-action="print"].
 */
(function () {
    const OFF_CODES = new Set(['В', 'П', 'НН']);
    const LEAVE_CODES = new Set(['Б', 'ОТ', 'К']);

    function paintCell(input) {
        const val = (input.value || '').trim().toUpperCase();
        input.classList.remove('cell-work', 'cell-off', 'cell-leave');

        if (!val) return;
        if (OFF_CODES.has(val)) {
            input.classList.add('cell-off');
        } else if (LEAVE_CODES.has(val)) {
            input.classList.add('cell-leave');
        } else {
            input.classList.add('cell-work');
        }
    }

    function recalculateRow(row) {
        const rateType = row.getAttribute('data-rate-type') || '';
        const rateVal = parseFloat(row.getAttribute('data-rate-value') || '0');
        const workdaysNorm = parseInt(row.getAttribute('data-workdays-norm') || '22', 10);

        let workDays = 0;
        let totalHours = 0;

        row.querySelectorAll('.t13-cell').forEach(function (input) {
            const raw = (input.value || '').trim().toUpperCase().replace(',', '.');
            if (!raw) return;

            if (raw === 'К') {
                workDays += 1;
                totalHours += 8;
                return;
            }
            if (OFF_CODES.has(raw) || LEAVE_CODES.has(raw)) {
                return;
            }

            const num = parseFloat(raw);
            if (!Number.isNaN(num) && num > 0 && num <= 24) {
                workDays += 1;
                totalHours += num;
            }
        });

        const daysEl = row.querySelector('[data-role="row-days"]');
        const hoursEl = row.querySelector('[data-role="row-hours"]');
        const amountEl = row.querySelector('[data-role="row-amount"]');

        if (daysEl) daysEl.textContent = `${workDays} д.`;
        if (hoursEl) hoursEl.textContent = `${Number(totalHours.toFixed(2))} ч.`;

        if (amountEl && rateType && rateVal > 0) {
            let sum = 0;
            if (rateType === 'hourly') {
                sum = totalHours * rateVal;
            } else if (rateType === 'daily') {
                sum = workDays * rateVal;
            } else if (rateType === 'salary') {
                sum = (rateVal / Math.max(workdaysNorm, 1)) * workDays;
            }
            amountEl.textContent = `${sum.toFixed(2)} ₽`;
        }
    }

    document.addEventListener('DOMContentLoaded', function () {
        document.querySelectorAll('tr[data-emp-row]').forEach(function (row) {
            row.querySelectorAll('.t13-cell').forEach(function (cell) {
                paintCell(cell);
                cell.addEventListener('input', function () {
                    paintCell(cell);
                    recalculateRow(row);
                });
            });
        });

        document.querySelectorAll('[data-action="print"]').forEach(function (btn) {
            btn.addEventListener('click', function () {
                window.print();
            });
        });
    });
})();

// Мгновенная фильтрация строк табеля по ФИО или табельному номеру
document.addEventListener('DOMContentLoaded', function () {
    const searchInput = document.getElementById('t13LiveSearch');
    if (!searchInput) return;

    searchInput.addEventListener('input', function () {
        const q = searchInput.value.trim().toLowerCase();
        document.querySelectorAll('tr[data-emp-row]').forEach(function (row) {
            const hay = row.getAttribute('data-search') || '';
            row.hidden = Boolean(q && !hay.includes(q));
        });
    });
});
