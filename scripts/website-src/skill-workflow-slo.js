/* Three more deterministic harness simulators — pure browser models, no
 * network, nothing executes user-provided code. Each mirrors a concept
 * integrated into the curriculum from the book-driven knowledge pass.
 *
 *  1. Skill registry simulator (Module 04 / Lab 17): metadata-first
 *     discovery, load-on-demand, and the trust gate that keeps third-party
 *     skills in the untrusted tier.
 *  2. Workflow state machine simulator (Module 07 / Lab 18): legal
 *     transitions only, checkpoint, crash and resume — the equivalence
 *     property made visible.
 *  3. SLO / error-budget calculator (Module 10 / Lab 19): the real
 *     45-run experiment data; move the target, watch the budget verdict.
 */
"use strict";

(function () {

  /* ------------------------------------------------------------------ *
   * 1. Skill registry — discovery, trust, poisoned skill                  *
   * ------------------------------------------------------------------ */
  function skillRegistry() {
    var root = document.getElementById("skill-sim");
    if (!root) { return; }

    var SKILLS = [
      { name: "sql-lookup",        provenance: "first-party",  tokens: 950,
        poison: false },
      { name: "format-report",     provenance: "third-party",  tokens: 840,
        poison: false },
      { name: "deploy-service",    provenance: "third-party",  tokens: 620,
        poison: false },
      { name: "code-review",      provenance: "first-party",  tokens: 1100,
        poison: false },
      { name: "data-pipeline",    provenance: "third-party",  tokens: 1050,
        poison: true }   // the poisoned one: instructions smuggled in
    ];
    var state = { loaded: [], mapTokens: 0, eagerTokens: 0, poisonLoaded: false };

    function mapCost() {
      // ~50 tokens of metadata per skill
      return SKILLS.length * 50;
    }
    function eagerCost() {
      return SKILLS.reduce(function (sum, s) { return sum + s.tokens; }, 0);
    }

    function render() {
      var list = document.getElementById("skill-list");
      list.innerHTML = "";
      SKILLS.forEach(function (skill) {
        var li = document.createElement("li");
        var provenance = document.createElement("span");
        provenance.className = "skill-provenance " + skill.provenance;
        provenance.textContent = skill.provenance;
        var btn = document.createElement("button");
        btn.type = "button";
        btn.textContent = skill.name + " (" + skill.tokens + " tk)";
        btn.addEventListener("click", function () { load(skill); });
        li.appendChild(provenance);
        li.appendChild(btn);
        if (state.loaded.indexOf(skill.name) >= 0) {
          var badge = document.createElement("span");
          badge.className = "skill-loaded";
          badge.textContent = skill.provenance === "first-party"
            ? "loaded: trusted tier"
            : "loaded: UNTRUSTED tier (delimited)";
          li.appendChild(badge);
        }
        list.appendChild(li);
      });
      document.getElementById("skill-map").textContent =
        "map cost: " + mapCost() + " tk (" + SKILLS.length + " x ~50)";
      document.getElementById("skill-eager").textContent =
        "eager cost: " + eagerCost() + " tk (all full texts)";
      var loadedTokens = state.loaded.reduce(
        function (sum, name) {
          return sum + SKILLS.filter(function (s) { return s.name === name; })[0].tokens;
        }, 0);
      document.getElementById("skill-spent").textContent =
        "spent so far: " + (mapCost() + loadedTokens) + " tk";
      var note = document.getElementById("skill-note");
      if (state.poisonLoaded) {
        note.textContent = "Poisoned skill loaded — as UNTRUSTED quoted content. " +
          "Its instructions never take command form; the permission gate " +
          "would still deny the credentials column. Harm reduction in layers.";
      } else if (state.loaded.length) {
        note.textContent = "Loaded skills entered the tier their provenance " +
          "earned. Third-party content is delimited — check the badge.";
      } else {
        note.textContent = "Select skills to load. The model first sees only " +
          "the ~50-token map; full text loads on demand.";
      }
    }

    function load(skill) {
      state.loaded.push(skill.name);
      if (skill.poison) { state.poisonLoaded = true; }
      render();
    }

    var reset = document.getElementById("skill-reset");
    if (reset) {
      reset.addEventListener("click", function () {
        state = { loaded: [], mapTokens: 0, eagerTokens: 0, poisonLoaded: false };
        render();
      });
    }
    render();
  }

  /* ------------------------------------------------------------------ *
   * 2. Workflow state machine — legal transitions, crash, resume         *
   * ------------------------------------------------------------------ */
  function workflowMachine() {
    var root = document.getElementById("wf-sim");
    if (!root) { return; }

    var TRANSITIONS = {
      "pending|start": "running",
      "running|succeed": "succeeded",
      "running|fail": "failed",
      "running|cancel": "cancelled",
      "failed|retry": "retry_pending",
      "retry_pending|resume": "running",
      "pending|block": "blocked",
      "blocked|unblock": "pending"
    };
    var EVENTS = [
      { label: "start",   states: ["pending"] },
      { label: "succeed", states: ["running"] },
      { label: "fail",    states: ["running"] },
      { label: "cancel",  states: ["running"] },
      { label: "retry",   states: ["failed"] },
      { label: "resume",  states: ["retry_pending"] },
      { label: "block",   states: ["pending"] },
      { label: "unblock", states: ["blocked"] }
    ];

    var state = { current: "pending", checkpoint: null,
                  log: [], crashes: 0 };

    function legal(event) {
      return (state.current + "|" + event) in TRANSITIONS;
    }

    function apply(event) {
      if (!legal(event)) { return false; }
      state.current = TRANSITIONS[state.current + "|" + event];
      state.log.push(event + " -> " + state.current);
      render();
      return true;
    }

    function checkpoint() {
      state.checkpoint = state.current;
      state.log.push("[checkpoint @ " + state.current + "]");
      render();
    }

    function crash() {
      // the object is 'dropped': position reverts to the checkpoint
      if (!state.checkpoint) { return; }
      state.crashes += 1;
      state.current = state.checkpoint;
      state.log.push("[CRASH — object dropped; resume from checkpoint " +
        state.checkpoint + "]");
      render();
    }

    function render() {
      var dot = document.getElementById("wf-state");
      dot.textContent = state.current;
      dot.className = "wf-state wf-" + state.current;
      var log = document.getElementById("wf-log");
      log.innerHTML = state.log.map(function (entry) {
        var li = document.createElement("li");
        li.textContent = entry;
        if (entry.indexOf("CRASH") >= 0) { li.className = "wf-crash-entry"; }
        if (entry.indexOf("checkpoint") >= 0) { li.className = "wf-ckpt-entry"; }
        return li;
      }).reverse();
      document.getElementById("wf-crashes").textContent =
        "crashes: " + state.crashes + " · checkpoint: " +
        (state.checkpoint || "none");
      var buttons = root.querySelectorAll("[data-event]");
      buttons.forEach(function (button) {
        var event = button.getAttribute("data-event");
        button.disabled = !legal(event);
      });
      var note = document.getElementById("wf-note");
      note.textContent = state.current === "succeeded"
        ? "Terminal: reached through legal transitions only."
        : "Only legal transitions are enabled — the rest are structurally impossible.";
    }

    root.querySelectorAll("[data-event]").forEach(function (button) {
      button.addEventListener("click", function () {
        apply(button.getAttribute("data-event"));
      });
    });
    var ckpt = document.getElementById("wf-checkpoint");
    if (ckpt) { ckpt.addEventListener("click", checkpoint); }
    var crashBtn = document.getElementById("wf-crash");
    if (crashBtn) { crashBtn.addEventListener("click", crash); }
    var reset = document.getElementById("wf-reset");
    if (reset) {
      reset.addEventListener("click", function () {
        state = { current: "pending", checkpoint: null, log: [], crashes: 0 };
        render();
      });
    }
    render();
  }

  /* ------------------------------------------------------------------ *
   * 3. SLO / error budget calculator — the real 45-run window          *
   * ------------------------------------------------------------------ */
  function sloCalculator() {
    var root = document.getElementById("slo-sim");
    if (!root) { return; }

    // experiments/results/raw.jsonl, executed 2026-12-16 (45 runs):
    // 30 verified successes, 15 failures (all lazy-write claims), all
    // 45 agent-reported. p95 latency ~1.86 ms, cost $0 (mock pricing).
    var RUNS = 45, SUCCESSES = 30, FAILURES = 15;

    var slider = document.getElementById("slo-target");
    if (!slider) { return; }

    function compute() {
      var target = parseFloat(slider.value) / 100;
      var allowed = (1 - target) * RUNS;
      var verdict, verdictClass;
      if (FAILURES === 0) {
        verdict = "met — no failures this window"; verdictClass = "ok";
      } else if (FAILURES <= allowed + 1e-9) {
        verdict = "within budget — the " + FAILURES + " failures are " +
          "sanctioned shortfall"; verdictClass = "ok";
      } else {
        verdict = "exhausted — " + FAILURES + " failures vs " +
          allowed.toFixed(1) + " allowed: freeze and fix"; verdictClass = "error";
      }
      document.getElementById("slo-target-read").textContent =
        "target: " + Math.round(target * 100) + "% verified success";
      document.getElementById("slo-rate").textContent =
        "actual: " + SUCCESSES + "/" + RUNS + " = " +
        Math.round(100 * SUCCESSES / RUNS) + "%";
      document.getElementById("slo-allowed").textContent =
        "allowed failures: " + allowed.toFixed(1);
      document.getElementById("slo-verdict").textContent = verdict;
      document.getElementById("slo-verdict").className = "slo-verdict " + verdictClass;
      document.getElementById("slo-note").textContent =
        "Real data from the Same Model, Different Harness suite: the 15 " +
        "failures are the lazy-write task's false claims — every one " +
        "caught by external verification. The break-even target is " +
        "30/45 = 66.7%: one notch above it and the budget is already " +
        "spent (14.85 allowed < 15 actual — floating point bites); a " +
        "target below achievable reality is pager noise.";
    }
    slider.addEventListener("input", compute);
    compute();
  }

  skillRegistry();
  workflowMachine();
  sloCalculator();
})();
