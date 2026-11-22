"""Run `adk eval` on the golden dataset with the Qwen judge registered.

The plain `adk eval` CLI cannot resolve "QwenJudge:…" from evals/test_config.json,
because it never imports tests/qwen_judge.py. This script registers the judge
and then hands over to the normal ADK CLI.

`adk web` only lists eval sets stored in the agent folder as
<eval_set_id>.evalset.json, so the script first copies
evals/travel_planner.test.json there (gitignored; edit the evals/ file, not
the copy). Every run is saved to travel_planner/.adk/eval_history/ and shows
up in the Eval tab of `adk web lecture6/04_testing_evaluation/solution`.

Usage (works from any directory):

    .venv/bin/python lecture6/04_testing_evaluation/solution/run_adk_eval.py
    .venv/bin/python lecture6/04_testing_evaluation/solution/run_adk_eval.py negative_off_topic_meaning_of_life
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "tests"))

import qwen_judge  # noqa: E402,F401  registers "QwenJudge:…" for test_config.json
from google.adk.cli import main  # noqa: E402

source = HERE / "evals" / "travel_planner.test.json"
agent_dir = HERE / "travel_planner"
eval_set_id = json.loads(source.read_text())["eval_set_id"]
copy = agent_dir / f"{eval_set_id}.evalset.json"
copy.write_text(source.read_text())

eval_set = str(copy)
if len(sys.argv) > 1:
    eval_set += ":" + ",".join(sys.argv[1:])  # only these eval cases

sys.argv = [
    "adk", "eval", str(agent_dir), eval_set,
    "--config_file_path", str(HERE / "evals" / "test_config.json"),
    "--print_detailed_results",
]
sys.exit(main())
