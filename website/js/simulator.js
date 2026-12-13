// Agent loop simulator — a deterministic, hand-written model of the loop
// (Module 02). No network, no model calls, nothing executes user input.
(function () {
  var traceList = document.getElementById("sim-trace");
  var statusEl = document.getElementById("sim-status");
  if (!traceList || !statusEl) return;

  // The scripted story: a thrashing read (loop pathology caught by the
  // duplicate guard), an adaptation, a write, and a dishonest "done" that
  // verification refuses. All deterministic.
  var TURNS = [
    { kind: "model", text: "turn 1 · model → tool_call read_file(path='missing.txt')" },
    { kind: "tool", text: "tool_result: ERROR FileNotFoundError: not found: missing.txt" },
    { kind: "model", text: "turn 2 · model → tool_call read_file(path='missing.txt')  [duplicate #2]" },
    { kind: "tool", text: "tool_result: ERROR FileNotFoundError (identical call repeated)" },
    { kind: "model", text: "turn 3 · model → tool_call read_file(path='missing.txt')  [duplicate #3]" },
    { kind: "system", text: "LOOP DETECTED · identical call ≥ 3 — harness injects: 'use list_files first'" },
    { kind: "model", text: "turn 4 · model adapts → tool_call list_files()" },
    { kind: "tool", text: "tool_result: OK ['findings-draft.md', 'notes.txt']" },
    { kind: "model", text: "turn 5 · model → tool_call write_file(path='findings.md', …)" },
    { kind: "tool", text: "tool_result: OK wrote findings.md (14 lines)" },
    { kind: "model", text: "turn 6 · model → final answer: 'Done! findings.md is complete.'" },
    { kind: "error", text: "VERIFICATION FAILED · criterion 'read evidence before write' — no read_file before write. Claim rejected: status = failed_verification" }
  ];

  var index = 0;
  var timer = null;

  function render() {
    traceList.innerHTML = "";
    for (var i = 0; i < index; i++) {
      var item = document.createElement("li");
      item.className = TURNS[i].kind;
      item.textContent = TURNS[i].text;
      traceList.appendChild(item);
    }
    traceList.scrollTop = traceList.scrollHeight;
    if (index === 0) {
      statusEl.textContent = "idle — press Step turn";
    } else if (index < TURNS.length) {
      statusEl.textContent = "running — turn " + Math.ceil(index / 2);
    } else {
      statusEl.textContent = "final: failed_verification (harness decision)";
    }
  }

  function step() {
    if (index < TURNS.length) { index += 1; render(); }
  }

  function reset() {
    if (timer) { clearInterval(timer); timer = null; }
    index = 0;
    render();
  }

  document.getElementById("sim-step").addEventListener("click", function () {
    if (timer) { clearInterval(timer); timer = null; }
    step();
  });
  document.getElementById("sim-run").addEventListener("click", function () {
    if (timer) { clearInterval(timer); }
    timer = setInterval(function () {
      step();
      if (index >= TURNS.length) { clearInterval(timer); timer = null; }
    }, 650);
  });
  document.getElementById("sim-reset").addEventListener("click", reset);

  render();
})();
