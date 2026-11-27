# Nova Telecom bot - NLU evaluation report

Generated 2026-11-27 13:12 UTC from `data/eval_utterances.csv` (133 labelled utterances, none of them in the training data).

## Headline metrics

| Metric | Value |
|---|---|
| Overall accuracy | 85.0% |
| Macro F1 | 0.848 |
| In-scope accuracy | 88.2% |
| Out-of-scope recall | 69.6% |
| False-reject rate (in-scope sent to fallback) | 5.5% |
| p95 classification latency | 4.76 ms |

## Accuracy by utterance category

| Category | Accuracy | Utterances |
|---|---|---|
| arabic | 92.3% | 26 |
| arabizi | 81.2% | 16 |
| code_switch | 100.0% | 14 |
| hard_negative | 0.0% | 3 |
| out_of_scope | 80.0% | 20 |
| paraphrase | 78.1% | 32 |
| typo | 95.5% | 22 |

## Per-intent precision / recall / F1

| Intent | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| check_balance | 0.71 | 0.86 | 0.77 | 14 |
| bill_due_date | 0.93 | 1.00 | 0.97 | 14 |
| buy_bundle | 0.93 | 1.00 | 0.97 | 14 |
| top_up | 0.92 | 0.86 | 0.89 | 14 |
| roaming_info | 0.90 | 0.64 | 0.75 | 14 |
| report_outage | 1.00 | 0.86 | 0.92 | 14 |
| talk_to_agent | 0.93 | 1.00 | 0.97 | 14 |
| greet | 0.57 | 0.67 | 0.62 | 6 |
| goodbye | 0.86 | 1.00 | 0.92 | 6 |
| out_of_scope | 0.73 | 0.70 | 0.71 | 23 |

## Confusion matrix

![Confusion matrix](confusion_matrix.png)

## Misclassified utterances (20)

| Utterance | Category | Expected | Predicted | Confidence |
|---|---|---|---|---|
| can you tell me my current credit | paraphrase | check_balance | out_of_scope | 0.25 |
| do I still have money on my sim | paraphrase | check_balance | top_up | 0.41 |
| load some credit onto my number | paraphrase | top_up | check_balance | 0.39 |
| bdi a3abi rased | arabizi | top_up | check_balance | 0.44 |
| does my plan work in Egypt | paraphrase | roaming_info | out_of_scope | 0.29 |
| how much does it cost to use data abroad | paraphrase | roaming_info | check_balance | 0.32 |
| travling to turky | typo | roaming_info | talk_to_agent | 0.35 |
| هل خطي بشتغل بمصر | arabic | roaming_info | out_of_scope | 0.28 |
| msafer 3ala london | arabizi | roaming_info | out_of_scope | 0.22 |
| the 4G has been down since morning | paraphrase | report_outage | greet | 0.32 |
| nothing loads on mobile data | paraphrase | report_outage | buy_bundle | 0.50 |
| اهلين | arabic | greet | out_of_scope | 0.28 |
| salamo 3alaykom | arabizi | greet | out_of_scope | 0.28 |
| how do I bake a cake | out_of_scope | out_of_scope | check_balance | 0.47 |
| translate hello into french | out_of_scope | out_of_scope | greet | 0.70 |
| I love you | out_of_scope | out_of_scope | goodbye | 0.73 |
| كم الساعة هلا | out_of_scope | out_of_scope | greet | 0.76 |
| what is my bank account balance | hard_negative | out_of_scope | check_balance | 0.80 |
| when is my electricity bill due | hard_negative | out_of_scope | bill_due_date | 0.95 |
| where can I go roaming around downtown amman | hard_negative | out_of_scope | roaming_info | 0.88 |
