/* Lesson progress: mark-as-complete, kept in the learner's browser only.
 *
 * Storage: localStorage key "harness-progress" -> JSON object
 *   {"lessons": {"01": {"title": …, "completedAt": ISO timestamp}, …}}
 * No network, no accounts, no identifiers — the data never leaves the
 * browser. Export/import/reset are provided by progress home on the
 * handbook page; this script only powers the per-lesson button.
 */
"use strict";

(function () {
  var KEY = "harness-progress";

  function read() {
    try {
      return JSON.parse(window.localStorage.getItem(KEY) || '{"lessons":{}}');
    } catch (error) {
      return { lessons: {} };
    }
  }

  function write(state) {
    window.localStorage.setItem(KEY, JSON.stringify(state));
  }

  function refresh(button, stateEl, module) {
    var state = read();
    var done = Boolean(state.lessons[module]);
    button.textContent = done ? "Completed — undo" : "Mark as complete";
    button.setAttribute("aria-pressed", done ? "true" : "false");
    if (stateEl) {
      stateEl.textContent = done
        ? "Marked complete on " + state.lessons[module].completedAt.slice(0, 10) + "."
        : "Not marked complete yet.";
    }
  }

  document.querySelectorAll(".lesson-complete").forEach(function (button) {
    var module = button.getAttribute("data-module");
    var stateEl = document.querySelector(
      '.lesson-complete-state[data-state="' + module + '"]');
    refresh(button, stateEl, module);

    button.addEventListener("click", function () {
      var state = read();
      if (state.lessons[module]) {
        delete state.lessons[module];
      } else {
        state.lessons[module] = {
          title: button.getAttribute("data-title"),
          completedAt: new Date().toISOString()
        };
      }
      write(state);
      refresh(button, stateEl, module);
    });
  });
})();
