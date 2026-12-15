from types import SimpleNamespace
from app.services.prediction_access import can_access_patient
from app.models.prediction import Prediction


def test_prediction_access_requires_assignment_or_admin():
    patient = SimpleNamespace(assigned_doctor_id=7)
    assert can_access_patient(SimpleNamespace(id=7, role="doctor"), patient)
    assert can_access_patient(SimpleNamespace(id=8, role="admin"), patient)
    assert not can_access_patient(SimpleNamespace(id=8, role="doctor"), patient)
    assert not can_access_patient(SimpleNamespace(id=7, role="viewer"), patient)
    assert not can_access_patient(SimpleNamespace(id=7, role="radiologist"), patient)
    assert not can_access_patient(SimpleNamespace(id=7, role="doctor"),
                                  SimpleNamespace(assigned_doctor_id=None))


def test_prediction_response_preserves_zero_and_missing_confidence():
    row = SimpleNamespace(alzheimer_risk_score=0, alzheimer_risk_level="low", alzheimer_confidence=None,
                          parkinson_risk_score=None, parkinson_risk_level=None)
    assert Prediction.alzheimer_prediction.fget(row) == {
        "risk_score": 0, "risk_level": "low", "confidence": None}
    assert Prediction.parkinson_prediction.fget(row) is None


def test_scoped_query_filters_real_database_rows():
    from datetime import date
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.models import User, Patient
    from app.services.prediction_access import scoped_predictions
    engine = create_engine("sqlite://")
    User.__table__.metadata.create_all(engine, tables=[User.__table__, Patient.__table__, Prediction.__table__])
    with Session(engine) as session:
        session.add_all([User(id=i, email=f"u{i}@example.test", username=f"u{i}",
                              full_name="Test", hashed_password="unused", role="doctor") for i in [1,2]])
        session.flush()
        session.add_all([Patient(id=i, patient_id=f"P{i}", first_name="Test", last_name="Test",
                                 date_of_birth=date(1960,1,1), gender="female", assigned_doctor_id=i)
                         for i in [1,2]])
        session.flush()
        session.add_all([Prediction(id=i, patient_id=i, created_by=i, disease_type="both") for i in [1,2]])
        session.commit()
        assert [p.id for p in session.scalars(scoped_predictions(SimpleNamespace(role="doctor", id=1)))] == [1]
        assert len(session.scalars(scoped_predictions(SimpleNamespace(role="admin", id=1))).all()) == 2
        assert session.scalars(scoped_predictions(SimpleNamespace(role="viewer", id=1))).all() == []
    engine.dispose()
