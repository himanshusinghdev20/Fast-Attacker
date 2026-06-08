"""
Claim Extractor
Uses Groq LLM to identify specific verifiable claims from document text.
"""

import json
import re
from groq import Groq


CLAIM_EXTRACTION_PROMPT = """You are an expert fact-checker and claim analyst. Your task is to extract SPECIFIC, VERIFIABLE claims from the provided document text.

EXTRACT ONLY claims that are:
1. **Statistical claims** — numbers, percentages, growth rates (e.g., "GDP grew by 3.5%")
2. **Date/time claims** — specific years, dates, timelines (e.g., "founded in 1995")
3. **Financial figures** — revenue, market cap, valuations (e.g., "Apple's revenue was $394 billion")
4. **Scientific/technical facts** — measurable, specific facts (e.g., "speed of light is 300,000 km/s")
5. **Record claims** — firsts, bests, rankings (e.g., "largest economy in the world")
6. **Population/demographic data** — specific numbers about groups
7. **Comparative claims** — X is Y% larger than Z
8. **Named entity facts** — specific facts about companies, people, places

DO NOT extract:
- Opinions or subjective statements
- Vague general statements without specific numbers
- Future predictions or projections
- Claims that cannot be fact-checked

Return a JSON array of claim strings. Each claim must be:
- Self-contained and specific
- Include the exact figure/date/stat mentioned
- Under 200 characters

Return ONLY valid JSON, no explanation:
["claim 1", "claim 2", ...]

Document text (extract up to {max_claims} most verifiable claims):
---
{text}
---"""


def extract_claims_from_text(text: str, groq_key: str, model: str, max_claims: int = 15) -> list[str]:
    """
    Extract verifiable claims from document text using Groq LLM.
    Returns a list of claim strings.
    """
    client = Groq(api_key=groq_key)
    
    # Truncate text if too long (keep first 12000 chars for context window)
    if len(text) > 12000:
        text = text[:12000] + "\n[... document truncated for processing ...]"
    
    prompt = CLAIM_EXTRACTION_PROMPT.format(text=text, max_claims=max_claims)
    
    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "You are a precise fact-checking AI. Extract only specific, verifiable claims with concrete numbers, dates, or statistics. Return ONLY valid JSON arrays."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.1,
        max_tokens=2000,
    )
    
    raw = response.choices[0].message.content.strip()
    
    # Parse JSON from response
    claims = _parse_claims_json(raw)
    
    # Deduplicate and limit
    seen = set()
    unique_claims = []
    for claim in claims:
        claim_lower = claim.lower().strip()
        if claim_lower not in seen and len(claim.strip()) > 20:
            seen.add(claim_lower)
            unique_claims.append(claim.strip())
    
    return unique_claims[:max_claims]


def _parse_claims_json(raw: str) -> list[str]:
    """Robustly parse JSON claims from LLM response."""
    # Try direct JSON parse
    try:
        data = json.loads(raw)
        if isinstance(data, list):
            return [str(c) for c in data if c]
    except json.JSONDecodeError:
        pass
    
    # Try to extract JSON array from response
    json_match = re.search(r'\[.*?\]', raw, re.DOTALL)
    if json_match:
        try:
            data = json.loads(json_match.group())
            if isinstance(data, list):
                return [str(c) for c in data if c]
        except json.JSONDecodeError:
            pass
    
    # Fallback: extract quoted strings
    quotes = re.findall(r'"([^"]{20,200})"', raw)
    if quotes:
        return quotes
    
    # Last resort: split by newlines
    lines = [line.strip().lstrip('•-*123456789. ').strip() 
             for line in raw.split('\n') 
             if len(line.strip()) > 20]
    return [l for l in lines if l]
