# Domain primer and glossary

## 1. Domain context
**Where the system sits.** An insurance claims department pays claimants, beneficiaries and vendors by cheque and electronic
transfer. Before money is released, the payee must be screened against sanctions lists, including the U.S. Treasury's
**OFAC SDN List**. Paying a sanctioned party is a compliance breach, so a potential match is **held for analyst review**.
A confirmed match is escalated to compliance and handled under OFAC requirements (for example blocking and reporting);
a false alert is cleared and the payment released.

**Why it is hard.** Names arrive with spelling variants, transliterations, aliases, reordered words and partial entries, so
exact matching fails and approximate matching creates many false alerts. A false positive delays a genuine claim and costs
analyst time; a false negative is a compliance failure and is far costlier.

**Alert funnel.** payment -> normalise name -> score against watchlist -> CLEAR / ESCALATE / REVIEW -> analyst decision -> audit record.

## 2. Glossary
| Acronym / term | Meaning | Where it appears in this project |
|---|---|---|
| OFAC | Office of Foreign Assets Control (U.S. Treasury) | Source of the sanctions list |
| SDN | Specially Designated Nationals and Blocked Persons list | The watchlist screened against |
| SDGT / NPWMD | Specially Designated Global Terrorist / Non-Proliferation of Weapons of Mass Destruction (sanctions programs) | `program` column of the watchlist |
| AKA / alias | Also-known-as name of a listed party | Aliases are matched as well as primary names |
| Sanctions screening | Checking parties and payments against sanctions lists | The core task |
| AML | Anti-Money Laundering | Wider compliance context |
| KYC | Know Your Customer | Identity attributes; mostly out of scope |
| BSA / FinCEN | Bank Secrecy Act / Financial Crimes Enforcement Network | U.S. AML regulation and regulator |
| 50 Percent Rule | Entities owned 50%+ by blocked persons are also blocked | Why a hit may involve ownership, not just names |
| Blocking | Freezing property of a sanctioned party (not simply rejecting) | What happens to a confirmed match |
| True / false positive (TP/FP) | Real match flagged / clean payment flagged | Evaluation |
| True / false negative (TN/FN) | Clean payment cleared / real match missed | Evaluation |
| Precision | TP / (TP + FP) | Evaluation |
| Recall | TP / (TP + FN) | Evaluation |
| F1 | Harmonic mean of precision and recall | Evaluation |
| FPR | False-positive rate, FP / (FP + TN) | Evaluation |
| AP | Average precision, area under the precision-recall curve | Threshold-free evaluation |
| ROC-AUC | Area under the receiver operating characteristic curve | Threshold-free evaluation |
| TF-IDF | Term Frequency - Inverse Document Frequency weighting | Offline character n-gram embedding |
| n-gram | Overlapping run of n characters | Spelling-robust representation |
| Embedding | Vector representing text so similar texts are close | Name similarity |
| Cosine similarity | Angle-based similarity of two vectors | Embedding similarity feature |
| SBERT / MiniLM | Sentence-BERT / a small pretrained sentence encoder | Proposed embedding model |
| Bi-encoder | Encodes each text separately; fast retrieval | Candidate retrieval |
| Cross-encoder | Reads both texts together; accurate but slower | Re-ranking (Tier 4) |
| Contrastive learning | Pull matching pairs together, push others apart | Fine-tuning the encoder |
| Jaro-Winkler | String similarity weighting shared prefixes | Lexical feature |
| Monge-Elkan | Average best word-to-word match | Lexical feature |
| Soundex | Phonetic code for a word | Lexical feature |
| Logistic regression | Linear model giving a probability | Interpretable classifier |
| Gradient boosting | Ensemble of small decision trees | Non-linear model (Tier 2b) |
| SHAP / Shapley value | Fair attribution of a prediction to features | Local explanation |
| XAI | Explainable AI | Analyst-facing reasons |
| RAG | Retrieval-Augmented Generation: retrieve sources, then write text grounded in them | Case assistant |
| LLM | Large language model | Optional generator in the case assistant |
| ANN / FAISS | Approximate nearest-neighbour search / a library for it | Scaling retrieval to the full SDN list |
| REST / API | Web interface style / application programming interface | Service integration |
| Hash chain | Each log row stores a hash that includes the previous row's hash | Tamper-evident audit trail |
| Human in the loop | A person reviews and decides uncertain cases | Analyst review |
