from pathlib import Path
from src.lab_checker import check_labs, abnormal_only
from src.redact import redact_pii
from src.summarizer import summarize_offline

SAMPLE = (Path(__file__).parent.parent / "sample_data" / "sample_report.txt").read_text()


def test_detects_abnormal():
    names = {r.test: r.status for r in check_labs(SAMPLE)}
    assert names["Hemoglobin"] == "LOW"
    assert names["Platelets"] == "LOW"
    assert names["Fasting Glucose"] == "HIGH"
    assert names["TSH"] == "NORMAL"
    assert names["Vitamin D"] == "LOW"


def test_default_range_used():
    r = {x.test: x for x in check_labs(SAMPLE)}
    assert r["Total Cholesterol"].range_source == "default"
    assert r["Total Cholesterol"].status == "HIGH"


def test_redaction():
    out = redact_pii(SAMPLE)
    assert "9876543210" not in out and "Test Patient" not in out


def test_offline_summary():
    d = summarize_offline(SAMPLE)
    assert d["urgency"] == "SOON" and d["abnormal_results"]
