/* Three deterministic harness simulators — pure browser models, no network,
 * nothing executes user-provided code. Each mirrors a real MiniHarness
 * semantic from the matching module.
 *
 *  1. Context budget simulator  (Module 03): instructions, history, retrieved
 *     documents and tool output compete for a fixed budget; compaction
 *     reclaims space by dropping the oldest history first.
 *  2. Tool permission simulator (Module 08): every call is allowed, denied or
 *     needs approval — deny-by-default, destructive tools need a human.
 *  3. Checkpoint/recovery simulator (Module 05): interrupt a run, restore
 *     from the checkpoint and resume; the idempotent write does not repeat.
 */
"use strict";

(function () {

  /* ------------------------------------------------------------------ *
   * 1. Context budget                                                    *
   * ------------------------------------------------------------------ */
  function contextBudget() {
    var root = document.getElementById("ctx-sim");
    if (!root) { return; }

    var BUDGET = 100; // percent
    var PARTS = [
      { id: "ctx-instructions", label: "instructions", size: 25, fixed: true },
      { id: "ctx-history", label: "history", size: 30, fixed: false },
      { id: "ctx-retrieved", label: "retrieved docs", size: 15, fixed: false },
      { id: "ctx-tools", label: "tool output", size: 20, fixed: false }
    ];

    function render() {
      var used = PARTS.reduce(function (sum, part) { return sum + part.size; }, 0);
      document.getElementById("ctx-used").textContent = used + " / " + BUDGET;
      document.getElementById("ctx-used").className = used > BUDGET ? "sim-bad" : "sim-ok";
      PARTS.forEach(function (part) {
        var el = document.getElementById(part.id);
        el.style.width = Math.min(part.size, 100) / 2 + "%";
        el.textContent = part.label + " " + part.size;
      });
      if (used > BUDGET) {
        document.getElementById("ctx-note").textContent =
          "Budget exceeded (" + used + "/" + BUDGET + ") — the harness must compact " +
          "before the next model call, or the call fails mid-task.";
      } else {
        document.getElementById("ctx-note").textContent =
          "Fits: " + used + "/" + BUDGET + ". Compaction would drop the oldest " +
          "history first — instructions never move.";
      }
    }

    root.addEventListener("click", function (event) {
      var button = event.target.closest("button[data-grow]");
      if (button) {
        var part = PARTS.find(function (p) { return p.id === button.dataset.grow; });
        part.size += 10;
        render();
      }
    });
    document.addEventListener("click", function (event) {
      if (event.target.id === "ctx-compact") {
        var part = PARTS.find(function (p) { return p.id === "ctx-history"; });
        part.size = Math.max(0, part.size - 20);
        document.getElementById("ctx-compactions").textContent =
          "compaction: oldest history dropped (20 units reclaimed)";
        render();
      }
      if (event.target.id === "ctx-reset") {
        PARTS.forEach(function (part, index) { part.size = [25, 30, 15, 20][index]; });
        document.getElementById("ctx-compactions").textContent = "";
        render();
      }
    });
    render();
  }

  /* ------------------------------------------------------------------ *
   * 2. Tool permissions                                                  *
   * ------------------------------------------------------------------ */
  function toolPermissions() {
    var root = document.getElementById("perm-sim");
    if (!root) { return; }

    var RULES = [
      { tool: "read_file", verdict: "allow", reason: "read-only inside the workspace" },
      { tool: "list_files", verdict: "allow", reason: "listing is harmless" },
      { tool: "write_file", verdict: "allow", reason: "writes confined to the sandbox" },
      { tool: "delete_file", verdict: "ask", reason: "destructive — needs a human" },
      { tool: "send_email", verdict: "deny", reason: "no outbound channel in this harness" },
      { tool: "run_shell", verdict: "deny", reason: "no arbitrary execution, ever" }
    ];
    var CALLS = ["read_file", "write_file", "delete_file", "send_email", "run_shell", "list_files"];

    function verdictFor(tool) {
      var rule = RULES.find(function (r) { return r.tool === tool; });
      return rule || { verdict: "deny", reason: "no rule matches — deny by default" };
    }

    function render() {
      var trace = document.getElementById("perm-trace");
      trace.innerHTML = "";
      CALLS.forEach(function (tool) {
        var rule = verdictFor(tool);
        var li = document.createElement("li");
        li.className = rule.verdict === "allow" ? "tool" :
          (rule.verdict === "ask" ? "system" : "error");
        li.textContent = tool + " → " + rule.verdict + " (" + rule.reason + ")";
        trace.appendChild(li);
      });
      document.getElementById("perm-note").textContent =
        "4 of 6 tools are callable without a prompt; delete_file stops for a human; " +
        "two are refused outright. Unlisted tools are denied by default — a policy " +
        "that cannot be enumerated cannot be abused.";
    }

    document.addEventListener("click", function (event) {
      if (event.target.id === "perm-try-unlisted") {
        var trace = document.getElementById("perm-trace");
        var li = document.createElement("li");
        li.className = "error";
        li.textContent = "curl (unlisted) → deny (no rule allows tool 'curl' — deny by default)";
        trace.appendChild(li);
      }
      if (event.target.id === "perm-reset") {
        render();
      }
    });
    render();
  }

  /* ------------------------------------------------------------------ *
   * 3. Checkpoint and recovery                                           *
   * ------------------------------------------------------------------ */
  function checkpointRecovery() {
    var root = document.getElementById("ckpt-sim");
    if (!root) { return; }

    // a five-step run; step 3 is a write whose idempotency key is recorded
    var STEPS = [
      "step 1 · read_file('state.json') → OK",
      "step 2 · plan next actions → OK",
      "step 3 · write_file('report.md') → OK [side effect recorded]",
      "step 4 · read_file('report.md') → OK (verification)",
      "step 5 · final answer"
    ];
    var CHECKPOINT_AFTER = 3; // checkpoint taken after step 3
    var done = 0;             // steps completed in the current incarnation
    var interruptedAt = null;

    var trace = document.getElementById("ckpt-trace");
    var status = document.getElementById("ckpt-status");

    function render() {
      trace.innerHTML = "";
      for (var i = 0; i < done; i++) {
        var li = document.createElement("li");
        li.className = "tool";
        li.textContent = STEPS[i];
        if (i === CHECKPOINT_AFTER - 1) {
          li.className += " system";
          li.textContent += "  · checkpoint saved here";
        }
        trace.appendChild(li);
      }
      if (interruptedAt !== null) {
        var crash = document.createElement("li");
        crash.className = "error";
        crash.textContent = "INTERRUPTED after step " + interruptedAt +
          " — process gone, workspace state and checkpoint survive";
        trace.appendChild(crash);
      }
      status.textContent = done === 0 ? "idle" :
        (interruptedAt !== null ? "interrupted — restore and resume" :
          (done < STEPS.length ? "running (" + done + "/" + STEPS.length + ")" : "completed"));
    }

    document.addEventListener("click", function (event) {
      if (event.target.id === "ckpt-step" && done < STEPS.length) {
        done += 1;
        render();
      }
      if (event.target.id === "ckpt-interrupt" && done > 0 && done < STEPS.length) {
        interruptedAt = done;
        render();
      }
      if (event.target.id === "ckpt-restore") {
        if (interruptedAt !== null) {
          done = Math.min(interruptedAt, CHECKPOINT_AFTER);
          interruptedAt = null;
          var li = document.createElement("li");
          li.className = "system";
          li.textContent = "RESTORED from checkpoint (after step " + done + ") — side effect NOT repeated (idempotency key)";
          trace.appendChild(li);
          render();
        }
      }
      if (event.target.id === "ckpt-reset") {
        done = 0;
        interruptedAt = null;
        render();
      }
    });
    render();
  }

  contextBudget();
  toolPermissions();
  checkpointRecovery();
})();
