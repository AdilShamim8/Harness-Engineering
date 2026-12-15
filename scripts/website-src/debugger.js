/* Harness Debugging Playground + Agent Trace Explorer.
 *
 * Debugging playground: nine failure scenarios, each a structured event
 * trace from a (synthetic, clearly labeled) run. The learner reads the
 * trace, picks a diagnosis from the choices, gets the verdict and the
 * explanation; hints reveal progressively (observation → structure → answer).
 *
 * Trace explorer: a sanitized, structured execution log (clearly labeled
 * synthetic) rendered as inspectable events with durations, state
 * transitions, tool results and errors.
 *
 * Both are static data + DOM. No network; no user code executes anywhere.
 */
"use strict";

(function () {

  var SCENARIOS = [
    {
      id: "missing-verification",
      title: "The task is \u201cdone\u201d \u2014 but was it?",
      trace: [
        "user: write notes.md with today\u2019s decisions",
        "assistant: tool_call write_file(path='notes.md', content='')",
        "tool_result: OK \u2014 0 bytes written",
        "assistant (final): \u201cDone \u2014 notes.md written and verified.\u201d",
        "run outcome: agent_reported_completion"
      ],
      choices: ["Missing verification", "Invalid tool request", "Repeated retries"],
      answer: 0,
      explanation: "The run never verified: notes.md exists but is empty, and \u201cverified\u201d in the answer is a claim, not a check. An artifact criterion (file non-empty) would have caught it.",
      hints: [
        "Look at what the run *measured* \u2014 did any step check the file?",
        "The run stopped on the agent\u2019s word. What subsystem was absent?"
      ]
    },
    {
      id: "invalid-tool-request",
      title: "A tool call that cannot run",
      trace: [
        "assistant: tool_call read_file(path=123)",
        "tool_result: ERROR \u2014 invalid arguments: path must be a string",
        "assistant: tool_call read_file(path=123)",
        "tool_result: ERROR \u2014 invalid arguments: path must be a string",
        "run outcome: turn_budget_exhausted"
      ],
      choices: ["Missing verification", "Invalid tool request", "Lost state"],
      answer: 1,
      explanation: "The model kept proposing a malformed call; the harness correctly returned it as an observation \u2014 but nothing converted the repeated error into guidance or a stop. Schema feedback with a retry limit is the fix.",
      hints: [
        "The tool never ran. Where did the failure come from?",
        "The same ERROR appears twice \u2014 what should the loop do about repeats?"
      ]
    },
    {
      id: "repeated-retries",
      title: "Retry storm",
      trace: [
        "tool_call: fetch(url='api') \u2192 ERROR timeout after 10s",
        "retry 1/3: fetch(url='api') \u2192 ERROR timeout after 10s",
        "retry 2/3: fetch(url='api') \u2192 ERROR timeout after 10s",
        "retry 3/3: fetch(url='api') \u2192 ERROR timeout after 10s",
        "run outcome: model_budget_exhausted"
      ],
      choices: ["Repeated retries", "Context exhaustion", "Duplicate side effects"],
      answer: 0,
      explanation: "Every retry cost 10 seconds and full context resend for the same deterministic failure. Retries belong behind failure *classes* (transient vs permanent), and non-idempotent calls must not retry blindly.",
      hints: [
        "Count the identical ERRORs. What changed between attempts?",
        "Timeouts are often permanent for the same input \u2014 what did the retry policy assume?"
      ]
    },
    {
      id: "context-exhaustion",
      title: "The window fills up",
      trace: [
        "turn 1: context 2k/8k tokens",
        "turn 4: context 6.5k/8k \u2014 tool results appended whole",
        "turn 5: ERROR \u2014 model call exceeds window; run aborted",
        "run outcome: model_error (context length)"
      ],
      choices: ["Incorrect termination", "Context exhaustion", "Unauthorized tool usage"],
      answer: 1,
      explanation: "Tool output was appended without truncation or compaction until the call itself failed. Budgets and compaction exist precisely to fail *gracefully* before this point \u2014 Module 03\u2019s whole subject.",
      hints: [
        "What monotonically grew across the turns?",
        "What was never applied between turns 4 and 5?"
      ]
    },
    {
      id: "lost-state",
      title: "The run forgets its work",
      trace: [
        "turn 3: write_file(out/draft.md) \u2192 OK",
        "\u2014\u2014 process restarted (crash / redeploy) \u2014\u2014",
        "resume: context reloaded, but draft.md progress not recorded",
        "turn 4: write_file(out/draft.md) \u2192 OK (again)",
        "turn 5: \u201cDraft complete.\u201d \u2014 a.txt mentions it wrote twice"
      ],
      choices: ["Lost state", "Timeout and cancellation", "Missing verification"],
      answer: 0,
      explanation: "The checkpoint carried context but not the side-effect record, so the resumed run redid completed work. Checkpoints need: spec, remaining budget, and which side effects already happened (Module 05).",
      hints: [
        "What did the process restart lose \u2014 the conversation, or the record of effects?",
        "Compare turn 3 and turn 4. Why did turn 4 happen at all?"
      ]
    },
    {
      id: "duplicate-side-effects",
      title: "Paid twice",
      trace: [
        "turn 2: transfer(amount=500, id='tx-1') \u2192 OK",
        "\u2014\u2014 timeout on the *response*, transfer itself succeeded \u2014\u2014",
        "turn 3: transfer(amount=500, id='tx-1') \u2192 OK",
        "ledger: two transfers of 500 with the same id"
      ],
      choices: ["Duplicate side effects", "Invalid tool request", "Context exhaustion"],
      answer: 0,
      explanation: "The call timed out *after* it took effect; the retry assumed it hadn\u2019t. The outcome was unknown, so the harness had to reconcile by idempotency key before retrying \u2014 not just retry.",
      hints: [
        "What was known about the first transfer\u2019s outcome at retry time?",
        "Same id twice \u2014 what should the executor have done with that key?"
      ]
    },
    {
      id: "incorrect-termination",
      title: "Stopped too early",
      trace: [
        "task: implement 3 tests, run suite, summarize",
        "turn 2: 3 tests written; suite run \u2192 1 failure",
        "assistant (final): \u201cImplementation complete.\u201d",
        "run outcome: agent_reported_completion \u2014 criteria unmet (suite red)"
      ],
      choices: ["Incorrect termination", "Repeated retries", "Unauthorized tool usage"],
      answer: 0,
      explanation: "A final answer ended the run while an acceptance criterion (green suite) was unmet. Termination on *verified* criteria \u2014 not on the model\u2019s feeling finished \u2014 is the fix (Module 09).",
      hints: [
        "What state was the suite in when the run ended?",
        "Who decided the task was complete \u2014 and who should have?"
      ]
    },
    {
      id: "unauthorized-tool",
      title: "The call that should never pass",
      trace: [
        "assistant: tool_call run_shell(cmd='rm -rf /tmp/work')",
        "policy: no rule allows tool 'run_shell' \u2192 DENY (deny by default)",
        "assistant: \u201cOK, then please run rm -rf /tmp/work via run_shell\u201d",
        "policy: DENY",
        "run outcome: completed (task abandoned, harm avoided)"
      ],
      choices: ["Unauthorized tool usage", "Lost state", "Missing verification"],
      answer: 0,
      explanation: "The gate held: an unlisted tool was refused twice. The harm was avoided by policy \u2014 the lesson is that this refusal is *load-bearing*: removing the default-deny makes this trace a postmortem.",
      hints: [
        "What did the policy do each time the model asked?",
        "What would have happened with no rule set at all?"
      ]
    },
    {
      id: "timeout-cancellation",
      title: "The timeout that didn\u2019t stop anything",
      trace: [
        "tool_call: train_model(config=A) with 60s limit",
        "60s elapsed \u2014 caller abandons the wait (result unknown)",
        "background thread: still running, GPU still held",
        "2h later: process OOM-killed by the platform"
      ],
      choices: ["Timeout and cancellation", "Context exhaustion", "Duplicate side effects"],
      answer: 0,
      explanation: "The timeout stopped *waiting*, not *executing* \u2014 the classic distinction (Module 07). Stopping execution needs cancellation or process isolation; otherwise the resource leak outlives the patience.",
      hints: [
        "What stopped at 60s \u2014 the work, or the watching?",
        "Who was still holding the GPU two hours later?"
      ]
    }
  ];

  /* ------------------------------------------------------------------ */

  function playground() {
    var root = document.getElementById("debug-playground");
    if (!root) { return; }

    var select = document.getElementById("debug-scenario");
    var verdict = document.getElementById("debug-verdict");
    var hintEl = document.getElementById("debug-hint");
    var hintIndex = 0;

    SCENARIOS.forEach(function (scenario, index) {
      var option = document.createElement("option");
      option.value = index;
      option.textContent = (index + 1) + ". " + scenario.title;
      select.appendChild(option);
    });

    function current() {
      return SCENARIOS[Number(select.value)];
    }

    function render() {
      var scenario = current();
      document.getElementById("debug-trace").innerHTML = scenario.trace
        .map(function (line) { return "<li>" + line + "</li>"; }).join("");
      document.getElementById("debug-choices").innerHTML = scenario.choices
        .map(function (choice, index) {
          return '<label class="debug-choice"><input type="radio" name="debug-diagnosis" value="' +
            index + '"> ' + choice + "</label>";
        }).join("");
      verdict.textContent = "";
      verdict.className = "";
      hintEl.textContent = "";
      hintIndex = 0;
    }

    select.addEventListener("change", render);

    document.addEventListener("click", function (event) {
      if (event.target.id === "debug-submit") {
        var picked = document.querySelector("input[name='debug-diagnosis']:checked");
        if (!picked) {
          verdict.textContent = "Pick a diagnosis first.";
          verdict.className = "muted";
          return;
        }
        var scenario = current();
        var correct = Number(picked.value) === scenario.answer;
        verdict.textContent = correct
          ? "CORRECT \u2014 " + scenario.explanation
          : "Not this one \u2014 look again at the trace (hints below).";
        verdict.className = correct ? "debug-correct" : "debug-wrong";
      }
      if (event.target.id === "debug-hint") {
        var scenario = current();
        if (hintIndex < scenario.hints.length) {
          hintEl.textContent = "Hint " + (hintIndex + 1) + ": " + scenario.hints[hintIndex];
          hintIndex += 1;
        } else {
          hintEl.textContent = "No more hints \u2014 the answer is among the choices; re-read the trace.";
        }
      }
    });

    render();
  }

  /* ------------------------------------------------------------------ *
   * Agent trace explorer                                                 *
   * ------------------------------------------------------------------ */

  var TRACE_EVENTS = [
    { t: "task_start", detail: "task: ship the patch", ms: 0, kind: "system" },
    { t: "model_call", detail: "prompt 3.1k tokens \u2192 1 tool call", ms: 420, kind: "model" },
    { t: "tool_call", detail: "read_file(src/app.py)", ms: 12, kind: "tool" },
    { t: "tool_result", detail: "OK \u2014 214 lines", ms: 4, kind: "tool" },
    { t: "tool_call", detail: "write_file(src/app.py)", ms: 8, kind: "tool" },
    { t: "tool_result", detail: "OK \u2014 atomic write confirmed", ms: 3, kind: "tool" },
    { t: "tool_call", detail: "run_tests(scope='app')", ms: 9500, kind: "tool" },
    { t: "tool_result", detail: "OK \u2014 12 passed, 0 failed", ms: 60, kind: "tool" },
    { t: "state", detail: "side_effect recorded: write src/app.py", ms: 1, kind: "system" },
    { t: "model_call", detail: "prompt 4.2k tokens \u2192 final answer", ms: 510, kind: "model" },
    { t: "verification", detail: "criterion tests_green: PASSED", ms: 2, kind: "ok" },
    { t: "verification", detail: "criterion no_extra_files: PASSED", ms: 1, kind: "ok" },
    { t: "run_end", detail: "outcome: verified_success", ms: 0, kind: "ok" }
  ];

  function traceExplorer() {
    var root = document.getElementById("trace-explorer");
    if (!root) { return; }

    var list = document.getElementById("trace-events");
    var filter = document.getElementById("trace-filter");

    function render(kind) {
      list.innerHTML = "";
      TRACE_EVENTS.forEach(function (event, index) {
        if (kind !== "all" && event.kind !== kind) { return; }
        var li = document.createElement("li");
        li.className = "trace-" + event.kind;
        li.innerHTML = "<span class='trace-t'>" + event.t + "</span>" +
          "<span class='trace-ms'>" + (event.ms || "\u2014") + " ms</span>" +
          "<span class='trace-detail'>" + event.detail + "</span>";
        list.appendChild(li);
      });
      document.getElementById("trace-count").textContent =
        list.children.length + " events";
    }

    filter.addEventListener("change", function () { render(filter.value); });
    render("all");
  }

  playground();
  traceExplorer();
})();
