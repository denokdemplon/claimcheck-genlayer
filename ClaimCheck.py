# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
"""ClaimCheck - a reusable on-chain claim verification primitive for GenLayer.

Anyone can file a factual claim together with the public web source that
should settle it. Filing is fully deterministic: the claim is stored and an
id is returned, so filing can never fail on consensus. A separate resolve
step performs the non-deterministic work: every validator independently
fetches the source page and asks an LLM whether the page supports the
claim, and the network reconciles the answers through the comparative
equivalence principle (the verdict word must match exactly; the
one-sentence reason must say the same thing in similar words).

Verdicts: "supported" (the source states or clearly implies the claim),
"refuted" (the source contradicts the claim), "unresolved" (the source
does not address the claim or cannot be read - never a guess).

Other contracts and apps consume the result through the read API
(get_claim / verdict_of), which makes ClaimCheck a building block for
prediction-market settlement, bounty and grant verification, insurance
style payouts and content moderation: any workflow that needs a shared,
adversarially verifiable answer to "does source S actually say X?".
"""
import json

from genlayer import *

MAX_STATEMENT_CHARS = 300
MAX_URL_CHARS = 500
MAX_PAGE_CHARS = 6000
MAX_SUMMARY_CHARS = 280
VERDICTS = ("supported", "refuted", "unresolved")
STATUS_OPEN = "OPEN"
STATUS_DECIDED = "DECIDED"


class ClaimCheck(gl.Contract):
    claim_count: u256
    c_statement: TreeMap[str, str]
    c_source: TreeMap[str, str]
    c_submitter: TreeMap[str, str]
    c_status: TreeMap[str, str]
    c_verdict: TreeMap[str, str]
    c_summary: TreeMap[str, str]

    def __init__(self):
        self.claim_count = u256(0)

    @gl.public.write
    def file_claim(self, statement: str, source_url: str) -> str:
        """File a claim and the source that should settle it. Returns the claim id."""
        if len(statement.strip()) == 0 or len(statement) > MAX_STATEMENT_CHARS:
            raise Exception("[EXPECTED] statement must be 1-300 characters")
        if not (source_url.startswith("https://") or source_url.startswith("http://")):
            raise Exception("[EXPECTED] source_url must be an http(s) URL")
        if len(source_url) > MAX_URL_CHARS:
            raise Exception("[EXPECTED] source_url is too long")
        self.claim_count += u256(1)
        claim_id = str(int(self.claim_count))
        self.c_statement[claim_id] = statement
        self.c_source[claim_id] = source_url
        self.c_submitter[claim_id] = gl.message.sender_address.as_hex
        self.c_status[claim_id] = STATUS_OPEN
        self.c_verdict[claim_id] = ""
        self.c_summary[claim_id] = ""
        return claim_id

    @gl.public.write
    def resolve_claim(self, claim_id: str) -> str:
        """Settle an open claim by consensus over its source. Returns the verdict."""
        if self.c_status.get(claim_id) is None:
            raise Exception("[EXPECTED] unknown claim id")
        if self.c_status[claim_id] != STATUS_OPEN:
            raise Exception("[EXPECTED] claim is already decided")
        statement = self.c_statement[claim_id]
        source_url = self.c_source[claim_id]

        def evaluate() -> dict:
            page = gl.nondet.web.get(source_url)
            body = page.body.decode("utf-8", "ignore")[:MAX_PAGE_CHARS]
            if len(body.strip()) < 40:
                return {"verdict": "unresolved",
                        "summary": "The source page returned no readable content."}
            prompt = f"""You are checking one factual claim against one web page.

CLAIM: {statement}

WEB PAGE CONTENT:
{body}

Decide:
- "supported": the page states the claim or clearly implies it is true.
- "refuted": the page contradicts the claim.
- "unresolved": the page does not address the claim, or the content is
  insufficient to decide. Never guess.

Answer with ONLY a JSON object, no other text:
{{"verdict": "supported" | "refuted" | "unresolved", "summary": "one sentence stating the reason"}}"""
            raw = gl.nondet.exec_prompt(prompt)
            try:
                cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                data = json.loads(cleaned)
                verdict = str(data.get("verdict", "unresolved")).lower()
                summary = str(data.get("summary", ""))[:MAX_SUMMARY_CHARS]
            except Exception:
                verdict = "unresolved"
                summary = "The evaluation did not return a parseable verdict."
            if verdict not in VERDICTS:
                verdict = "unresolved"
            return {"verdict": verdict, "summary": summary}

        result = gl.eq_principle.prompt_comparative(
            evaluate,
            principle="The `verdict` field must be exactly the same. "
                      "The `summary` field must give the same reason, in similar words.",
        )
        verdict = result["verdict"]
        self.c_verdict[claim_id] = verdict
        self.c_summary[claim_id] = str(result["summary"])[:MAX_SUMMARY_CHARS]
        self.c_status[claim_id] = STATUS_DECIDED
        return verdict

    @gl.public.view
    def get_claim(self, claim_id: str) -> dict:
        """Full record for one claim; the read API other builders consume."""
        if self.c_status.get(claim_id) is None:
            raise Exception("[EXPECTED] unknown claim id")
        return {
            "id": claim_id,
            "statement": self.c_statement[claim_id],
            "source_url": self.c_source[claim_id],
            "submitter": self.c_submitter[claim_id],
            "status": self.c_status[claim_id],
            "verdict": self.c_verdict[claim_id],
            "summary": self.c_summary[claim_id],
        }

    @gl.public.view
    def verdict_of(self, claim_id: str) -> str:
        """Just the verdict string for one claim ('' while it is still open)."""
        if self.c_status.get(claim_id) is None:
            raise Exception("[EXPECTED] unknown claim id")
        return self.c_verdict[claim_id]

    @gl.public.view
    def total_claims(self) -> str:
        return str(int(self.claim_count))
