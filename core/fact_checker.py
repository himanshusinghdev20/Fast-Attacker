"""
Fact Checker
Searches live web via Serper API and uses Groq LLM to verify claims.
"""

import json
import re
import requests
from groq import Groq


VERDICT_PROMPT = """You are an expert fact-checker with access to real-time web search results.

CLAIM TO VERIFY:
"{claim}"

LIVE WEB SEARCH RESULTS:
{search_results}

Your task: Analyze the claim against the search results and deliver a precise verdict.

VERDICT OPTIONS:
- VERIFIED: The claim is accurate and matches current/historical data
- INACCURATE: The claim contains wrong numbers, outdated statistics, or misleading context
- FALSE: The claim is definitively wrong or fabricated — contradicted by evidence
- UNVERIFIED: Cannot determine accuracy from available search results

Respond with ONLY valid JSON in this exact format:
{{
  "verdict": "VERIFIED|INACCURATE|FALSE|UNVERIFIED",
  "confidence": <0-100 integer>,
  "explanation": "<2-3 sentence explanation with specific evidence>",
  "correct_fact": "<The accurate version of this fact, if different. null if verified.>",
  "key_evidence": "<Most relevant snippet from search results>"
}}

Be decisive. If search results clearly contradict the claim, mark it FALSE or INACCURATE.
If the claim contains an outdated statistic, mark INACCURATE and provide the current figure."""


def search_web(query: str, serper_key: str, num_results: int = 5) -> list[dict]:
    """Search the web using Serper API."""
    headers = {
        "X-API-KEY": serper_key,
        "Content-Type": "application/json"
    }
    
    payload = {
        "q": query,
        "num": num_results,
        "gl": "us",
        "hl": "en"
    }
    
    try:
        response = requests.post(
            "https://google.serper.dev/search",
            headers=headers,
            json=payload,
            timeout=10
        )
        response.raise_for_status()
        data = response.json()
        
        results = []
        
        # Add organic results
        for item in data.get("organic", [])[:num_results]:
            results.append({
                "title": item.get("title", ""),
                "snippet": item.get("snippet", ""),
                "link": item.get("link", ""),
                "type": "organic"
            })
        
        # Add answer box if present
        if "answerBox" in data:
            ab = data["answerBox"]
            results.insert(0, {
                "title": ab.get("title", "Answer Box"),
                "snippet": ab.get("answer", ab.get("snippet", "")),
                "link": ab.get("link", ""),
                "type": "answer_box"
            })
        
        # Add knowledge graph if present
        if "knowledgeGraph" in data:
            kg = data["knowledgeGraph"]
            desc = kg.get("description", "")
            if desc:
                results.insert(0, {
                    "title": kg.get("title", "Knowledge Graph"),
                    "snippet": desc,
                    "link": kg.get("website", ""),
                    "type": "knowledge_graph"
                })
        
        return results
    
    except requests.RequestException as e:
        raise RuntimeError(f"Serper API error: {e}")


def _format_search_results(results: list[dict]) -> str:
    """Format search results for LLM prompt."""
    if not results:
        return "No search results found."
    
    formatted = []
    for i, r in enumerate(results, 1):
        result_type = r.get("type", "organic")
        prefix = "🎯 FEATURED: " if result_type in ("answer_box", "knowledge_graph") else f"Result {i}: "
        formatted.append(f"{prefix}**{r['title']}**\n{r['snippet']}\nSource: {r['link']}")
    
    return "\n\n".join(formatted)


def _generate_search_query(claim: str) -> str:
    """Generate an optimized search query from a claim."""
    # Remove filler words, keep core factual content
    query = claim.strip()
    
    # Extract key numbers and entities
    numbers = re.findall(r'\$?[\d,]+\.?\d*%?', query)
    
    # For financial claims, add verification keywords
    if any(k in query.lower() for k in ["revenue", "gdp", "billion", "trillion", "market cap"]):
        query = f"{query} statistics data"
    elif any(k in query.lower() for k in ["population", "people", "born", "founded"]):
        query = f"{query} facts"
    elif any(k in query.lower() for k in ["%", "percent", "rate", "growth"]):
        query = f"{query} official data statistics"
    else:
        query = f"fact check: {query}"
    
    # Limit query length
    return query[:200]


def fact_check_claim(
    claim: str,
    groq_key: str,
    serper_key: str,
    model: str = "llama-3.3-70b-versatile",
    deep: bool = False
) -> dict:
    """
    Fact-check a single claim using Serper search + Groq LLM.
    
    Returns:
        dict with keys: claim, verdict, confidence, explanation, correct_fact, sources
    """
    client = Groq(api_key=groq_key)
    
    # Generate search query
    search_query = _generate_search_query(claim)
    
    # Search the web
    try:
        search_results = search_web(search_query, serper_key, num_results=5)
        
        # Deep search: additional query
        if deep and search_results:
            alt_query = f'"{claim[:60]}" fact check'
            alt_results = search_web(alt_query, serper_key, num_results=3)
            # Merge, deduplicate by link
            seen_links = {r["link"] for r in search_results}
            for r in alt_results:
                if r["link"] not in seen_links:
                    search_results.append(r)
                    seen_links.add(r["link"])
    
    except Exception as e:
        search_results = []
    
    formatted_results = _format_search_results(search_results)
    
    # Build verdict prompt
    prompt = VERDICT_PROMPT.format(
        claim=claim,
        search_results=formatted_results
    )
    
    # Get verdict from Groq
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a rigorous fact-checking AI. Analyze claims against search results "
                        "with precision. Be decisive — don't default to UNVERIFIED when evidence is available. "
                        "Always respond with valid JSON only."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.1,
            max_tokens=600,
        )
        
        raw = response.choices[0].message.content.strip()
        verdict_data = _parse_verdict_json(raw)
        
    except Exception as e:
        verdict_data = {
            "verdict": "UNVERIFIED",
            "confidence": 0,
            "explanation": f"Verification failed: {str(e)}",
            "correct_fact": None,
            "key_evidence": ""
        }
    
    return {
        "claim": claim,
        "verdict": verdict_data.get("verdict", "UNVERIFIED"),
        "confidence": verdict_data.get("confidence", 0),
        "explanation": verdict_data.get("explanation", "No explanation available."),
        "correct_fact": verdict_data.get("correct_fact"),
        "key_evidence": verdict_data.get("key_evidence", ""),
        "sources": search_results[:3],
        "search_query": search_query
    }


def _parse_verdict_json(raw: str) -> dict:
    """Robustly parse verdict JSON from LLM response."""
    # Try direct parse
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass
    
    # Try to extract JSON object
    json_match = re.search(r'\{.*?\}', raw, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group())
        except json.JSONDecodeError:
            pass
    
    # Fallback: extract verdict at minimum
    verdict = "UNVERIFIED"
    for v in ["VERIFIED", "INACCURATE", "FALSE", "UNVERIFIED"]:
        if v in raw.upper():
            verdict = v
            break
    
    # Try to extract explanation
    explanation = raw.strip()[:500] if raw else "Could not parse verdict."
    
    return {
        "verdict": verdict,
        "confidence": 50,
        "explanation": explanation,
        "correct_fact": None,
        "key_evidence": ""
    }
