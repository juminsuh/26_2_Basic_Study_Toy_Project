import argparse

from dotenv import load_dotenv
from openai import OpenAI

from agent.loop import Agent
from agent.state import Question, Report


def ask(question: Question) -> str:
    print(f"\nQ{question.number}. {question.situation}")
    print(f"  A) {question.option_a}")
    print(f"  B) {question.option_b}")
    while True:
        choice = input("선택 (A/B): ").strip().upper()
        if choice in ("A", "B"):
            return choice
        print("A 또는 B를 입력해 주세요.")


def show_report(report: Report) -> None:
    print("\n===== 리포트 =====")
    print("\n[성향 요약]")
    for sentence in report.summary:
        numbers = ", ".join(f"Q{n}" for n in sentence.question_numbers)
        print(f"- {sentence.text} ({numbers})")

    print("\n[어울리는 분야]")
    for rank, item in enumerate(report.top_fields, start=1):
        print(f"{rank}. {item.field}")
        print(f"   - 이유: {item.reason}")
        print(f"   - 안 맞을 수 있는 점: {item.possible_mismatch}")

    print(f"\n[이번 주 미니 프로젝트]\n{report.mini_project}")
    print("\n※ 이 결과는 적성 판정이 아니라 탐색용 참고 자료입니다.")


def show_actions(actions) -> None:
    for action in actions:
        print(f"\n[debug] {action.tool}: {action.reason}")
        if action.error:
            print(f"[debug] 거절됨: {action.error}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--debug", action="store_true", help="show each action and its reason")
    args = parser.parse_args()

    # Prefer the key in .env over one already set in the shell.
    load_dotenv(override=True)
    agent = Agent(OpenAI())

    shown = 0
    result = agent.start()
    while True:
        if args.debug:
            show_actions(agent.state.actions[shown:])
            shown = len(agent.state.actions)
        if isinstance(result, Report):
            break
        result = agent.answer(ask(result))
    show_report(result)


if __name__ == "__main__":
    main()
