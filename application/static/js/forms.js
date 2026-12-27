/**
 * Вспомогательные функции для форм: быстрая подстановка дат («1-е число», «Сегодня»).
 */
(function () {
    function formatIsoDate(dateObj) {
        const y = dateObj.getFullYear();
        const m = String(dateObj.getMonth() + 1).padStart(2, '0');
        const d = String(dateObj.getDate()).padStart(2, '0');
        return `${y}-${m}-${d}`;
    }

    document.addEventListener('DOMContentLoaded', function () {
        document.querySelectorAll('[data-date-preset]').forEach(function (btn) {
            btn.addEventListener('click', function () {
                const targetId = btn.getAttribute('data-target');
                const input = document.getElementById(targetId);
                if (!input) return;

                const now = new Date();
                if (btn.getAttribute('data-date-preset') === 'first_day') {
                    now.setDate(1);
                }
                input.value = formatIsoDate(now);
            });
        });
    });
})();
