(function () {
  try {
    var preference = localStorage.getItem('revenuebench-twins-theme');
    if (preference === 'dark' || preference === 'light') document.documentElement.dataset.theme = preference;
  } catch (_) { /* The site still works without storage access. */ }
})();
