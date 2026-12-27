# AI 분야 적합성 밸런스 게임 에이전트

밸런스 게임으로 성향을 파악하고, 어울리는 AI 분야를 근거와 함께 제안합니다.
결과는 적성 판정이 아니라 탐색용입니다.

## 설치

```bash
conda create -n toy python=3.11   
conda activate toy
pip install -r requirements.txt      
```

`.env`를 열어 `OPENAI_API_KEY`에 본인 키를 넣습니다. `.env`는 절대 공유하거나 커밋하지 마세요.

## 실행

```bash
python main.py            # 게임 시작
python main.py --debug    # 에이전트가 고른 행동과 이유도 함께 보기
python -m pytest          # 테스트 (실제 API를 호출하지 않음)
```

## 에이전트 루프

```
1. 지금까지의 기록(state)을 LLM에 보낸다
2. LLM이 다음 행동(tool)을 하나 고른다
3. 코드가 tool을 실행한다
   - 규칙에 어긋나면: 거절 이유를 LLM에 돌려주고 2번으로
   - 질문이면: 사용자에게 묻고, 답을 state에 적은 뒤 1번으로
   - finish면: 리포트를 쓰고 끝낸다
```

**무엇을 할지는 LLM이 고르고, 코드는 실행·검증·횟수 제한만 맡습니다.**
그래서 같은 답을 해도 실행할 때마다 다른 질문이 나올 수 있습니다.

| tool | 하는 일 |
|---|---|
| `deepen` | 고르지 않은 쪽이 더 끌리도록 조건을 추가해 질문 |
| `isolate` | 선택이 뒤집힌 원인을 확인하는 질문 |
| `switch_topic` | 새로운 상황으로 질문 |
| `finish` | 질문을 끝내고 리포트로 이동 |

## 파일 읽는 순서

1. `agent/state.py`: 무엇을 기억하는지
2. `agent/tools.py`: 어떤 행동을 할 수 있는지 (tool 추가도 여기서)
3. `agent/loop.py`: 위의 루프가 실제로 도는 곳
4. `agent/prompts.py`: LLM에게 주는 지시
5. `agent/config.py`: 모델명과 횟수 제한
6. `main.py`: 터미널 입출력
