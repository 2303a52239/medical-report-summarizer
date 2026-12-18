"""Rule-based lab value checker. Works offline and cross-checks the LLM."""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict

# name: (aliases, default_low, default_high, unit)  -- general adult reference ranges
REFERENCE = {
    "Hemoglobin": (["hemoglobin", "haemoglobin", "hb"], 12.0, 17.5, "g/dL"),
    "WBC": (["wbc", "total leucocyte count", "total leukocyte count", "tlc"], 4000, 11000, "/cumm"),
    "Platelets": (["platelet count", "platelets", "plt"], 150000, 450000, "/cumm"),
    "RBC": (["rbc", "red blood cell count"], 4.0, 6.0, "million/cumm"),
    "Hematocrit": (["hematocrit", "pcv", "haematocrit"], 36, 52, "%"),
    "Fasting Glucose": (["fasting blood sugar", "fasting glucose", "fbs", "glucose fasting"], 70, 100, "mg/dL"),
    "Postprandial Glucose": (["postprandial", "ppbs", "post prandial"], 70, 140, "mg/dL"),
    "HbA1c": (["hba1c", "glycosylated hemoglobin", "glycated hemoglobin"], 4.0, 5.6, "%"),
    "Total Cholesterol": (["total cholesterol", "cholesterol total"], 0, 200, "mg/dL"),
    "LDL": (["ldl cholesterol", "ldl"], 0, 100, "mg/dL"),
    "HDL": (["hdl cholesterol", "hdl"], 40, 100, "mg/dL"),
    "Triglycerides": (["triglycerides", "tg"], 0, 150, "mg/dL"),
    "Creatinine": (["serum creatinine", "creatinine"], 0.6, 1.3, "mg/dL"),
    "Urea": (["blood urea", "urea"], 15, 45, "mg/dL"),
    "SGPT (ALT)": (["sgpt", "alt"], 7, 56, "U/L"),
    "SGOT (AST)": (["sgot", "ast"], 10, 40, "U/L"),
    "Total Bilirubin": (["total bilirubin", "bilirubin total"], 0.1, 1.2, "mg/dL"),
    "TSH": (["tsh"], 0.4, 4.5, "mIU/L"),
    "Vitamin D": (["vitamin d", "25-oh vitamin d"], 30, 100, "ng/mL"),
    "Vitamin B12": (["vitamin b12", "b12"], 200, 900, "pg/mL"),
    "Sodium": (["sodium", "na+"], 135, 145, "mmol/L"),
    "Potassium": (["potassium", "k+"], 3.5, 5.1, "mmol/L"),
    "Uric Acid": (["uric acid"], 3.5, 7.2, "mg/dL"),
}

_NUM = r"\d+(?:,\d{3})*(?:\.\d+)?"


@dataclass
class LabResult:
    test: str
    value: float
    unit: str
    low: float
    high: float
    status: str          # LOW / HIGH / NORMAL
    range_source: str    # "report" or "default"

    def to_dict(self):
        return asdict(self)


def _num(s: str) -> float:
    return float(s.replace(",", ""))


def check_labs(text: str) -> list[LabResult]:
    results: dict[str, LabResult] = {}
    for line in text.splitlines():
        low_line = line.lower().strip()
        if not low_line:
            continue
        for test, (aliases, dlo, dhi, unit) in REFERENCE.items():
            if test in results:
                continue
            for alias in sorted(aliases, key=len, reverse=True):
                m = re.match(rf"^\W*{re.escape(alias)}\b[^\d\n]*?({_NUM})", low_line)
                if not m:
                    continue
                value = _num(m.group(1))
                rest = low_line[m.end():]
                rng = re.search(rf"({_NUM})\s*(?:-|–|to)\s*({_NUM})", rest)
                if rng:
                    lo, hi, src = _num(rng.group(1)), _num(rng.group(2)), "report"
                    if lo >= hi:
                        lo, hi, src = dlo, dhi, "default"
                else:
                    lo, hi, src = dlo, dhi, "default"
                status = "LOW" if value < lo else "HIGH" if value > hi else "NORMAL"
                results[test] = LabResult(test, value, unit, lo, hi, status, src)
                break
    return list(results.values())


def abnormal_only(results: list[LabResult]) -> list[LabResult]:
    return [r for r in results if r.status != "NORMAL"]
