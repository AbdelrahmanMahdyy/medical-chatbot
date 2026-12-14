import json

from fastapi.testclient import TestClient

from app.config import DATA_DIR
from app.hospital import get_hospital, normalize
from app.main import app

client = TestClient(app)
h = get_hospital()


def test_dataset_integrity():
    spec_ids = {s["id"] for s in h.specializations}
    for b in h.branches:
        for sid in b["specialization_ids"]:
            assert sid in spec_ids
            assert h.find_doctors(specialty_id=sid, branch_id=b["id"]), (b["id"], sid)
    kb = json.loads((DATA_DIR / "medical_kb.json").read_text(encoding="utf-8"))
    assert all(e["specialty_id"] in spec_ids for e in kb)


def test_normalize_arabic_and_titles():
    assert normalize("د. سارة") == normalize("دكتور ساره")
    assert normalize("Dr. Sarah") == "sarah"


def test_find_branch_and_specialty_bilingual():
    assert h.find_branches("alex")[0]["id"] == "BR-ALX"
    assert h.find_branches("الإسكندرية")[0]["id"] == "BR-ALX"
    assert h.find_specialties("قلب")[0]["id"] == "SP-CARD"
    assert h.find_specialties("cardiologists")[0]["id"] == "SP-CARD"


def test_doctor_matching_is_ambiguous_when_it_should_be():
    sarahs = h.find_doctors("Dr. Sarah")
    assert {d["id"] for d in sarahs} == {"DOC-001", "DOC-014"}
    neuro = h.find_doctors("Dr. Sarah", specialty_id="SP-NEUR")
    assert [d["name"] for d in neuro] == ["Dr. Sarah Hassan"]
    assert h.find_doctors("د. سارة حسن")[0]["id"] == "DOC-001"


def test_lookup_endpoints():
    assert len(client.get("/branches").json()) == 4
    docs = client.get("/doctors", params={"specialty": "Cardiology", "branch": "Riyadh"}).json()
    assert {d["name"] for d in docs} == {"Dr. Khalid Al-Mansouri", "Dr. Layla Nasser"}
    specs = client.get("/specializations", params={"branch": "Alexandria"}).json()
    assert "Neurology" in [s["name"] for s in specs]
