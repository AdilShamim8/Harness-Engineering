// Flashcards app — loads deck JSON shipped with the site; progress saved locally.
(function () {
  var select = document.getElementById("deck-select");
  var card = document.getElementById("flash-card");
  var frontEl = document.getElementById("flash-front");
  var progressEl = document.getElementById("deck-progress");
  if (!select || !card) return;

  var deck = null;
  var deckName = select.value;
  var index = 0;
  var flipped = false;

  function loadPosition() {
    try { return parseInt(localStorage.getItem("he-flash-" + deckName) || "0", 10) || 0; }
    catch (err) { return 0; }
  }

  function savePosition() {
    try { localStorage.setItem("he-flash-" + deckName, String(index)); } catch (err) { /* ignore */ }
  }

  function render() {
    if (!deck || deck.cards.length === 0) return;
    index = Math.min(index, deck.cards.length - 1);
    var current = deck.cards[index];
    frontEl.textContent = flipped ? current.b : current.f;
    card.setAttribute("aria-label", flipped ? "Answer. Press to see the question." : "Question. Press to reveal the answer.");
    progressEl.textContent = (index + 1) + " / " + deck.cards.length;
  }

  function loadDeck() {
    deckName = select.value;
    index = loadPosition();
    flipped = false;
    fetch("data/" + deckName + ".json")
      .then(function (response) { return response.json(); })
      .then(function (data) { deck = data; render(); })
      .catch(function () {
        frontEl.textContent = "Could not load the deck (open the site over http(s), not file://).";
      });
  }

  card.addEventListener("click", function () { flipped = !flipped; render(); });
  document.getElementById("flash-flip").addEventListener("click", function () { flipped = !flipped; render(); });
  document.getElementById("flash-next").addEventListener("click", function () {
    if (!deck) return;
    index = (index + 1) % deck.cards.length;
    flipped = false; savePosition(); render();
  });
  document.getElementById("flash-prev").addEventListener("click", function () {
    if (!deck) return;
    index = (index - 1 + deck.cards.length) % deck.cards.length;
    flipped = false; savePosition(); render();
  });
  select.addEventListener("change", loadDeck);

  document.addEventListener("keydown", function (event) {
    if (event.target && /input|select|textarea/i.test(event.target.tagName)) return;
    if (event.code === "Space") { event.preventDefault(); flipped = !flipped; render(); }
    if (event.key === "ArrowRight") { document.getElementById("flash-next").click(); }
    if (event.key === "ArrowLeft") { document.getElementById("flash-prev").click(); }
  });

  loadDeck();
})();
