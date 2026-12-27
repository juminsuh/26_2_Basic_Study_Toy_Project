import json

from agent.config import MAX_LLM_CALLS, MAX_QUESTIONS, MODEL, REPORT_LLM_CALLS
from agent.prompts import AGENT_PROMPT, REPORT_PROMPT
from agent.state import Action, Choice, Question, Report, State
from agent.tools import TOOLS, run_tool, tool_schemas


class Agent:
    def __init__(self, client):
        self.client = client
        self.state = State()

    def start(self) -> Question | Report:
        return self._run()

    def answer(self, choice: Choice) -> Question | Report:
        self.state.record_answer(choice)
        return self._run()

    def _run(self) -> Question | Report:
        """Let the LLM pick tools until there is a question to ask or a report."""
        state = self.state
        messages = [{"role": "user", "content": state.model_dump_json()}]

        while state.llm_calls < MAX_LLM_CALLS - REPORT_LLM_CALLS:
            state.llm_calls += 1
            # agent가 사용할 tool (행동) 판단
            response = self.client.responses.create(
                model=MODEL,
                instructions=AGENT_PROMPT,
                input=messages,
                tools=tool_schemas(self._allowed_tools()),
                tool_choice="required",
                parallel_tool_calls=False,
            )
            call = next((o for o in response.output if o.type == "function_call"), None)
            if call is None:
                continue

            try:
                # tool (행동) 실행
                question = run_tool(state, call.name, call.arguments)
            except ValueError as error:
                # Rejected: return the reason as the tool result and let the LLM retry.
                self._log(call, str(error))
                messages += response.output
                messages.append(
                    {
                        "type": "function_call_output",
                        "call_id": call.call_id,
                        "output": str(error),
                    }
                )
                continue

            self._log(call)
            if question is None:
                break
            return question

        return self._write_report()

    def _log(self, call, error: str | None = None) -> None:
        try:
            reason = json.loads(call.arguments).get("reason", "")
        except json.JSONDecodeError:
            reason = ""
        self.state.actions.append(Action(tool=call.name, reason=reason, error=error))

    def _allowed_tools(self) -> list[str]:
        if self.state.question_count == 0:
            return ["switch_topic"]
        if self.state.question_count >= MAX_QUESTIONS:
            return ["finish"]
        return list(TOOLS)

    def _write_report(self) -> Report:
        self.state.llm_calls += 1
        # 게임이 끝난 후, 게임 결과를 기반으로 사용자의 AI 적성 리포트 작성
        response = self.client.responses.parse(
            model=MODEL,
            instructions=REPORT_PROMPT,
            input=self.state.model_dump_json(),
            text_format=Report,
        )
        report = response.output_parsed
        if report is None:
            raise RuntimeError("The LLM did not return a report.")

        # Drop evidence that points to questions that were never asked.
        for sentence in report.summary:
            sentence.question_numbers = [
                n for n in sentence.question_numbers if 1 <= n <= self.state.question_count
            ]
        report.summary = [s for s in report.summary if s.question_numbers]
        return report
