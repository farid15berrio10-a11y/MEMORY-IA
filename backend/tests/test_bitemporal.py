from fastapi.testclient import TestClient

from app.config import Settings
from app.database import MemoryStore
from app.llm import MockLLMProvider
from app.main import create_app


def _make_test_client() -> TestClient:
    store = MemoryStore(db_path=":memory:")
    settings = Settings(lambda_decay=0.03, use_mock_llm=True)
    app = create_app(settings=settings, store=store, llm_override=MockLLMProvider())
    return TestClient(app)


def test_bitemporal_reconciliation_and_time_travel() -> None:
    client = _make_test_client()

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["days_elapsed"] == 0

    # Day 0: initial facts
    res1 = client.post(
        "/ingest",
        json={
            "message": "Vivo en Madrid y trabajo en Empresa A y mi proyecto prioritario es Alpha."
        },
    )
    assert res1.status_code == 200
    assert len(res1.json()["bitemporal_actions"]) == 3

    # Advance 5 days and update city + job
    adv1 = client.post("/time/advance", json={"days": 5})
    assert adv1.status_code == 200
    assert adv1.json()["days_elapsed"] == 5

    res2 = client.post(
        "/ingest",
        json={"message": "Me mudé a Barcelona y trabajo en Empresa B."},
    )
    assert res2.status_code == 200
    actions = [ev["action"] for ev in res2.json()["bitemporal_actions"]]
    assert actions == ["INVALIDATE", "INVALIDATE"]

    # Check facts table has 3 ACTIVE (Barcelona, Empresa B, Alpha) and 2 SUPERSEDED (Madrid, Empresa A)
    facts_res = client.get("/facts").json()
    assert facts_res["active_count"] == 3
    assert facts_res["superseded_count"] == 2

    # Advance +45 days (total 50 days)
    adv2 = client.post("/time/advance", json={"days": 45})
    assert adv2.status_code == 200
    assert adv2.json()["days_elapsed"] == 50

    # Present query returns only ACTIVE Barcelona, while Baseline still contains Madrid
    q_present = client.post("/query", json={"question": "¿Dónde vivo ahora?"}).json()
    assert q_present["temporal_classification"]["intent"] == "PRESENT"
    bitemp_texts = [item["fact_text"] for item in q_present["bitemporal"]["retrieved"]]
    base_texts = [item["fact_text"] for item in q_present["baseline"]["retrieved"]]
    assert any("Barcelona" in t for t in bitemp_texts)
    assert not any("Madrid" in t for t in bitemp_texts)
    assert any("Madrid" in t for t in base_texts)

    # Past query recovers Madrid from SUPERSEDED history
    q_past = client.post("/query", json={"question": "¿Dónde vivía hace 48 días?"}).json()
    assert q_past["temporal_classification"]["intent"] == "PAST"
    past_texts = [item["fact_text"] for item in q_past["bitemporal"]["retrieved"]]
    assert any("Madrid" in t for t in past_texts)


def test_decay_penalizes_old_project_after_45_days() -> None:
    client = _make_test_client()

    client.post("/ingest", json={"message": "Mi proyecto prioritario es Alpha."})
    client.post("/time/advance", json={"days": 45})
    client.post("/ingest", json={"message": "Mi proyecto prioritario es Beta."})

    # Even if we check score decay math directly via query, Beta (day 45) must outrank Alpha if both active,
    # and if Alpha was superseded, Beta is the sole active priority.
    q = client.post("/query", json={"question": "¿Cuál es mi proyecto prioritario?"}).json()
    top = q["bitemporal"]["retrieved"][0]
    assert "Beta" in top["fact_text"]
    assert top["temporal_decay"] == 1.0


def test_seed_and_reset_endpoints() -> None:
    client = _make_test_client()

    seed = client.post("/demo/seed")
    assert seed.status_code == 200
    assert seed.json()["days_elapsed"] == 5
    assert seed.json()["facts_count"] == 5

    reset = client.post("/demo/reset")
    assert reset.status_code == 200
    assert reset.json()["days_elapsed"] == 0

    facts = client.get("/facts").json()
    assert facts["active_count"] == 0
    assert facts["superseded_count"] == 0
