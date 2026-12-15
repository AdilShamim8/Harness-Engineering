/* Interview study mode — question bank practice in the browser.
 *
 * The bank is generated into the page by scripts/build_website.py
 * (window.INTERVIEW_BANK). Features: category and difficulty filters,
 * answers hidden until revealed, bookmarks and review-needed marks per
 * question, all stored in localStorage. No accounts, no network.
 *
 * Provenance labels (ORIG / DERIVED) ship with each question and are
 * always displayed — never presented as authenticated company questions.
 */
"use strict";

(function () {
  var KEY = "harness-interview";
  var root = document.getElementById("study-mode");
  if (!root || !window.INTERVIEW_BANK) { return; }

  var BANK = window.INTERVIEW_BANK;
  var state = { bookmarks: {}, review: {} };
  try {
    state = JSON.parse(window.localStorage.getItem(KEY) || '{"bookmarks":{},"review":{}}');
  } catch (error) { /* fresh start */ }

  function save() {
    window.localStorage.setItem(KEY, JSON.stringify(state));
  }

  var category = "all";
  var difficulty = "all";

  function visible(question) {
    if (category !== "all" && question.category !== category) { return false; }
    if (difficulty !== "all" && question.difficulty !== difficulty) { return false; }
    return true;
  }

  function render() {
    var list = document.getElementById("study-list");
    list.innerHTML = "";
    var shown = 0;
    BANK.forEach(function (question) {
      if (!visible(question)) { return; }
      shown += 1;
      var item = document.createElement("li");
      item.className = "study-item";
      item.innerHTML =
        '<p class="study-q"><span class="study-diff diff-' + question.difficulty + '">' +
        question.difficulty + "</span> " + question.question + "</p>" +
        '<p class="study-meta">' + question.category + " · provenance: " +
        question.provenance +
        (state.bookmarks[question.id] ? ' · <span class="study-mark">★ bookmarked</span>' : "") +
        (state.review[question.id] ? ' · <span class="study-mark review">⚑ review needed</span>' : "") +
        "</p>" +
        '<p class="study-actions">' +
        '<button class="study-reveal" data-id="' + question.id + '" type="button">Show answer</button>' +
        '<button class="study-bookmark" data-id="' + question.id + '" type="button">' +
        (state.bookmarks[question.id] ? "Unbookmark" : "★ Bookmark") + "</button>" +
        '<button class="study-review" data-id="' + question.id + '" type="button">' +
        (state.review[question.id] ? "Clear review" : "⚑ Review needed") + "</button>" +
        "</p>" +
        '<p class="study-answer" id="answer-' + question.id + '" hidden>' +
        question.answer + "</p>";
      list.appendChild(item);
    });
    document.getElementById("study-count").textContent =
      shown + " of " + BANK.length + " questions";
  }

  document.addEventListener("click", function (event) {
    var button = event.target.closest("button");
    if (!button) { return; }
    if (button.classList.contains("study-reveal")) {
      var answer = document.getElementById("answer-" + button.dataset.id);
      answer.hidden = !answer.hidden;
      button.textContent = answer.hidden ? "Show answer" : "Hide answer";
    }
    if (button.classList.contains("study-bookmark")) {
      var id = button.dataset.id;
      if (state.bookmarks[id]) { delete state.bookmarks[id]; }
      else { state.bookmarks[id] = true; }
      save();
      render();
    }
    if (button.classList.contains("study-review")) {
      var rid = button.dataset.id;
      if (state.review[rid]) { delete state.review[rid]; }
      else { state.review[rid] = true; }
      save();
      render();
    }
  });

  var categorySelect = document.getElementById("study-category");
  var difficultySelect = document.getElementById("study-difficulty");
  if (categorySelect) {
    categorySelect.addEventListener("change", function () {
      category = categorySelect.value;
      render();
    });
  }
  if (difficultySelect) {
    difficultySelect.addEventListener("change", function () {
      difficulty = difficultySelect.value;
      render();
    });
  }

  render();
})();
