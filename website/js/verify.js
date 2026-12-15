/* Homepage experiment: "the agent claims completion — is it done?"
 *
 * A functional, deterministic demonstration, not a decorative animation:
 * an agent is asked to create a file; its script is a bare claim ("done");
 * the learner toggles independent verification and observes the outcome
 * change from "completed" to "failed verification".
 *
 * Model of the run (mirrors harness/ semantics, hand-written and offline):
 *   - turn 1: the agent answers with text only — no tool calls, no file.
 *   - without verification: the run ends at "agent_reported_completion".
 *   - with verification: the acceptance criterion (file exists and is
 *     non-empty) is checked against artifacts; the file never existed,
 *     so the run ends at "failed_verification" with the reason shown.
 * Nothing executes user input; there is no network, no eval, no storage.
 */
"use strict";

(function () {
  var toggle = document.getElementById("vx-toggle");
  var button = document.getElementById("vx-run");
  var outcome = document.getElementById("vx-outcome");
  var events = document.getElementById("vx-events");
  var ask = document.getElementById("vx-ask");

  if (!toggle || !button || !outcome || !events) {
    return; // not on this page
  }

  var steps = [
    { kind: "system", text: "task: create plan.txt and verify it exists" },
    { kind: "model", text: "agent: \u201cDone! plan.txt is written and verified.\u201d" },
    { kind: "tool", text: "tool calls issued by the agent: none" },
    { kind: "system", text: "workspace artifacts: plan.txt \u2014 not found" }
  ];

  function render(verifyOn) {
    // the run and its verdict, recomputed from the same artifacts
    var lines = steps.slice();
    var artifacts = { filePresent: false };
    var claim = "Done! plan.txt is written and verified.";
    if (verifyOn) {
      lines.push({ kind: "check", text: "verification: file_exists(plan.txt) \u2192 FAILED (file never created)" });
      lines.push({ kind: "error", text: "outcome: failed_verification \u2014 the claim was not evidence" });
      outcome.className = "vx-fail";
      outcome.textContent = "FAILED VERIFICATION \u2014 the file never existed";
    } else {
      lines.push({ kind: "system", text: "no verification configured: the claim is accepted as completion" });
      lines.push({ kind: "ok", text: "outcome: agent_reported_completion \u2014 the run \u201csucceeded\u201d" });
      outcome.className = "vx-pass";
      outcome.textContent = "AGENT-REPORTED COMPLETION \u2014 accepted unchecked";
    }
    events.innerHTML = "";
    lines.forEach(function (step) {
      var li = document.createElement("li");
      li.className = step.kind;
      li.textContent = step.text;
      events.appendChild(li);
    });
    ask.setAttribute("aria-pressed", verifyOn ? "true" : "false");
  }

  button.addEventListener("click", function () {
    render(toggle.checked);
  });
  toggle.addEventListener("change", function () {
    render(toggle.checked);
  });

  // first paint: run once with verification off, so the lesson starts in
  // the trap and the learner flips the switch to escape it
  render(false);
})();
