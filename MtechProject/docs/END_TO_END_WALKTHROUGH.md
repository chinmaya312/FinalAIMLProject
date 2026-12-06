# End-to-end use case walkthrough

**Scenario.** A claims system issues a USD 15,000 payment to "Network Sanctions, Reza Ali" in Iran. The watchlist contains
the fictional entity "ALI REZA SANCTIONS NETWORK" (program NPWMD, Iran). Numbers below come from the running code (offline
TF-IDF embedding backend).

| Step | What happens | Code | Result for this payment |
|---|---|---|---|
| 1 Request | Claims system calls `POST /api/screening` | `ScreeningController` | transactionId TXN-1001, receiver "Network Sanctions, Reza Ali", Iran, 15,000 |
| 2 Forward | Backend calls the ML service | `ScreeningService` | `POST /screen`; if unreachable the case is forced to REVIEW (fail-safe) |
| 3 Normalise | Upper-case, strip punctuation | `features.normalize_name` | `NETWORK SANCTIONS REZA ALI` |
| 4 Embed + rank | Vectorise the name, compare with every watchlist name and alias (vectors cached) | `embedding_backend`, `features.score_candidates` | best candidate ALI REZA SANCTIONS NETWORK |
| 5 Features | Four numbers for the classifier | `features.extract_features` | string similarity 0.50, embedding similarity 1.00, jurisdiction 1, high amount 1 |
| 6 Why two similarities differ | difflib needs contiguous character blocks, so reordering halves its score; the embedding ignores word order | `difflib` vs cosine | the baseline (threshold 80) would CLEAR this payment |
| 7 Classify | z = b + sum(w*x), p = 1/(1+e^-z) | `classifier.TrainedClassifier` | contributions: bias -5.05, embedding +3.26, string +1.59, jurisdiction +1.54, amount +0.49 -> z = 1.83 -> p = 0.861 |
| 8 Decide | Map probability to a status | `main.classify_status` | 0.861 >= 0.70 -> **REVIEW** |
| 9 Explain | Contributions turned into text | `main.build_explanation` | "...Main drivers (log-odds): embedding similarity +3.26, ..." |
| 10 Persist + audit | Case saved; audit row with model, explanation and hash | `ScreeningCaseService.addAudit`, `AuditChain` | workflow PENDING_REVIEW; chain verifiable at `/api/screening/audit/verify` |
| 11 Assist | Optional grounded summary | `POST /case-summary`, `case_assistant` | retrieves the SDN record and guidance, cites [S1]..[S5] |
| 12 Analyst | Analyst opens the case, reads reasons, decides | React workbench | decision + comment appended to the audit trail |

**Contrast, clean payment.** "Blue Ocean Imports", US, USD 1,200: string 0.41, embedding 0.45, no context flags ->
p = 0.105 -> CLEAR, auto-cleared and still audited.

## Code map
| Area | Files |
|---|---|
| Data generation | `ml-service/data/generate_datasets.py`, `scaled_watchlist.py` |
| Features | `app/services/features.py` (similarity + context), `lexical_features.py` (9 name features) |
| Embeddings | `app/services/embedding_backend.py` (MiniLM / local fine-tuned / TF-IDF fallback) |
| Models | `app/services/classifier.py` (logistic regression); `evaluation/run_model_ladder.py` (tiers 1-4) |
| Explanation | `classifier.contributions`, `main.build_explanation`, `explain_shapley.py` |
| RAG | `app/services/case_assistant.py`, `knowledge/compliance_guidance.md` |
| Training | `training/finetune_name_encoder.py`, `train_cross_encoder.py` |
| Evaluation | `run_evaluation.py` (abstract numbers), `run_final_evaluation.py` (multi-seed + CIs), `run_model_ladder.py` |
| Backend workflow | `ScreeningController`, `ScreeningService`, `ScreeningCaseService`, `AuditChain` |
| UI | `frontend/src/App.js` |
