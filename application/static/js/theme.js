/**
 * Переключение светлой и тёмной темы с автоматической сменой иконки (☾ / ☀).
 */
(function () {
    const STORAGE_KEY = 'em_ui_theme';
    const root = document.documentElement;

    function currentTheme() {
        return root.dataset.theme === 'dark' ? 'dark' : 'light';
    }

    function updateToggleButtons(theme) {
        const isDark = theme === 'dark';
        document.querySelectorAll('[data-theme-toggle]').forEach(function (btn) {
            btn.setAttribute('aria-pressed', String(isDark));
            btn.setAttribute('title', isDark ? 'Включить светлую тему' : 'Включить тёмную тему');
            const icon = btn.querySelector('[data-theme-icon]');
            if (icon) {
                icon.textContent = isDark ? '☀' : '☾';
            }
        });
    }

    function setTheme(theme, persist) {
        root.dataset.theme = theme;
        updateToggleButtons(theme);
        if (persist) {
            try {
                window.localStorage.setItem(STORAGE_KEY, theme);
            } catch (e) {}
        }
    }

    let initialTheme = 'light';
    try {
        const saved = window.localStorage.getItem(STORAGE_KEY);
        if (saved === 'light' || saved === 'dark') {
            initialTheme = saved;
        }
    } catch (e) {}

    setTheme(initialTheme, false);

    document.addEventListener('DOMContentLoaded', function () {
        updateToggleButtons(currentTheme());
    });

    document.addEventListener('click', function (event) {
        if (!(event.target instanceof Element)) return;
        if (event.target.closest('[data-theme-toggle]')) {
            setTheme(currentTheme() === 'dark' ? 'light' : 'dark', true);
        }
    });
})();
