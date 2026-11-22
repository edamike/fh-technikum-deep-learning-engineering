"""Run `adk eval` on your golden dataset with the Qwen judge registered.

The plain `adk eval` CLI cannot resolve "QwenJudge:…" from evals/test_config.json,
because it never imports tests/qwen_judge.py. This script registers the judge
and then hands over to the normal ADK CLI. Every run is saved to
my_agent/.adk/eval_history/ and shows up in the Eval tab of
`adk web lecture6/04_testing_evaluation/scaffold`.

Renamed my_agent/ or your eval set? Change AGENT and EVAL_SET below.

Usage (works from any directory):

    .venv/bin/python lecture6/04_testing_evaluation/scaffold/run_adk_eval.py
    .venv/bin/python lecture6/04_testing_evaluation/scaffold/run_adk_eval.py <eval_id> [<eval_id> ...]
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "tests"))

import qwen_judge  # noqa: E402,F401  registers "QwenJudge:…" for test_config.json
from google.adk.cli import main  # noqa: E402

AGENT = "my_agent"
EVAL_SET = "my_agent.test.json"

eval_set = str(HERE / "evals" / EVAL_SET)
if len(sys.argv) > 1:
    eval_set += ":" + ",".join(sys.argv[1:])  # only these eval cases

sys.argv = [
    "adk", "eval", str(HERE / AGENT), eval_set,
    "--config_file_path", str(HERE / "evals" / "test_config.json"),
    "--print_detailed_results",
]
sys.exit(main())
