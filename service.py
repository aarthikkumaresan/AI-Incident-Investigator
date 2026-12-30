"""One demo microservice. Run: python service.py """
import asyncio, sys, time
import httpx, uvicorn
from fastapi import FastAPI, HTTPException
from config import SERVICES, FAULTS

def create_app(name: str) -> FastAPI:
    app = FastAPI(title=name)
    state = {"fault": None, "version": "v1"}

    @app.get("/work")
    async def work():
        if state["fault"] == "crash":
            raise HTTPException(503, "process unavailable")
        start = time.perf_counter()
        await asyncio.sleep(0.6 if state["fault"] == "slow_db" else 0.01)  # fake DB
        db_ms = (time.perf_counter() - start) * 1000
        error = None
        if state["fault"] == "bad_deploy":
            error = "KeyError in new release"
        else:
            async with httpx.AsyncClient(timeout=3, trust_env=False) as client:
                for dep in SERVICES[name]["depends_on"]:
                    try:
                        r = await client.get(f"{SERVICES[dep]['url']}/work")
                        if r.json()["error"] or r.status_code >= 400:
                            error = f"dependency {dep} failed"
                    except Exception:
                        error = f"dependency {dep} unreachable"
        return {"error": error, "db_ms": db_ms, "version": state["version"]}

    @app.post("/chaos/{fault}")
    def chaos(fault: str):
        if fault not in FAULTS + ["reset"]:
            raise HTTPException(400, "unknown fault")
        state["fault"] = None if fault == "reset" else fault
        state["version"] = "v2" if fault == "bad_deploy" else "v1"
        return state

    return app

if __name__ == "__main__":
    name = sys.argv[1]
    uvicorn.run(create_app(name), port=SERVICES[name]["port"], log_level="error")
