"""Evidence-limited Gemini explanation service for fictional demo health records.

The deterministic monitoring engine owns all classifications; this module never
changes risk or readings. Cloud explanation is OPTIONAL, with safe offline fallback.
"""
from __future__ import annotations
import logging
import os
from collections.abc import Callable
from typing import Any

log = logging.getLogger(__name__)
METRICS = {
    'heart_rate_bpm': 'bpm', 'spo2_percent': '%',
    'sleep_duration_hours': 'hours', 'sleep_quality_score': '/100',
    'stress_score': '/10', 'activity_steps': 'steps',
    'activity_minutes': 'minutes',
}
SYSTEM = """You are ASTROCARE AI, a health-monitoring research PROTOTYPE assistant.
Only explain facts present in the evidence JSON supplied by the server.
All readings are from a FICTIONAL astronaut and are SIMULATED.
Never invent values, data provenance, mission procedures or clinical research.
Do not diagnose, prescribe, recommend medication changes, or state that anyone is safe.
Never assign, adjust or override the risk engine classification.
NASA DONKI event listings are context only and never establish personal radiation dose.
Never infer cabin conditions, radiation exposure or medical effects from space-weather events.
If evidence is insufficient, state what is missing.
For urgent symptoms, advise promptly contacting qualified medical support and following
approved local/mission emergency procedures, not relying on the chatbot.
Respond in concise plain English. Use exact numeric evidence when relevant.
Do not cite NASA or clinical studies unless a verified source is supplied.
"""


def assemble_evidence(data: list[dict], baseline: dict, risk: dict, *, days: int = 7,
                      space_weather: dict | None = None) -> dict[str, Any]:
    last = data[-1] if data else None
    history = data[-min(days, len(data)):]
    summaries = {}
    for field, unit in METRICS.items():
        values = [float(r[field]) for r in history if r.get(field) is not None and r.get('quality_status') == 'ok']
        summaries[field] = {'mean': round(sum(values)/len(values), 2) if values else None,
                            'minimum': min(values) if values else None,
                            'maximum': max(values) if values else None,
                            'n_valid': len(values), 'unit': unit}
    missing = [key for key in METRICS if last is None or last.get(key) is None]
    return {
        'subject': 'FICTIONAL AST-042', 'data_source': 'SIMULATED',
        'latest_timestamp_utc': last.get('timestamp_utc') if last else None,
        'latest_source': last.get('source') if last else None,
        'latest_quality': last.get('quality_status') if last else None,
        'latest_confidence': last.get('confidence') if last else None,
        'latest': {key: last.get(key) if last else None for key in METRICS},
        'data_quality': {'missing_latest_metrics': missing,
                         'latest_quality_flag': last.get('quality_status') if last else 'no_data',
                         'records_in_recent_window': len(history),
                         'quality_checked_valid_records': sum(r.get('quality_status') == 'ok' for r in history)},
        'reference_baseline': {key: {'value': value, 'unit': METRICS[key], 'kind': 'illustrative demo reference, not clinically established'}
                               for key, value in baseline.items() if key in METRICS},
        'recent_window': {'max_records': days, 'records_available': len(history), 'metrics': summaries},
        'risk_engine': {'status': risk.get('status'), 'severity': risk.get('severity'),
                        'reasons': risk.get('reasons', []), 'action': risk.get('action'),
                        'origin': 'deterministic illustrative rules'},
        'space_weather': space_weather or {'source':'NASA DONKI','status':'unavailable','retrieved_at':None,'events':[]},
        'verified_research_references': [],
    }


def offline_explanation(question: str, evidence: dict) -> str:
    latest = evidence['latest']
    rules = evidence['risk_engine']
    question = question.lower()
    urgent = any(word in question for word in ('emergency', 'chest pain', 'unconscious', 'cannot breathe', 'severe shortness of breath'))
    if urgent:
        return 'If this is a real urgent situation, contact qualified medical support immediately and follow approved emergency procedures. This software cannot assess emergencies.'
    if any(word in question for word in ('space weather','solar','cme','flare','geomagnetic','radiation event')):
        weather=evidence.get('space_weather') or {}
        events=weather.get('events') or []
        if not events:
            return f"No NASA DONKI event records are available in the server cache (status: {weather.get('status','unavailable')}). Refresh the Space Environment page. DONKI does not provide an astronaut's personal radiation dose."
        details=[]
        for event in events[-5:]:
            label=event.get('classification') or 'classification not reported'
            details.append(f"{event.get('event_type','event')} at {event.get('event_time') or 'time not reported'} ({label})")
        return (f"NASA DONKI cache status: {weather.get('status')}; retrieved at {weather.get('retrieved_at') or 'not available'}. "
                f"Available catalog events: {'; '.join(details)}. These are space-weather observations, not personal radiation-dose measurements or evidence of a crew health effect.")
    if any(word in question for word in ('quality','missing','confidence','source')):
        quality=evidence.get('data_quality',{})
        missing=', '.join(quality.get('missing_latest_metrics',[])) or 'none of the tracked fields'
        if evidence['latest_timestamp_utc'] is None:
            return 'No readings are available, so source, timestamp, confidence and missing-measurement quality cannot be assessed.'
        return (f"Latest source: {evidence.get('latest_source') or 'not reported'}; timestamp: {evidence['latest_timestamp_utc']}; "
                f"quality flag: {quality.get('latest_quality_flag')}; confidence: {evidence.get('latest_confidence') if evidence.get('latest_confidence') is not None else 'not reported'}. "
                f"Missing latest metrics: {missing}. The recent window contains {quality.get('quality_checked_valid_records',0)} quality-checked records.")
    if evidence['latest_timestamp_utc'] is None:
        return 'No readings are available. I cannot assess a health trend.'
    summary = ', '.join(f'{name}: {latest[name]} {unit}' for name, unit in METRICS.items() if latest[name] is not None)
    triggers = '; '.join(str(x.get('detail', x.get('rule', ''))) for x in rules['reasons']) or 'No illustrative alert rules triggered.'
    means = evidence['recent_window']['metrics']
    trends = ', '.join(f"{key}: {value['mean']} {value['unit']} mean from {value['n_valid']} valid records"
                       for key, value in means.items() if value['mean'] is not None)
    return (f"Latest SIMULATED readings at {evidence['latest_timestamp_utc']}: {summary}. "
            f"Recent-window summaries: {trends or 'no valid trend values'}. "
            f"The fixed demo risk engine reports {rules['status']}. Reasons: {triggers} "
            f"Suggested demo workflow: {rules['action']} These readings are fictional; this is not a diagnosis.")


def explain(question: str, evidence: dict, generator: Callable[[str, dict], str] | None = None) -> dict:
    """Use Gemini only when explicitly configured; deterministic fallback otherwise.

    Generator can be injected by tests. It only receives reduced server-computed evidence.
    """
    answer = offline_explanation(question, evidence)
    mode = 'deterministic_offline_fallback'
    configured = bool(os.getenv('GEMINI_API_KEY') and os.getenv('GEMINI_MODEL'))
    if generator is not None or configured:
        try:
            candidate = (generator or _gemini_generate)(question, evidence)
            if not isinstance(candidate, str) or not candidate.strip():
                raise ValueError('Empty or non-text model response')
            # The top-level risk, baseline, and source fields are authoritative and
            # are deliberately NEVER filled from the LLM response.
            if len(candidate) > 4000:
                raise ValueError('Model response too long')
            answer = candidate.strip()
            mode = 'gemini_explanation' if generator is None else 'mock_provider_explanation'
        except Exception as exc:
            log.warning('Cloud AI unavailable: %s', type(exc).__name__)
    source_names=['ASTROCARE-DEMO-V1']
    weather=evidence.get('space_weather') or {}
    if weather.get('events'):source_names.append(f"NASA DONKI ({weather.get('status')})")
    return {'answer': answer, 'mode': mode, 'sources': source_names,
            'simulated': True, 'risk_status': evidence['risk_engine']['status'],
            'alert_reasons': evidence['risk_engine']['reasons'],
            'evidence': evidence,
            'disclaimer': 'Research demonstration only. No clinical validation.'}


def _gemini_generate(question: str, evidence: dict) -> str:
    import json
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=os.environ['GEMINI_API_KEY'],
                          http_options=types.HttpOptions(timeout=12000))
    try:
        response = client.models.generate_content(
            model=os.environ['GEMINI_MODEL'],
            contents=f"SERVER VERIFIED EVIDENCE (JSON):\n{json.dumps(evidence, allow_nan=False)}\n\nUSER QUESTION: {question}",
            config=types.GenerateContentConfig(system_instruction=SYSTEM,
                                               temperature=0.1, max_output_tokens=700))
        return response.text or ''
    finally:
        client.close()
