# AI Incident Investigator

Finds which microservice is causing a failure, why, and what to do. A human approves the fix.

## Architecture
    orders (8001) --> inventory (8002)
                 \--> payments  (8003)
    investigator: probe -> detect symptom -> follow dependencies -> suggest fix -> approve

## Run (Python 3.9+)
    python -m venv venv
    source venv/bin/activate        # Windows: venv\Scripts\activate
    pip install -r requirements.txt
    python -m pytest
    python run.py demo
    python run.py evaluate

Optional AI summary: set `ANTHROPIC_API_KEY` and `LLM_MODEL`.

## How it works
1. Three FastAPI services run locally; `orders` depends on the other two.
2. A failure is planted: crash, slow database or bad deployment.
3. The investigator calls each service and records errors, DB time and version.
4. The root cause is the unhealthy service with no unhealthy dependency.
5. It suggests a fix and applies it only after approval.

The diagnosis is rule-based. The LLM only explains the result.

## Results
30/30 correct on simulated faults (3 services x 3 fault types), about 0.4 s average on the build machine.

## Limitations
- Faults are simulated, one at a time, and match the rules they are tested against, so 30/30 does not predict production accuracy.
- Runs on demand; no continuous monitoring.
- The dependency map is written by hand.

## Next steps
Continuous monitoring, OpenTelemetry traces, Docker Compose, multiple simultaneous faults.
