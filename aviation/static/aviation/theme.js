(function () {
  function storedTheme() {
    try {
      return localStorage.getItem('theme');
    } catch (error) {
      return null;
    }
  }

  function applyTheme(theme) {
    var root = document.documentElement;
    root.dataset.theme = theme;
    root.setAttribute('data-bs-theme', theme);
    var isDark = theme === 'dark';
    document.querySelectorAll('[data-theme-toggle]').forEach(function (button) {
      button.setAttribute('aria-pressed', String(isDark));
      button.setAttribute('aria-label', isDark ? 'Switch to day theme' : 'Switch to night theme');
      button.title = isDark ? 'Day theme' : 'Night theme';
    });
  }

  var initialTheme = storedTheme() || (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
  applyTheme(initialTheme);

  document.addEventListener('DOMContentLoaded', function () {
    applyTheme(document.documentElement.dataset.theme || initialTheme);
    document.querySelectorAll('[data-theme-toggle]').forEach(function (button) {
      button.addEventListener('click', function () {
        var nextTheme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
        try {
          localStorage.setItem('theme', nextTheme);
        } catch (error) {
          // Theme still applies for this visit when storage is unavailable.
        }
        applyTheme(nextTheme);
      });
    });
  });
})();