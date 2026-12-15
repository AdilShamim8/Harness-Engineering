/* Flashcards with spaced repetition (documented SM-2-lite algorithm).
 *
 * Rating a card schedules its next review:
 *   Again  → interval resets to 0 (due now); ease -0.20
 *   Hard   → interval * 1.2 days;               ease -0.05
 *   Good   → interval * ease (default 2.5);      ease unchanged
 *   Easy   → interval * ease * 1.3;             ease +0.05
 * Ease is clamped to [1.3, 3.0]; intervals to [0, 365] days. New cards
 * start with interval 0 (due immediately). Review history and next review
 * dates are kept per card in localStorage. Decks are fetched from data/
 * (same-origin); the module is documented in the page below the deck.
 */
"use strict";

(function () {
  var KEY = "harness-srs";
  var select = document.getElementById("deck-select");
  var card = document.getElementById("flash-card");
  var frontEl = document.getElementById("flash-front");
  var progressEl = document.getElementById("deck-progress");
  if (!select || !card) { return; }

  var deck = null;
  var deckName = select.value;
  var index = 0;
  var flipped = false;
  var records = {};

  function loadRecords() {
    try { records = JSON.parse(window.localStorage.getItem(KEY) || "{}"); }
    catch (error) { records = {}; }
  }

  function saveRecords() {
    window.localStorage.setItem(KEY, JSON.stringify(records));
  }

  function cardKey() {
    return deckName + ":" + index;
  }

  function recordFor(key) {
    if (!records[key]) {
      records[key] = { ease: 2.5, interval: 0, due: 0, reviews: 0, lapses: 0 };
    }
    return records[key];
  }

  function isDue(key) {
    var record = records[key];
    if (!record) { return true; }
    return Date.now() >= record.due;
  }

  function schedule(rating) {
    var key = cardKey();
    var record = recordFor(key);
    record.reviews += 1;
    if (rating === 0) {
      record.interval = 0;
      record.due = Date.now();
      record.lapses += 1;
      record.ease = Math.max(1.3, record.ease - 0.20);
    } else {
      var factor = rating === 1 ? 1.2 : (rating === 2 ? record.ease : record.ease * 1.3);
      record.interval = Math.min(365, Math.round(Math.max(1, record.interval) * factor));
      if (record.interval < 1) { record.interval = 1; }
      record.due = Date.now() + record.interval * 86400000;
      if (rating === 1) { record.ease = Math.max(1.3, record.ease - 0.05); }
      if (rating === 3) { record.ease = Math.min(3.0, record.ease + 0.05); }
    }
    saveRecords();
    render();
  }

  function dueCount() {
    if (!deck) { return 0; }
    var count = 0;
    for (var i = 0; i < deck.cards.length; i++) {
      if (isDue(deckName + ":" + i)) { count += 1; }
    }
    return count;
  }

  function nextDue() {
    if (!deck) { return null; }
    var best = null;
    for (var i = 0; i < deck.cards.length; i++) {
      var key = deckName + ":" + i;
      if (records[key] && (best === null || records[key].due < best)) {
        best = records[key].due;
      }
    }
    return best;
  }

  function render() {
    if (!deck || deck.cards.length === 0) { return; }
    index = Math.min(index, deck.cards.length - 1);
    var current = deck.cards[index];
    frontEl.textContent = flipped ? current.b : current.f;
    card.setAttribute("aria-label",
      flipped ? "Answer — rate your recall below"
              : "Question — press to reveal the answer");
    var record = records[cardKey()];
    var status = (index + 1) + " / " + deck.cards.length;
    if (record && record.reviews > 0) {
      status += " · reviews: " + record.reviews +
        " · next in " + Math.max(0, Math.ceil((record.due - Date.now()) / 86400000)) + " d";
    } else {
      status += " · new card";
    }
    progressEl.textContent = status;
    var due = document.getElementById("flash-due");
    if (due) {
      due.textContent = dueCount() + " due now in this deck";
    }
    var ratings = document.getElementById("flash-ratings");
    if (ratings) {
      ratings.hidden = !flipped;
    }
  }

  function loadPosition() {
    try { return parseInt(window.localStorage.getItem("he-flash-" + deckName) || "0", 10) || 0; }
    catch (error) { return 0; }
  }

  function savePosition() {
    try { window.localStorage.setItem("he-flash-" + deckName, String(index)); } catch (error) { }
  }

  function loadDeck() {
    deckName = select.value;
    index = loadPosition();
    flipped = false;
    fetch("data/" + deckName + ".json")
      .then(function (response) { return response.json(); })
      .then(function (data) {
        deck = data;
        render();
      })
      .catch(function () {
        frontEl.textContent = "Could not load the deck (open the site over http(s), not file://).";
      });
  }

  card.addEventListener("click", function () { flipped = !flipped; render(); });

  document.addEventListener("click", function (event) {
    if (event.target.id === "flash-flip") { flipped = !flipped; render(); }
    if (event.target.id === "flash-next") {
      if (deck) { index = (index + 1) % deck.cards.length; flipped = false; savePosition(); render(); }
    }
    if (event.target.id === "flash-prev") {
      if (deck) { index = (index - 1 + deck.cards.length) % deck.cards.length; flipped = false; savePosition(); render(); }
    }
    var rating = event.target.closest && event.target.closest("[data-rating]");
    if (rating) {
      schedule(Number(rating.dataset.rating));
    }
  });
  select.addEventListener("change", loadDeck);

  document.addEventListener("keydown", function (event) {
    if (event.target && /input|select|textarea/i.test(event.target.tagName)) { return; }
    if (event.code === "Space") { event.preventDefault(); flipped = !flipped; render(); }
    if (event.key === "ArrowRight") { document.getElementById("flash-next").click(); }
    if (event.key === "ArrowLeft") { document.getElementById("flash-prev").click(); }
    if (flipped && ["1", "2", "3", "4"].indexOf(event.key) >= 0) {
      schedule(Number(event.key) - 1);
    }
  });

  loadRecords();
  loadDeck();
})();
