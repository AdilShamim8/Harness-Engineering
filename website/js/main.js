// Theme toggle with system preference + persistence.
(function () {
  var root = document.documentElement;
  var button = document.getElementById("theme-toggle");

  function stored() {
    try { return localStorage.getItem("he-theme"); } catch (err) { return null; }
  }

  function apply(theme) {
    root.setAttribute("data-theme", theme);
    try { localStorage.setItem("he-theme", theme); } catch (err) { /* private mode */ }
  }

  var initial = stored();
  if (!initial) {
    initial = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark" : "light";
  }
  root.setAttribute("data-theme", initial);

  if (button) {
    button.addEventListener("click", function () {
      apply(root.getAttribute("data-theme") === "dark" ? "light" : "dark");
    });
  }
})();
