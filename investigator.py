"""Collect evidence, find the root cause, suggest a fix."""
import asyncio, json, os
import httpx
from config import SERVICES, SLOW_DB_MS

FIXES = {
    "crash": "Restart the service",
    "slow_db": "Check slow queries and the database connection pool",
    "bad_deploy": "Roll back to the previous version",
}

async def probe(client, name, samples=3):
    async def once():
        try:
            r = await client.get(f"{SERVICES[name]['url']}/work")
            if r.status_code >= 400:
                return {"down": True}
            return r.json()
        except httpx.HTTPError:
            return {"down": True}
    results = await asyncio.gather(*(once() for _ in range(samples)))
    ok = [r for r in results if not r.get("down")]
    return {
        "down": len(ok) == 0,
        "errors": [r["error"] for r in ok if r["error"]],
        "db_ms": round(max((r["db_ms"] for r in ok), default=0)),
        "version": ok[0]["version"] if ok else None,
    }

async def collect():
    async with httpx.AsyncClient(timeout=5, trust_env=False) as client:
        data = await asyncio.gather(*(probe(client, n) for n in SERVICES))
    return dict(zip(SERVICES, data))

def symptom(e):
    if e["down"]:
        return "crash"
    if e["db_ms"] > SLOW_DB_MS:
        return "slow_db"
    if e["errors"]:
        return "bad_deploy" if e["version"] != "v1" else "unknown"
    return None

def diagnose(evidence):
    """Root cause = an unhealthy service whose dependencies are all healthy."""
    sick = {n: symptom(e) for n, e in evidence.items() if symptom(e)}
    for name, cause in sick.items():
        if not any(d in sick for d in SERVICES[name]["depends_on"]):
            return {"service": name, "cause": cause,
                    "fix": FIXES.get(cause, "Investigate manually"),
                    "affected": sorted(sick), "evidence": evidence[name]}
    return None

async def explain(report):
    """Optional plain-English summary from an LLM. Works without a key."""
    key, model = os.getenv("ANTHROPIC_API_KEY"), os.getenv("LLM_MODEL")
    if not (key and model):
        return None
    prompt = "Explain this incident in 3 sentences, using only this data: " + json.dumps(report)
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.post("https://api.anthropic.com/v1/messages",
                headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
                json={"model": model, "max_tokens": 300,
                      "messages": [{"role": "user", "content": prompt}]})
            r.raise_for_status()
            return next(b["text"] for b in r.json()["content"] if b["type"] == "text")
    except (httpx.HTTPError, StopIteration, KeyError):
        return None
