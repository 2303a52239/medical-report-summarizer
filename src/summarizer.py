"""LLM summarization with an offline rule-based fallback."""
from __future__ import annotations

import json
import os
import re

from .lab_checker import check_labs, abnormal_only
from .prompts import SYSTEM_PROMPT, build_user_prompt

DEFAULT_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")


def _lab_hint(text: str) -> str:
    rows = check_labs(text)
    return "\n".join(
        f"- {r.test}: {r.value} {r.unit} (range {r.low}-{r.high}, {r.range_source}) -> {r.status}"
        for r in rows
    )


def _parse_json(raw: str) -> dict:
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
    start, end = raw.find("{"), raw.rfind("}")
    return json.loads(raw[start:end + 1])


def summarize_with_llm(text: str, api_key: str, model: str | None = None,
                       language: str = "English", level: str = "Simple (patient-friendly)") -> dict:
    import anthropic

    client = anthropic.Anthropic(api_key=api_key)
    msg = client.messages.create(
        model=model or DEFAULT_MODEL,
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": build_user_prompt(text, language, level, _lab_hint(text))}],
    )
    raw = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    data = _parse_json(raw)
    data["_mode"] = "llm"
    return data


def summarize_offline(text: str) -> dict:
    """No-API fallback: lab values + keyword sections."""
    labs = check_labs(text)
    bad = abnormal_only(labs)

    def section(*keys):
        out = []
        for line in text.splitlines():
            if any(k in line.lower() for k in keys) and len(line.strip()) > 8:
                out.append(line.strip())
        return out[:6]

    urgency = "SOON" if bad else "ROUTINE"
    return {
        "report_type": "Medical report (offline mode)",
        "overview": (f"{len(labs)} lab values were detected; {len(bad)} are outside the reference range."
                     if labs else "No standard lab values were detected. Add an API key for a full AI summary."),
        "key_findings": [f"{r.test}: {r.value} {r.unit} ({r.status})" for r in labs],
        "abnormal_results": [{"test": r.test, "value": f"{r.value} {r.unit}", "status": r.status,
                              "meaning": f"Reference range {r.low}-{r.high} {r.unit}."} for r in bad],
        "diagnoses_or_impressions": section("impression", "diagnosis", "conclusion"),
        "medications": [{"name": l, "dose": "", "instructions": ""} for l in section("tab.", "cap.", "syrup", "mg ")],
        "follow_up_actions": section("follow up", "follow-up", "advice", "review after"),
        "questions_for_doctor": ["What do the abnormal results mean for me?",
                                 "Do I need repeat tests or treatment changes?"] if bad else [],
        "urgency": urgency,
        "urgency_reason": "Some values are out of range; discuss with a doctor." if bad else "No out-of-range values detected.",
        "_mode": "offline",
    }


def summarize(text: str, api_key: str | None, **kw) -> dict:
    if api_key:
        try:
            return summarize_with_llm(text, api_key, **kw)
        except Exception as exc:
            data = summarize_offline(text)
            data["_error"] = f"LLM call failed, showing offline summary: {exc}"
            return data
    return summarize_offline(text)


def to_markdown(d: dict) -> str:
    L = [f"# {d.get('report_type', 'Medical Report Summary')}", "",
         f"**Urgency:** {d.get('urgency', '-')} - {d.get('urgency_reason', '')}", "",
         "## Overview", d.get("overview", ""), "", "## Key findings"]
    L += [f"- {x}" for x in d.get("key_findings", [])]
    L += ["", "## Abnormal results"]
    L += [f"- **{a.get('test')}**: {a.get('value')} ({a.get('status')}) - {a.get('meaning')}"
          for a in d.get("abnormal_results", [])]
    L += ["", "## Diagnoses / impressions"] + [f"- {x}" for x in d.get("diagnoses_or_impressions", [])]
    L += ["", "## Medications"] + [f"- {m.get('name')} {m.get('dose', '')} {m.get('instructions', '')}"
                                  for m in d.get("medications", [])]
    L += ["", "## Follow-up"] + [f"- {x}" for x in d.get("follow_up_actions", [])]
    L += ["", "## Questions for your doctor"] + [f"- {x}" for x in d.get("questions_for_doctor", [])]
    L += ["", "---", "_AI-generated summary for understanding only. Not medical advice. Consult your doctor._"]
    return "\n".join(L)
