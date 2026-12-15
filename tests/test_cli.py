"""Tests for the CLI surface: demo, run, replay, eval."""


from harness.cli import build_demo_harness, main


def test_demo_runs_and_reports(capsys):
    assert main(["demo"]) == 0
    out = capsys.readouterr().out
    assert "status        : completed" in out
    assert "notes/hello.txt" in out
    assert "turns         : 4" in out


def test_demo_trace_is_deterministic(capsys):
    main(["demo"])
    first = capsys.readouterr().out
    main(["demo"])
    second = capsys.readouterr().out
    assert first == second


def test_run_reports_answer_and_script_limit(capsys):
    assert main(["run", "--task", "write the note"]) == 0
    out = capsys.readouterr().out
    assert "final answer :" in out
    # D16: the CLI must say that the scripted model ignores the task text
    assert "scripted" in out and "ignores the" in out


def test_replay_renders_log(tmp_path, capsys):
    harness = build_demo_harness()
    harness.run("demo task")
    log_path = tmp_path / "log.jsonl"
    log_path.write_text(harness.events.to_jsonl(), encoding="utf-8")
    assert main(["replay", "--log", str(log_path)]) == 0
    out = capsys.readouterr().out
    assert "task_start" in out and "final_answer" in out


def test_eval_prints_comparison_table(capsys):
    assert main(["eval"]) == 0
    out = capsys.readouterr().out
    assert "minimal" in out and "verified" in out
    assert "suite: cli-eval-demo" in out


def test_no_command_prints_help(capsys):
    assert main([]) == 2
    assert "miniharness" in capsys.readouterr().out
