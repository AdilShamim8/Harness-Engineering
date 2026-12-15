/* Local search over the generated static index.
 *
 * The index is embedded on every page as a <script type="application/json">
 * island (id="search-index") — no fetch, so it works over file://, any
 * static host and offline. Ctrl/Cmd+K opens; type to filter; Enter follows
 * the top result; Esc closes. Results carry title, kind and a snippet
 * around the match. Nothing leaves the browser.
 */
"use strict";

(function () {
  var INDEX = [];

  function loadIndex() {
    var island = document.getElementById("search-index");
    if (!island) {
      return;
    }
    try {
      INDEX = JSON.parse(island.textContent).pages || [];
    } catch (error) {
      INDEX = [];
    }
  }

  function snippet(text, needle) {
    var at = text.toLowerCase().indexOf(needle.toLowerCase());
    if (at < 0) {
      return text.slice(0, 110);
    }
    var start = Math.max(0, at - 40);
    return (start > 0 ? "…" : "") + text.slice(start, at + 70).trim() + "…";
  }

  function find(query) {
    var needle = query.trim().toLowerCase();
    if (!needle) {
      return [];
    }
    var scored = [];
    INDEX.forEach(function (page) {
      var title = (page.title || "").toLowerCase();
      var text = page.text || "";
      var score = 0;
      if (title.indexOf(needle) >= 0) {
        score += 5;
      }
      var occurrences = text.toLowerCase().split(needle).length - 1;
      score += Math.min(occurrences, 8);
      if (score > 0) {
        scored.push({
          url: page.url,
          title: page.title,
          kind: page.kind,
          score: score,
          snippet: snippet(text, needle)
        });
      }
    });
    scored.sort(function (a, b) { return b.score - a.score; });
    return scored.slice(0, 12);
  }

  /* overlay markup (kept in JS so pages stay readable without JS) */
  function overlay() {
    var root = document.createElement("div");
    root.className = "search-overlay";
    root.hidden = true;
    root.innerHTML =
      '<div class="search-panel" role="dialog" aria-label="Search">' +
      '<input type="search" id="search-input" placeholder="Search the course…" ' +
      'aria-label="Search query" autocomplete="off">' +
      '<ul id="search-results" role="listbox" aria-label="Results"></ul>' +
      '<p class="search-hint">Enter opens the top result · Esc closes</p>' +
      "</div>";
    document.body.appendChild(root);
    return root;
  }

  var panel = overlay();
  var input = panel.querySelector("#search-input");
  var results = panel.querySelector("#search-results");

  function open() {
    loadIndex();
    panel.hidden = false;
    input.value = "";
    render([]);
    input.focus();
  }

  function close() {
    panel.hidden = true;
  }

  function render(items) {
    results.innerHTML = "";
    items.forEach(function (item, position) {
      var li = document.createElement("li");
      li.setAttribute("role", "option");
      li.setAttribute("aria-selected", position === 0 ? "true" : "false");
      li.innerHTML =
        '<a href="' + item.url + '">' +
        "<strong>" + item.title + "</strong> " +
        '<span class="search-kind">' + item.kind + "</span>" +
        '<span class="search-snippet">' + item.snippet + "</span>" +
        "</a>";
      results.appendChild(li);
    });
    if (!items.length) {
      var li = document.createElement("li");
      li.className = "search-empty";
      li.textContent = INDEX.length ? "No matches." : "Index unavailable.";
      results.appendChild(li);
    }
  }

  input.addEventListener("input", function () {
    render(find(input.value));
  });
  input.addEventListener("keydown", function (event) {
    if (event.key === "Enter") {
      var first = results.querySelector("li a");
      if (first) {
        window.location = first.getAttribute("href");
      }
    }
    if (event.key === "Escape") {
      close();
    }
  });
  panel.addEventListener("click", function (event) {
    if (event.target === panel) {
      close();
    }
  });

  document.addEventListener("keydown", function (event) {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      if (panel.hidden) {
        open();
      } else {
        close();
      }
    }
  });

  /* a visible search affordance for keyboard-free visitors */
  document.querySelectorAll("[data-search-open]").forEach(function (element) {
    element.addEventListener("click", open);
  });
})();
