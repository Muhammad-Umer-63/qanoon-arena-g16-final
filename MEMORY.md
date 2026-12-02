# MEMORY.md — Group G16, M1 summary memory

## 1. What memory stores

Each session has up to 12 summary notes of at most 1,000 characters each, with exact source IDs tracked separately. Reset removes both. The notes are kept in memory for the life of the agent process.

## 2. Write policy

After citation checking, M1 asks the configured backend to rewrite the prior notes with the latest user message. The prompt asks for concise, standalone notes, prioritizes corrections, preserves names, parties, dates, sections and versions, and distinguishes user reports and uncertainty from earlier assistant statements. An abstention is passed as a status. M1 includes assistant prose only for a parsed, non-abstaining answer whose listed citations are all eligible.

An eligible ID must already have provenance in that session or be cited in the checked answer and have its complete document header in the actual answer prompt. M1 discards provenance when the rewritten notes omit that ID. Generated notes that introduce an unverified bracketed ID trigger the fallback. The fallback can preserve bracketed IDs from the user's own words as text, without authorizing them.

When the backend is absent, raises an exception, or returns invalid notes, M1 keeps the prior notes and prepends the latest user wording if it fits the character cap, the current abstention status if applicable, and eligible cited IDs if present. The trace records `status`, `reason` on fallback, and the exception type for backend errors. A fallback preserves a correction as the newest item, but earlier notes can still contain the superseded claim.

## 3. Read policy

M1 tries whole notes in priority order, skipping any that would put the complete joined text over the supplied token budget. It returns only exact, verified IDs bracketed in that text. It supplies no retrieval hint. Whole-note budgeting can drop useful context under pressure, and even well-formed summaries can omit, distort, or overstate facts. The fake-backend tests verify the handling of supplied summaries. The real-model diagnostic below gives examples of both retention and information loss.

## 4. State, citations, and overhead

Retrieved document bodies and tool outputs stay in graph state and traces. The citation checker validates the structured citation list and bracketed corpus-style IDs in answer prose. It strips `#` chunk suffixes as the answer parser does, then requires an exact, case-sensitive corpus ID in the graph's allowed set. A base ID and an `@` version must each be independently allowed. An ungrounded ID blocks the entire answer, clears citations and produces an abstention while preserving `parse_ok` and reporting `ungrounded`, `n_ungrounded`, and `action`. The check cannot establish that a source supports the claim or was in force on the requested date. The fixed graph includes every retrieved hit in its allowed set even if some hits were omitted from the answer prompt. M1 uses actual prompt exposure when retaining new IDs.

Each write can add one generation call. Its latency is included in `memory_write` and whole-turn latency, and the write item reports `summary_tokens_in` and `summary_tokens_out` when the backend returns counts. The fixed evaluator's answer token totals exclude those summary tokens. Mock generation uses the fallback because it returns answer JSON.

## 5. Local examples

These three examples are synthetic fake-backend checks.

- A user reports uncertainty about the filing date. The summary says “Sara is unsure about the filing date.” The graph passes that note into the next answer prompt. Both turns abstain in the test.
- Sara gives 4 May 2021, then corrects it to 7 May and remains unsure about section 12. The second summary records the correction and the uncertainty. The answer in the fixture is “Unsure.”
- A simulated backend error occurs after the user says “Correction: 7 May 2021, probably.” The fallback preserves that wording, records the abstention and keeps the earlier 4 May note. Resolving the conflict depends on the next successful rewrite.

## Real Qwen diagnostic (29 November 2026)

On the RTX 5060 Laptop GPU, Qwen3-4B-Instruct-2507 rewrote eight of nine summaries successfully. One write fell back with `invalid_summary`. All three sessions started with empty memory, and all nine reads matched the local tokenizer counts and stayed within budget. The maximum read was 145 tokens. `PPC-86` persisted in memory on turns when current retrieval lacked that ID. The synthetic correction retained 7 May 2021 and the uncertainty about Section 12, and the next answer repeated both. The rewrite dropped the previously supplied name Sara Khan and sometimes presented prior assistant claims with stronger confidence than warranted. Exact source matching verifies source exposure. Claim support and complete retention still require review.

Across the nine writes, including the fallback, the median `memory_write` span took 8,392 ms with 335 input tokens and 144 output tokens. The maxima were 10,489 ms, 405 input tokens, and 178 output tokens. These figures describe the diagnostic sample on this GPU. The fixed evaluator counts answer-generation tokens separately from this memory cost.


## Submitted R1 revision and trace examples

R1 models direct bracketed IDs and canonicalizes the exact [exact-id: TPA-70] wrapper only after provenance validation. It rejects unverified IDs and unseen versions. Reads authorize only IDs represented in the text that survives trimming. At the fixed 768-token budget, the original M1+A0 mean was 56.93 and the R1 M1+A0 mean was 59.80. No separate budget ablation was performed.

| Existing R1 seed-13 diagnostic | Observed behavior |
| --- | --- |
| DEV-T1-0002 turn 1, trace eaeb18052b | Empty first read. The checked answer cited TPA-70 and the write retained the canonical source ID. |
| G16-DIAG-CORRECTION turns 1–3, final trace 17734506f9 | The write replaced the tentative 4 May 2021 date with 7 May. The next read preserved the correction and uncertainty about Section 12. The answer used the date and cited SHC-105154. The earlier name was omitted. |
| DEV-T3-0041 turns 1–5, final trace f31fd27f93 | Turn 1 stored PPC-86 and turn 5 still read it. The answer used Section 390 and cited PPC-390 and SHC-122208. |

Assistant prose enters a rewrite only when parsing succeeds and the answer has a nonempty set of eligible citations covering all listed citations.
