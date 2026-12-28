import json
from types import SimpleNamespace as NS
from unittest.mock import patch

import httpx
from groq import BadRequestError

import agent
import tools

SEARCH = ("search_docs", '{"query": "sales"}')


def reply(name=None, args=None):
    """A scripted model response, so no API calls are made."""
    calls = None
    if name:
        call = NS(id="call_1", function=NS(name=name, arguments=args))
        call.model_dump = lambda: {
            "id": "call_1",
            "type": "function",
            "function": {"name": name, "arguments": args},
        }
        calls = [call]
    message = NS(content=None if name else "done", tool_calls=calls, reasoning="scripted thought")
    return NS(choices=[NS(message=message)])


def run(label, replies):
    tools.search_calls = 0  # so the simulated failure happens again
    trace_file = f"trace_{label}.json"
    with patch.object(agent.client.chat.completions, "create", side_effect=replies):
        answer = agent.run_agent("test", trace_file=trace_file)
    with open(trace_file, encoding="utf-8") as f:
        trace = json.load(f)
    observations = [t["content"] for t in trace if t["type"] == "observation"]
    return answer, trace, observations


def test_recovers_from_tool_failure():
    answer, _, obs = run("tool_failure", [reply(*SEARCH), reply(*SEARCH), reply()])
    assert obs[0].startswith("Tool error")
    assert "Q1 monthly sales" in obs[1]
    assert answer == "done"


def test_corrects_bad_arguments():
    replies = [
        reply("calculate_stats", '{"numbers": "abc"}'),
        reply("calculate_stats", '{"numbers": [1, 2]}'),
        reply(),
    ]
    _, _, obs = run("bad_arguments", replies)
    assert obs[0].startswith("Validation error")
    assert json.loads(obs[1])["sum"] == 3


def test_survives_api_rejection():
    request = httpx.Request("POST", "https://api.groq.com")
    error = BadRequestError("invalid tool call", response=httpx.Response(400, request=request), body=None)
    answer, trace, _ = run("api_rejection", [error, reply()])
    assert trace[0]["type"] == "error"
    assert answer == "done"


def test_stops_at_step_cap():
    answer, _, obs = run("step_cap", [reply(*SEARCH) for _ in range(10)])
    assert answer == "Stopped: reached max steps."
    assert len(obs) == 6


def test_blocks_unsafe_filenames():
    for filename in ["../a.txt", "a/b.txt", "a\\b.txt", "a.py"]:
        args = json.dumps({"filename": filename, "content": "x"})
        assert agent.execute_tools("save_report", args).startswith("Tool error"), filename


if __name__ == "__main__":
    for test in [
        test_recovers_from_tool_failure,
        test_corrects_bad_arguments,
        test_survives_api_rejection,
        test_stops_at_step_cap,
        test_blocks_unsafe_filenames,
    ]:
        test()
        print("PASSED:", test.__name__)
