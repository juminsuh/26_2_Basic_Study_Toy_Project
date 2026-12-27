from typing import Literal

from pydantic import BaseModel, Field

Choice = Literal["A", "B"]


class Question(BaseModel):
    number: int
    situation: str
    changed_condition: str
    option_a: str
    option_b: str
    choice: Choice | None = None
    flipped: bool = False


class Branch(BaseModel):
    questions: list[Question] = []


class Action(BaseModel):
    tool: str
    reason: str
    error: str | None = None


class State(BaseModel):
    branches: list[Branch] = []
    hypothesis: str = ""
    actions: list[Action] = []
    question_count: int = 0
    llm_calls: int = 0

    def record_answer(self, choice: Choice) -> None:
        questions = self.branches[-1].questions
        current = questions[-1]
        current.choice = choice
        if len(questions) > 1:
            current.flipped = choice != questions[-2].choice


class SummarySentence(BaseModel):
    text: str
    question_numbers: list[int]


class FieldSuggestion(BaseModel):
    field: str
    reason: str
    possible_mismatch: str


class Report(BaseModel):
    summary: list[SummarySentence]
    top_fields: list[FieldSuggestion] = Field(min_length=2, max_length=2)
    mini_project: str
