# v3.1 scope change | 25 December 2026
- User approved incorporating Companies House free public-data lookup and local counterparty knowledge into the bank-only plan.
- New docs/05-counterparty-engine.md: model selection, offline directory and client memory, optional manual API contract, context-aware loan/transfer rules and QA.
- Reallocated Day 10 to enrichment; Day 9 includes a bounded unlabelled clustering experiment; Day 3 and Days 11–12 support scoped party history and approved patterns. No extension of 18 core + 3 conditional task schedule.
- Main model remains scikit-learn TF-IDF + Logistic Regression. MiniBatch K-Means for unlabelled data, deterministic rules and entity resolution. Optional semi-supervised learning and a local Qwen3-4B LLM are stretch only; do not fine-tune or depend on cloud AI.
- Existing v3 source code was never changed; the pack is planning only. Keep original v3/older accrual roadmap archived, copy this version into the active repository only after local source audit.
- Company data is free access, not universal entitlement to reuse personal data; do not expose bank rows to APIs. Actual public dataset files and model weights have not been downloaded or benchmarked.
