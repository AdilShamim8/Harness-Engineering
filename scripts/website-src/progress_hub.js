/* Progress hub: export / import / reset of lesson completion state.
 * Lives on progress.html; the state shape is identical to progress.js
 * ({"lessons": {"01": {title, completedAt}}}). Export downloads JSON;
 * import reads a file; reset clears after a confirm. All local.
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

  function refresh() {
    var state = read();
    var done = Object.keys(state.lessons).sort();
    var list = document.getElementById("progress-list");
    if (done.length) {
      list.innerHTML = done.map(function (module) {
        var entry = state.lessons[module];
        return "<li>Module " + module + " — " + entry.title +
          " (completed " + entry.completedAt.slice(0, 10) + ")</li>";
      }).join("");
    } else {
      list.innerHTML = "<li>No lessons marked complete yet.</li>";
    }
    var counter = document.getElementById("progress-count");
    if (counter) {
      counter.textContent = done.length + " of 15 lessons marked complete.";
    }
  }

  function exportProgress() {
    var state = read();
    var blob = new Blob([JSON.stringify(state, null, 2)], {type: "application/json"});
    var link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "harness-progress.json";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(link.href);
  }

  function importProgress(file) {
    var reader = new FileReader();
    reader.onload = function () {
      try {
        var imported = JSON.parse(reader.result);
        if (!imported || typeof imported !== "object" || !imported.lessons) {
          throw new Error("not a progress file");
        }
        write(imported);
        refresh();
      } catch (error) {
        var note = document.getElementById("progress-note");
        note.textContent = "Import failed: not a valid progress file.";
      }
    };
    reader.readAsText(file);
  }

  function resetProgress() {
    if (window.confirm("Remove all lesson completion records from this browser?")) {
      write({ lessons: {} });
      refresh();
    }
  }

  document.addEventListener("click", function (event) {
    if (event.target.id === "progress-export") {
      exportProgress();
    }
    if (event.target.id === "progress-import") {
      document.getElementById("progress-file").click();
    }
    if (event.target.id === "progress-reset") {
      resetProgress();
    }
  });

  var fileInput = document.getElementById("progress-file");
  if (fileInput) {
    fileInput.addEventListener("change", function () {
      if (fileInput.files.length) {
        importProgress(fileInput.files[0]);
      }
    });
  }

  refresh();
})();
