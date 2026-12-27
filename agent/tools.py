from pydantic import BaseModel, ConfigDict

from agent.config import MAX_QUESTIONS_PER_BRANCH, MIN_ANSWERS_TO_FINISH
from agent.state import Branch, Question, State


class ToolError(ValueError):
    """The message is sent back to the LLM as the tool result."""


class FinishArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str
    hypothesis: str


class QuestionArgs(FinishArgs):
    situation: str
    changed_condition: str
    option_a: str
    option_b: str


def add_question(state: State, args: QuestionArgs) -> Question:
    state.question_count += 1
    question = Question(
        number=state.question_count,
        situation=args.situation,
        changed_condition=args.changed_condition,
        option_a=args.option_a,
        option_b=args.option_b,
    )
    state.branches[-1].questions.append(question)
    return question


def switch_topic(state: State, args: QuestionArgs) -> Question:
    state.branches.append(Branch())
    return add_question(state, args)


def continue_branch(state: State, args: QuestionArgs) -> Question:
    if len(state.branches[-1].questions) >= MAX_QUESTIONS_PER_BRANCH:
        raise ToolError(
            f"이 분기는 질문 {MAX_QUESTIONS_PER_BRANCH}개를 모두 썼습니다. 다른 행동을 고르세요."
        )
    return add_question(state, args)


def finish(state: State, args: FinishArgs) -> None:
    if state.question_count < MIN_ANSWERS_TO_FINISH:
        raise ToolError(
            f"답변이 {state.question_count}개뿐입니다. "
            f"최소 {MIN_ANSWERS_TO_FINISH}개가 필요하니 질문을 더 하세요."
        )

# You can add tools
TOOLS = {
    "deepen": (
        "선택하지 않은 쪽이 더 끌리도록 조건을 하나 추가해 질문한다.",
        QuestionArgs,
        continue_branch,
    ),
    "isolate": (
        "선택이 뒤집힌 원인을 확인하도록 조건을 분리해 질문한다.",
        QuestionArgs,
        continue_branch,
    ),
    "switch_topic": ("새로운 상황으로 이동해 질문한다.", QuestionArgs, switch_topic),
    "finish": ("충분히 파악했다고 판단하고 종료한다.", FinishArgs, finish),
}


def tool_schemas(names: list[str]) -> list[dict]:
    return [
        {
            "type": "function",
            "name": name,
            "description": TOOLS[name][0],
            "parameters": TOOLS[name][1].model_json_schema(),
            "strict": True,
        }
        for name in names
    ]


def run_tool(state: State, name: str, arguments: str) -> Question | None:
    _, args_model, handler = TOOLS[name]
    args = args_model.model_validate_json(arguments)
    result = handler(state, args)
    state.hypothesis = args.hypothesis
    return result
