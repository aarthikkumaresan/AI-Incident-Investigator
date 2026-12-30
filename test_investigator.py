from investigator import diagnose

def ev(**kw):
    return {"down": False, "errors": [], "db_ms": 10, "version": "v1", **kw}

def test_healthy():
    assert diagnose({n: ev() for n in ["orders", "inventory", "payments"]}) is None

def test_blames_dependency_not_caller():
    r = diagnose({"orders": ev(errors=["dependency payments failed"]),
                  "inventory": ev(), "payments": ev(down=True)})
    assert (r["service"], r["cause"]) == ("payments", "crash")
