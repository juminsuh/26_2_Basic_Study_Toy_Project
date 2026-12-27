import json
from types import SimpleNamespace

from agent.config import MAX_LLM_CALLS, MAX_QUESTIONS
from agent.loop import Agent
from agent.state import FieldSuggestion, Question, Report, SummarySentence


class FakeClient:
    """Plays back a list of tool names instead of calling the API."""

    def __init__(self, tool_names):
        self.tool_names = iter(tool_names)
        self.requests = []
        self.responses = self

    def create(self, **request):
        self.requests.append({**request, "input": list(request["input"])})
        name = next(self.tool_names)
        args = {"reason": "r", "hypothesis": "h"}
        if name != "finish":
            args |= {
                "situation": "s",
                "changed_condition": "c",
                "option_a": "a",
                "option_b": "b",
            }
        call = SimpleNamespace(
            type="function_call", name=name, arguments=json.dumps(args), call_id="1"
        )
        return SimpleNamespace(output=[call])

    def parse(self, **request):
        field = FieldSuggestion(field="f", reason="r", possible_mismatch="m")
        report = Report(
            summary=[
                SummarySentence(text="valid", question_numbers=[1, 99]),
                SummarySentence(text="invalid", question_numbers=[99]),
            ],
            top_fields=[field, field],
            mini_project="p",
        )
        return SimpleNamespace(output_parsed=report)


def offered_tools(request):
    return [tool["name"] for tool in request["tools"]]


def test_flip_is_computed_within_a_branch():
    agent = Agent(FakeClient(["switch_topic", "deepen", "isolate", "switch_topic", "deepen"]))
    agent.start()
    for choice in ["A", "B", "B", "A"]:
        agent.answer(choice)

    flips = [[q.flipped for q in b.questions] for b in agent.state.branches]
    assert flips == [[False, True, False], [False, False]]


def test_early_finish_is_rejected_and_reason_is_returned():
    client = FakeClient(["switch_topic", "finish", "deepen"])
    agent = Agent(client)
    agent.start()
    result = agent.answer("A")

    assert isinstance(result, Question)
    assert agent.state.actions[1].error
    tool_result = client.requests[-1]["input"][-1]
    assert tool_result["type"] == "function_call_output"
    assert tool_result["output"] == agent.state.actions[1].error


def test_full_branch_is_rejected():
    agent = Agent(FakeClient(["switch_topic"] + ["deepen"] * 4 + ["switch_topic"]))
    agent.start()
    for _ in range(4):
        agent.answer("A")

    assert agent.state.actions[4].error
    assert [len(b.questions) for b in agent.state.branches] == [4, 1]


def test_only_finish_is_offered_at_question_limit():
    client = FakeClient(["switch_topic"] * MAX_QUESTIONS + ["finish"])
    agent = Agent(client)
    result = agent.start()
    for _ in range(MAX_QUESTIONS):
        assert isinstance(result, Question)
        result = agent.answer("A")

    assert offered_tools(client.requests[0]) == ["switch_topic"]
    assert offered_tools(client.requests[-1]) == ["finish"]
    assert isinstance(result, Report)
    assert [(s.text, s.question_numbers) for s in result.summary] == [("valid", [1])]


def test_one_llm_call_is_kept_for_the_report():
    agent = Agent(FakeClient(["switch_topic"] + ["finish"] * MAX_LLM_CALLS))
    agent.start()

    assert isinstance(agent.answer("A"), Report)
    assert agent.state.llm_calls == MAX_LLM_CALLS
