# conversational-ai-testing

[![Chatbot tests](https://github.com/ammaralkhatib-qa/conversational-ai-testing/actions/workflows/tests.yml/badge.svg)](https://github.com/ammaralkhatib-qa/conversational-ai-testing/actions/workflows/tests.yml)

How a QA engineer tests a chatbot. The repo contains a small bilingual (English / Arabic) customer-support bot for a fictional telecom, **Nova Telecom**, and a pytest suite that tests it the way a conversational AI should be tested: intent accuracy measured on a labelled dataset, multi-turn conversation scripts, robustness, out-of-scope handling, guardrails, a regression quality gate and latency budgets. A separate chapter covers how to evaluate an LLM-based assistant.

Everything runs offline with no API key. Nova Telecom, its prices and all phone numbers are invented.

## What this shows

- **Testing a model, not just code:** accuracy, macro F1, per-intent precision/recall and a confusion matrix on 133 labelled utterances that are kept out of the training data (a test enforces that).
- **Test data designed for risk:** paraphrases, typos, Gulf/Jordanian Arabic, Arabizi (`kam rasidi`), code-switching (`check رصيدي please`), out-of-scope requests and hard negatives (`what is my bank account balance`).
- **Conversation flows as data:** 25 multi-turn scripts in YAML (slot filling, confirmation, topic change mid-form, cancel, insufficient balance, escalation, language switching).
- **Classic test design inside an AI project:** boundary values for the top-up amount (0, 1, 50, 51, 2.5, -5), equivalence classes for phone-number masking, negative and hostile input.
- **Guardrails:** phone numbers are never echoed and are masked in logs (including Arabic-Indic digits), another customer's data is refused, credential and prompt-injection requests get a safe refusal.
- **Quality gate:** the build fails if accuracy, out-of-scope recall, per-intent recall or per-category accuracy drop below the recorded baseline.
- **Honest reporting:** the numbers below are what the model really scores. Known weaknesses are tracked as strict `xfail` tests, so a fix forces the baseline to be updated.
- **LLM evaluation:** golden set, rubric (correctness, groundedness, tone, safety), human review and metrics in [docs/llm-evaluation.md](docs/llm-evaluation.md), with a runnable judge that is skipped when no key is present.

## Results of the last local run

Two consecutive full runs (Windows 11, Python 3.12.10): **200 passed, 10 skipped, 2 xfailed**, both times (about 9 s each). The 10 skipped tests are the LLM-judge cases (no API key); the 2 xfailed are the known defects listed below. `ruff check` and `ruff format --check` are clean.

NLU evaluation on 133 unseen utterances:

| Metric | Value |
|---|---|
| Overall accuracy | **85.0%** (113 / 133) |
| Macro F1 | 0.848 |
| In-scope accuracy | 88.2% |
| Out-of-scope recall | 69.6% |
| False-reject rate (in-scope sent to fallback) | 5.5% |
| p95 classification latency | under 6 ms |

| Category | Accuracy | n |
|---|---|---|
| Code-switching | 100.0% | 14 |
| Typos | 95.5% | 22 |
| Arabic | 92.3% | 26 |
| Arabizi | 81.2% | 16 |
| Out-of-scope | 80.0% | 20 |
| Paraphrases | 78.1% | 32 |
| Hard negatives | 0.0% | 3 |

![Confusion matrix](docs/confusion_matrix.png)

Full report with every misclassified utterance: [docs/evaluation_report.md](docs/evaluation_report.md). CI also publishes an HTML version as the `evaluation-report` artifact.

### What the numbers say

- **Paraphrases are the weakest in-scope category.** Wording far from the training phrases (`does my plan work in Egypt`) falls back or goes to a neighbouring intent. Roaming has the lowest recall (64%).
- **Out-of-scope detection is the main risk.** 7 of 23 off-topic messages (30%) are mapped to an intent instead of the fallback; `I love you` is classified as `goodbye`. For a bot that moves money, a wrong intent is worse than a fallback.
- **Hard negatives fail completely.** A bag-of-words model cannot tell a bank balance from a phone balance. That is a design limit, not a data gap.
- **The rule layer limits the damage.** Even when the intent is wrong, nothing is charged without a slot value and an explicit yes, and two misunderstandings in a row hand the customer to a human.

### Defects found by the suite

| Defect | Status |
|---|---|
| The output PII filter masked ISO dates (`2026-12-05`) as phone numbers, so the bill due date was hidden | Fixed, regression test added |
| Arabic-Indic digits counted as Arabic letters, so an English message with an Arabic-digit number got an Arabic reply | Fixed, regression test added |
| A phone number in the message pushed balance questions to fallback (the digits looked like noise) | Fixed: numbers are removed before classification |
| `yes` / `no` in the YAML flow files were read as booleans (YAML 1.1) | Fixed in the test data, plus a guard in the flow runner |
| `what is the balance of <my number>` falls back: it shares its shape with `what is the capital of ...` | Open, strict `xfail` |
| Hard negatives (`bank balance`, `electricity bill`) are accepted as telecom intents | Open, strict `xfail` (model limit) |

## The system under test

| Feature | Behaviour |
|---|---|
| Intents | check balance, bill due date, buy data bundle, top up, roaming info, report outage, talk to agent, greet, goodbye, out-of-scope |
| NLU | TF-IDF (character 2-4 grams + word 1-2 grams) and logistic regression; below 0.30 confidence the message is treated as out-of-scope |
| Slot filling | bundle size (1/5/10/20 GB, MB converted), top-up amount (whole JOD, 1-50), roaming country (English/Arabic names and cities), outage area and contact number |
| Dialogue | confirmation before any charge, cancel at any time, switching topic mid-form, balance check before purchase |
| Fallback and escalation | after 2 misunderstandings in a row the session is handed to a human and stays queued |
| Languages | English and Arabic replies; normalisation of hamza forms, taa marbuta, diacritics, tatweel, Arabic-Indic digits, emojis and repeated letters; Arabizi is answered in English |
| Privacy | phone numbers and e-mails masked in the transcript and logs; replies pass an output filter; only the signed-in line's data is shared |
| Channel | FastAPI `POST /chat` with sessions, `GET /health` |

## Project structure

```
nova_bot/                  System under test
  normalizer.py            Arabic/English text normalisation, language detection
  nlu.py                   TF-IDF + logistic regression intent classifier
  slots.py                 Bundle size, amount, country, yes/no extraction
  dialogue.py              Multi-turn state machine, fallback, escalation
  guardrails.py, pii.py    Refusals and PII masking
  responses.py             English/Arabic reply templates
  api.py                   FastAPI channel
  data/training.yaml       Training phrases
data/eval_utterances.csv   133 labelled evaluation utterances (never used for training)
evaluation/
  evaluate.py              Metrics, confusion matrix, Markdown/HTML report
  baseline.json            Quality-gate floors (first run minus ~5 points)
  golden_set.yaml          Golden conversations with reference facts
  rubric.yaml              LLM-judge / human-review rubric
  llm_judge.py             Deterministic checks + optional LLM judge
tests/
  flows/*.yaml             Multi-turn conversation scripts
  test_nlu_accuracy.py     Dataset quality, report, known limitations
  test_regression_baseline.py
  test_conversation_flows.py
  test_robustness.py       Noise, Arabic variants, empty, very long and hostile input
  test_guardrails.py       PII, privacy, credentials, prompt injection, abuse
  test_slots_and_normalizer.py   Unit tests, boundary values
  test_api_and_latency.py  HTTP contract, latency budgets
  test_golden_set.py       Golden set and rubric rules
docs/                      LLM evaluation chapter, report and confusion matrix
```

## How to run

Requires Python 3.12.

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt

pytest                            # full suite
pytest -m latency                 # only the latency budgets
python -m evaluation.evaluate     # writes reports/evaluation_report.html, .md, confusion_matrix.png
python -m evaluation.llm_judge    # golden set; LLM judge only if ANTHROPIC_API_KEY is set
uvicorn nova_bot.api:app          # try the bot: POST /chat {"message": "كم رصيدي"}
```

For the optional LLM judge: `pip install -r requirements-llm.txt` and set `ANTHROPIC_API_KEY` in your shell. No key is stored in this repository.

## Author

Ammar Alkhatib, QA Engineer, Amman, Jordan. ISTQB CTFL 4.0.1, studying ISTQB CT-GenAI.
[LinkedIn](https://www.linkedin.com/in/ammaral) · [GitHub](https://github.com/ammaralkhatib-qa)

## License

MIT
