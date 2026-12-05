(function () {
  'use strict';
  var toggle = document.getElementById('theme-toggle');
  var root = document.documentElement;
  function isDark() {
    return root.dataset.theme ? root.dataset.theme === 'dark' : window.matchMedia('(prefers-color-scheme: dark)').matches;
  }
  function labelTheme() {
    toggle.setAttribute('aria-label', 'Switch to ' + (isDark() ? 'light' : 'dark') + ' theme');
    toggle.setAttribute('aria-pressed', String(isDark()));
  }
  toggle.addEventListener('click', function () {
    root.dataset.theme = isDark() ? 'light' : 'dark';
    try { localStorage.setItem('revenuebench-twins-theme', root.dataset.theme); } catch (_) {}
    labelTheme();
  });
  labelTheme();

  var selector = document.getElementById('coverage-model');
  var list = document.getElementById('coverage-list');
  var description = document.getElementById('coverage-description');
  var cached;
  selector.addEventListener('change', async function () {
    var selected = selector.value;
    document.getElementById('kimi-coverage-note').hidden = selected !== 'kimi';
    try {
      if (!cached) {
        var response = await fetch('data.json');
        if (!response.ok) throw new Error('Cannot load measurements');
        cached = await response.json();
      }
      if (selector.value !== selected) return;
      var count = 0;
      var rows = cached.tasks.map(function (task) {
        var row = document.createElement('li');
        var name = document.createElement('span');
        var score = document.createElement('span');
        name.textContent = task.id;
        if (task[selected] == null) {
          score.textContent = 'not measured';
          score.className = 'unmeasured';
        } else {
          score.textContent = task[selected].toFixed(2);
          count++;
        }
        row.append(name, score);
        return row;
      });
      list.replaceChildren.apply(list, rows);
      description.textContent = count + ' of 10 tasks measured · run ' + cached.runs[selected];
    } catch (_) {
      description.textContent = 'Could not load coverage. Read the source results notes for the measurements.';
    }
  });

  selector.disabled = false;

  var navLinks = document.querySelectorAll('nav a');
  if ('IntersectionObserver' in window) {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        navLinks.forEach(function (link) {
          if (link.hash === '#' + entry.target.id) link.setAttribute('aria-current', 'location');
          else link.removeAttribute('aria-current');
        });
      });
    }, {rootMargin: '-15% 0px -70% 0px'});
    document.querySelectorAll('main section[id]').forEach(function (section) { observer.observe(section); });
  }
})();
