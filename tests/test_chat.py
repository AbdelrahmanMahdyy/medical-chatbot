"""Conversation-flow tests with the LLM stubbed out, so they run offline and deterministically."""
import json

import pytest

from app import chat as engine


@pytest.fixture
def fake_llm(monkeypatch):
    """Queue router decisions; medical/smalltalk calls return a canned answer."""
    routes: list[dict] = []

    def _llm(system, messages, json_mode=False, temperature=0.3):
        if json_mode:
            r = routes.pop(0)
            return json.dumps({"language": "en", "doctor": None, "specialty": None, "branch": None} | r)
        _llm.last_system = system
        return "Rest and drink fluids. Would you like to book an appointment?"

    monkeypatch.setattr(engine, "_llm", _llm)
    engine._sessions.clear()
    return routes, _llm


def test_medical_then_yes_then_pick_doctor(fake_llm):
    routes, llm = fake_llm
    routes += [{"intent": "medical"}, {"intent": "book"}, {"intent": "book", "doctor": "Sarah"}]
    sid, r1 = engine.chat("I've had a severe headache and fever for two days")
    assert set(r1) == {"answer"}
    assert "Neurology" in llm.last_system and "Headache with fever" in llm.last_system
    _, r2 = engine.chat("yes please", sid)
    assert r2["action"] == "select_doctor"  # several neurologists, so the bot asks which one
    assert all(o["specialty"] == "Neurology" for o in r2["options"])
    _, r3 = engine.chat("Dr. Sarah", sid)
    assert r3["action"] == "book_appointment"
    assert (r3["doctor_name"], r3["specialty"], r3["branch"]) == ("Dr. Sarah Hassan", "Neurology", "Cairo")
    assert r3["hospital"] == "Nile Crescent Medical Group - Cairo Branch"


def test_direct_booking_matches_spec_example(fake_llm):
    routes, _ = fake_llm
    routes.append({"intent": "book", "doctor": "Dr. Sarah", "specialty": "Neurology", "branch": "Cairo"})
    _, r = engine.chat("Yes, I want to book with Dr. Sarah in Neurology at the Cairo branch")
    assert r["action"] == "book_appointment" and r["doctor_id"] == "DOC-001" and r["branch_id"] == "BR-CAI"


def test_ambiguous_doctor_is_never_guessed(fake_llm):
    routes, _ = fake_llm
    routes.append({"intent": "book", "doctor": "Sarah"})
    _, r = engine.chat("book me with dr sarah")
    assert r["action"] == "select_doctor" and len(r["options"]) == 2


def test_unknown_doctor_offers_real_options(fake_llm):
    routes, _ = fake_llm
    routes.append({"intent": "book", "doctor": "Dr. Gregory House", "specialty": "Cardiology", "branch": "Riyadh"})
    _, r = engine.chat("book with Dr. Gregory House, cardiology, Riyadh")
    assert r["action"] == "select_doctor"
    assert {o["name"] for o in r["options"]} == {"Dr. Khalid Al-Mansouri", "Dr. Layla Nasser"}


def test_list_doctors_arabic_mentions(fake_llm):
    routes, _ = fake_llm
    routes.append({"intent": "list_doctors", "language": "ar", "specialty": "القلب", "branch": "الرياض"})
    _, r = engine.chat("مين دكاترة القلب في فرع الرياض؟")
    assert r["action"] == "list_doctors" and r["specialty"] == "Cardiology" and r["branch"] == "Riyadh"
    assert len(r["doctors"]) == 2


def test_list_specializations_and_branches(fake_llm):
    routes, _ = fake_llm
    routes += [{"intent": "list_specializations", "branch": "Alexandria"}, {"intent": "list_branches"}]
    sid, r = engine.chat("What specializations are available at the Alexandria branch?")
    assert r["action"] == "list_specializations" and "Neurology" in r["specializations"]
    _, r = engine.chat("where are your branches?", sid)
    assert r["action"] == "list_branches" and len(r["branches"]) == 4


def test_unknown_branch(fake_llm):
    routes, _ = fake_llm
    routes.append({"intent": "list_doctors", "branch": "Paris"})
    _, r = engine.chat("doctors in Paris?")
    assert r["action"] == "unknown_branch" and "Cairo" in r["options"]


def test_router_failure_falls_back_to_medical(monkeypatch):
    engine._sessions.clear()

    def broken(system, messages, json_mode=False, temperature=0.3):
        if json_mode:
            raise RuntimeError("rate limited")
        return "answer"

    monkeypatch.setattr(engine, "_llm", broken)
    _, r = engine.chat("عندي كحة")
    assert r == {"answer": "answer"}


def test_conversation_survives_cold_start(fake_llm):
    """A new server instance (empty memory) restores the conversation from the session token."""
    routes, _ = fake_llm
    routes += [{"intent": "medical"}, {"intent": "book"}]
    sid, _ = engine.chat("I've had a severe headache and fever for two days")
    engine._sessions.clear()
    _, r2 = engine.chat("yes please", sid)
    assert r2["action"] == "select_doctor"
    assert all(o["specialty"] == "Neurology" for o in r2["options"])


def test_tampered_session_token_starts_fresh(fake_llm):
    routes, _ = fake_llm
    routes += [{"intent": "medical"}, {"intent": "other"}]
    sid, _ = engine.chat("I've had a severe headache and fever for two days")
    engine._sessions.clear()
    head, token = sid.split(".", 1)
    engine.chat("hello", f"{head}.{'A' * len(token)}")
    assert engine._sessions[head].messages[0]["content"] == "hello"
