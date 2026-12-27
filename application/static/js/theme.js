/**
 * Переключение светлой и тёмной темы интерфейса (data-theme="dark")
 * с сохранением выбора пользователя в localStorage.
 */
(function () {
    const STORAGE_KEY = 'em_ui_theme';
    const root = document.documentElement;

    function applyTheme(theme) {
        if (theme === 'dark') {
            root.setAttribute('data-theme', 'dark');
        } else {
            root.removeAttribute('data-theme');
        }
    }

    // Применяем сохранённую тему при загрузке страницы
    const saved = localStorage.getItem(STORAGE_KEY) || 'dark';
    applyTheme(saved);

    document.addEventListener('DOMContentLoaded', function () {
        const toggleBtn = document.getElementById('themeToggle');
        if (!toggleBtn) return;

        toggleBtn.addEventListener('click', function () {
            const isDark = root.getAttribute('data-theme') === 'dark';
            const nextTheme = isDark ? 'light' : 'dark';
            applyTheme(nextTheme);
            localStorage.setItem(STORAGE_KEY, nextTheme);
        });
    });
})();
