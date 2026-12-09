# ClaimCheck — design notes (for the Builder submission)

## What it is
A reusable GenLayer Intelligent Contract primitive that lets any builder file a
factual claim together with the web source that should settle it, and get back an
on-chain verdict (supported / refuted / unresolved) produced by GenLayer consensus.

## Why it is a primitive, not a demo
- The same pattern (file -> resolve -> read verdict) is what prediction markets,
  bounties, insurance-style payouts and content moderation all need: "did X
  actually happen / does source S actually say Y?" settled by validators instead
  of a trusted oracle.
- Other contracts and apps only need the read API: get_claim(id) returns the
  full record; verdict_of(id) returns just the verdict string.

## State design
- claims: TreeMap[u256, Claim]; next_id counter.
- Claim: statement, source_url, submitter, status (open/decided), verdict, summary.
- file_claim is fully deterministic (stores only) so filing never fails on
  consensus; resolve_claim is the only non-deterministic step.

## Consensus design
- resolve_claim fetches the source page and asks an LLM whether the page
  supports the statement, requiring a fixed output format:
  "VERDICT: supported|refuted|unresolved" + "WHY: <one sentence>".
- Equivalence: prompt_comparative — validators must agree on the verdict word;
  the one-sentence justification must be semantically equivalent, not identical.
  This mirrors how the production Odyssey contracts separate the decided token
  from free-text reasoning.
- If the page cannot be fetched or does not address the statement, the verdict
  is "unresolved" rather than a guess.
