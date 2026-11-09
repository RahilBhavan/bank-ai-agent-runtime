# Project choices for bank AI engineering

Prepared November 9, 2026. User request: prioritize the best possible projects and improvements to existing ideas, without filtering by build time. This is project selection and design guidance, not a build authorization, PRD, employer request or claim of hiring probability.

## Recommendation

Build a credit-monitoring workbench by composing the existing filing assistant, financial metrics analyst and filing tracker. Give it a specific user and recurring decision: an analyst reviewing what changed in a corporate borrower and which findings require investigation. Add an agent execution/evaluation service as the second project if pursuing AI platform engineering; choose fraud investigation instead if pursuing applied ML. These are distinct competency stories. Do not build every option or create a separate clone per bank.

Rank is an editorial judgment based on workflow specificity, potential evidence quality, reuse of existing work and technical differentiation. It is not a hiring score. No build-time constraint was used.

## Existing foundation and meaningful upgrades

Source baseline is the pinned November 8 portfolio inventory and retained original README/source excerpts under exports/github-project-review-20261108/evidence/. No repository was executed or freshly audited for this note.

- Filing research assistant: already has hybrid retrieval, model writers, quote/number checks and recorded evaluations. Its generation is scoped to one selected filing and retrieved passages. Fresh human grading remains pending. Upgrade to multi-document and temporal financial reasoning, calibrated abstention and human-reviewed evaluation. Verbatim quotes alone cannot establish semantic support or correct period/entity selection.
- Financial metrics analyst: already has reviewed SEC facts, tool selection and deterministic calculations/rendering. Upgrade data coverage, point-in-time reconciliation and explicit financial definitions. Do not suggest adding deterministic arithmetic as if it were absent.
- Filing tracker: already aligns changes and stores analyst review history. Its retained README explicitly identifies weak importance ranking. Upgrade the ranking for a specific analyst task and evaluate it with independent labels; do not equate change detection with materiality.
- Spine: already demonstrates public-data lending/liquidation research and scenario replay. Its mechanism is deterministic. Reuse scenario discipline when needed, rather than attaching a model-generated risk score to it.
- AgentVault/aiagentos, KYA and related projects already explore agent identity and policy infrastructure. A bank-oriented extension needs real language-model tool calls and service-side authorization over ordinary APIs; another token or trust-score dashboard would repeat existing concepts.

See [portfolio review](../../research/github-project-problem-ai-review-2026-11-08.md) and [original project descriptions](../../research/github-project-problem-ai-review-2026-11-08-stories.md). Historical figures are not new measurements or evidence of Rahil's unaided mastery.

## 1. Credit-monitoring workbench — strongest overall upgrade

**User and problem:** A corporate-credit analyst revisits a borrower after a new filing or debt amendment. The product answers what changed, how it affects defined financial indicators and which conclusions remain unsupported.

**Demonstration:** Load a company's new filing. The workbench finds a debt amendment, links the changed language to its predecessor, reconciles relevant financial facts, shows a reproducible calculation and prepares a review memo. Clicking any claim reveals the source, publication date, financial period, calculation and review history. Where a covenant definition cannot be mapped safely to available facts, the system explicitly leaves it uncomputed.

**Core design:**

1. Ingest public filings and selected debt-agreement exhibits. Store original documents, accession IDs, timestamps and hashes.
2. Build an evidence model connecting issuer, document version, obligation, definition, financial fact, calculation and analyst claim. Use a relational schema first; a graph database is justified only if the queries require it.
3. Have a model propose structured obligation/definition extraction, with quoted source spans and unresolved fields. Require analyst approval of extracted terms before calculation.
4. Compute only supported ratios in deterministic code. Contractual EBITDA, permitted adjustments, measurement periods and exceptions must remain distinct from generic accounting metrics. Estimated ratios must never appear as covenant compliance determinations.
5. Rank changes for credit review, using analyst labels and a simple ranking baseline. Attach reasons and contrary evidence; retain low-confidence/unsupported findings for review.
6. Produce an editable memo and a point-in-time replay showing what the system could have known on a specified date. Keep publication time distinct from the period described; later amendments/restatements must not leak into historical evaluation.

**Why this raises the level:** It turns three tools into a complete review workflow and tests their interactions: extraction, retrieval, arithmetic, versioning and analyst judgment. The AI contributes document understanding and prioritization; the software provides evidence lineage and controlled calculations.

**Data feasibility:** SEC APIs provide filing histories and XBRL data. Debt exhibits need separate document retrieval/parsing; Company Facts alone does not supply contractual definitions. Start from agreements whose relevant terms and inputs are publicly observable. Missing private borrower information remains missing. [SEC API documentation](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)

**Proof to collect:** Separate unseen issuers, document families and later periods; independently review labels; compare plain retrieval, the current filing assistant and the combined workflow. Measure extraction field accuracy, evidence entailment, financial-period correctness, missed important changes, ranking quality and erroneous compliance conclusions separately. Have reviewers complete comparable cases with and without the tool, balancing order and recording assistance, before claiming review-time or quality improvements.

**Best fit:** Corporate/commercial banking AI, credit technology and research engineering. Relevance to JPMorgan or Goldman teams is an inference from workflow alignment, not a statement that either requested this product.

**Risk:** Credit expertise and reliable labels are the bottleneck. Without knowledgeable review, call it a public-company credit research prototype and leave contractual compliance judgments unproved.

## 2. Fraud investigation workbench — strongest new applied-ML direction

**User and problem:** An investigator receives an alert and must reconstruct activity across accounts, identities and time. The workbench identifies evidence worth reviewing and produces an inspectable case, rather than merely assigning a fraud probability.

**Demonstration:** A new payment links several apparently unrelated accounts. Show a temporal money-flow path, the features that raised suspicion, legitimate explanations worth checking and a draft narrative whose assertions link to actual events. Keep a human investigator in charge of disposition.

**Core design:** Stream transaction events into a point-in-time feature store; compare rules, a tabular model and graph-derived features; add a graph model only if it improves the comparison. Train on information actually available when each alert would have been issued. Give an LLM constrained read-only investigation tools to assemble the timeline and summarize evidence. Separate fraud and AML scenarios and labels rather than treating them as interchangeable tasks.

**Data:** IBM AMLSim can generate transaction networks with known money-laundering patterns. Use it for controlled experiments, check its license/setup, hide generator labels from model inputs and hold out entire scenarios. It cannot establish real-bank fraud detection quality. Independent public/licensed datasets or later practitioner evaluation would be needed for broader claims. [IBM AMLSim](https://github.com/IBM/AMLSim)

**Proof:** Recall at a fixed alert budget, false-positive workload, detection delay, calibration under a stated prevalence, and narrative factuality. Split by time and connected entity groups where possible; report unavoidable overlap. Stress new typologies, delayed labels and changing transaction behavior. Compare assistance against the same investigator workflow without an LLM. Synthetic labels prove only synthetic-task performance.

**Bank relevance:** J.P. Morgan publicly describes ML fraud scoring and graph/transformer approaches. These make this a grounded direction, not proof that your prototype resembles its internal system. [Account Confidence Score](https://www.jpmorgan.com/payments/newsroom/introducing-account-confidence-score), [AI fraud detection](https://www.jpmorgan.com/insights/fraud/fraud-prevention/how-ai-fraud-detection-helps-protect-businesses)

**Advanced extension:** Simulate separate institutions and compare local training, federated training and a centralized experimental upper bound on non-identical data. J.P. Morgan has reported a federated-fraud proof of concept. Do not claim that federated learning alone guarantees privacy; gradient leakage and the threat model need explicit treatment. [Project Aikya announcement](https://www.jpmorgan.com/payments/newsroom/project-aikya-federated-learning-fraud-detection) (search-indexed employer text accessible; direct fetch returned 403).

**Risk:** Easy benchmark leakage and unrealistic simulated data can create impressive but meaningless scores. Evaluation design is central to this project.

## 3. Bank-agent execution and evaluation service — strongest AI-platform direction

**User and problem:** An enterprise AI engineer needs useful model-driven workflows that retain authorization, approval and reproducibility when tools, data and permissions change.

**Demonstration:** An agent researches a company and proposes saving an internal review case through a sandbox API. A legitimate request succeeds. A malicious filing instructing it to export restricted data fails at the service boundary. A previously approved proposal whose payload has changed requires fresh approval. An expired approval cannot be replayed. A retried authorized request creates one case.

**Core design:** Real model/tool orchestration; typed tool contracts; service-side identity and authorization; approvals bound to user, exact payload hash, resource and expiry; idempotency; replayable traces; versioned policy; revocation checks at execution time; and regression evaluation across model versions. Isolate runs with explicit resource limits. Keep the demonstration inside synthetic enterprise services, without real payments or customer accounts.

**Existing work to reuse:** AgentVault/KYA policy concepts and the financial metrics tool boundary. Reuse designs where sound, not blockchain-specific implementations automatically. Ordinary service identity and a policy engine are sufficient unless a real requirement justifies something else.

**Proof:** Measure legitimate task completion alongside unauthorized-action rate on a held-out attack suite, false denials, policy-version regressions, retry/restart behavior, latency and cost. Include multi-step attacks, cross-user evidence, stale approvals, tool failures and a benign control per attack family. A system that refuses every task does not pass. Treat independent attack cases as cases, not a claim of universal safety.

**Bank relevance:** Capital One publicly discusses agentic systems; Goldman has published a discussion of AI software engineering. Those establish relevant technical themes, not an employer requirement for this exact architecture. [Capital One agentic AI](https://www.capitalone.com/tech/ai/agentic-ai-the-next-frontier-in-generative-ai/), [Goldman software engineering discussion](https://www.goldmansachs.com/insights/talks-at-gs/russell-kaplan)

**Risk:** A generic policy library has a weak product story. Ship it integrated with the credit workbench or a concrete sandbox workflow, and prove both allowed and denied behavior.

## 4. Advisor meeting-to-action assistant — strongest wealth-management direction

**User and problem:** An advisor needs accurate follow-up after a client conversation without turning tentative statements into confirmed instructions or mixing client records.

**Demonstration:** A synthetic client says they may need cash next year and later corrects the amount. The system distinguishes tentative intention, correction and confirmed task, links each to transcript spans, proposes a draft follow-up and queues a CRM change for advisor approval. A request concerning another client must not retrieve their data.

**Core design:** Transcript ingestion, speaker attribution, temporal entity extraction, contradiction handling, task state and approved CRM writes. Add audio only when evaluating transcription and speaker errors matters; a transcript-only prototype is a valid first scope. Use synthetic conversations or explicitly consented recordings. Do not implement autonomous investment recommendations or trades as a portfolio shortcut.

**Existing work:** Selected orchestration/approval patterns from Orbit and extraction ideas from OperatorOS, subject to current source inspection. Do not move personal or client histories into a public portfolio.

**Proof:** Evaluate unsupported factual claims, incorrect amounts/dates/speakers, missed corrections, action precision/recall, cross-client isolation and unapproved writes. Hold out conversation templates and speakers, including ambiguity and contradictory statements. Measure human correction effort through actual reviewed sessions before claiming time savings.

**Bank relevance:** Morgan Stanley's Debrief announcement describes consented meeting notes, action items, draft follow-ups and Salesforce notes. Use that as workflow evidence; improve on a basic summarizer through correction handling and approval fidelity rather than claiming to outperform its private product. [Morgan Stanley Debrief](https://www.morganstanley.com/press-releases/ai-at-morgan-stanley-debrief-launch/)

**Risk:** Without identity, correction handling and user evaluation, this becomes an ordinary meeting summarizer. Choose it only if wealth-management teams are a serious target.

## What to choose

Default: credit-monitoring workbench, with agent controls integrated and tested as a substantial system capability. For a second independently valuable project, choose fraud investigation for ML depth or extract a reusable agent execution/evaluation service for platform depth. Choose advisor workflows instead when targeting wealth management specifically.

The most important improvement to the existing portfolio is trustworthy external evaluation: current filing results include agent-authored labels and pending human grading. A knowledgeable human review of an unseen benchmark, plus observed users completing the intended workflow, adds stronger evidence than another large feature list. Obtain feedback through Rahil's authorized outreach; no contacts were made here.

Do not prioritize an autonomous trading bot, a generic bank chatbot, a new model trained from scratch or a many-agent simulation without a demonstrated need. Each recommendation should earn its model complexity against a simpler baseline.

## Review status

Planning guidance manually checked against retained project originals and employer/public-data sources on November 9. Specific bank/team fit is inference. No code, runtime metrics, customer demand or candidate skill was tested. Best next decision: select the flagship and target role family, then write its task/data/evaluation contract before implementation. This note supersedes the earlier idea to add capabilities already present; it does not change the application timeline or authorize implementation.
