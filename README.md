# ClaimCheck

ClaimCheck is a reusable GenLayer Intelligent Contract primitive for settling factual claims on-chain.

Anyone can file a claim together with the public web source that should settle it. Filing is deterministic. A separate resolve step asks validators to independently fetch the source and judge it through comparative equivalence: the verdict word must match exactly, while the one-sentence reason must be semantically equivalent.

Possible verdicts are `supported`, `refuted`, and `unresolved`. If the source cannot be read or does not address the claim, ClaimCheck returns `unresolved` instead of guessing.

## API

- `file_claim(statement, source_url)` — stores a claim and returns its ID.
- `resolve_claim(claim_id)` — settles an open claim by validator consensus.
- `get_claim(claim_id)` — returns the full claim record.
- `verdict_of(claim_id)` — returns only the verdict.
- `total_claims()` — returns the number of filed claims.

## Deployment

- Network: GenLayer Studio Next
- Contract: `0xf57428d4C693c4f058883AE4CFe41FD1A073A7d1`
- Explorer: https://explorer-studio-next.genlayer.com/address/0xf57428d4C693c4f058883AE4CFe41FD1A073A7d1
- Deploy transaction: `0x1761f00238a3fe17852e4ad86f4bb5860e4c5e24e55243840f35b2e096573705`

Two test claims were filed and both reached `DECIDED` with verdict `unresolved`, because the fetched Wikipedia page returned only HTML head, metadata, and scripts rather than article text. That is the intended fail-safe behavior: no readable evidence, no guessed verdict.

## Use cases

ClaimCheck can serve as a building block for prediction-market settlement, bounty and grant verification, insurance-style payouts, and content moderation—any workflow that needs a shared answer to “does source S actually say X?”
