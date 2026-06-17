"""
agents/emergency_alarm.py - Simple Reflex Agent
Triggers alerts when vital signs exceed thresholds.
No memory, no history — pure condition → action.
"""
from core.models import HospitalState, PatientStatus, UrgencyLevel


THRESHOLDS = {
    "heart_rate":        (50, 130),
    "blood_pressure":    (80, 160),
    "oxygen_saturation": (90, 100),
    "temperature":       (35.0, 39.5),
}


class EmergencyAlarmAgent:
    """
    Simple Reflex Agent: perceive → match rule → act.
    No internal state beyond the fixed rule table above.
    """

    def __init__(self):
        self.name = "Emergency Alarm"
        self.agent_type = "Simple Reflex"
        self.last_action = "Monitoring..."
        self.alerts_fired: list[str] = []

    def perceive(self, state: HospitalState) -> list[dict]:
        """Read patient vitals from shared state."""
        percepts = []
        for pid, patient in state.patients.items():
            if patient.status == PatientStatus.DISCHARGED:
                continue
            v = patient.vitals
            percepts.append({
                "patient_id": pid,
                "name": patient.name,
                "heart_rate": v.heart_rate,
                "blood_pressure": v.blood_pressure,
                "oxygen_saturation": v.oxygen_saturation,
                "temperature": v.temperature,
            })
        return percepts

    def _match_rules(self, percept: dict) -> list[str]:
        """Rule table: if percept violates threshold → fire alert."""
        violations = []
        pid = percept["patient_id"]
        name = percept["name"]

        hr = percept["heart_rate"]
        lo, hi = THRESHOLDS["heart_rate"]
        if not (lo <= hr <= hi):
            violations.append(f"[{name}] HR={hr:.0f}bpm {'LOW' if hr < lo else 'HIGH'}")

        bp = percept["blood_pressure"]
        lo, hi = THRESHOLDS["blood_pressure"]
        if not (lo <= bp <= hi):
            violations.append(f"[{name}] BP={bp:.0f}mmHg {'LOW' if bp < lo else 'HIGH'}")

        o2 = percept["oxygen_saturation"]
        lo, hi = THRESHOLDS["oxygen_saturation"]
        if o2 < lo:
            violations.append(f"[{name}] O2={o2:.1f}% CRITICAL LOW")

        temp = percept["temperature"]
        lo, hi = THRESHOLDS["temperature"]
        if not (lo <= temp <= hi):
            violations.append(f"[{name}] TEMP={temp:.1f}°C {'LOW' if temp < lo else 'HIGH'}")

        return violations

    def act(self, state: HospitalState):
        """Fire alerts into shared state for any threshold violations."""
        percepts = self.perceive(state)
        new_alerts = []

        for percept in percepts:
            violations = self._match_rules(percept)
            for v in violations:
                alert = f"🚨 ALARM: {v}"
                new_alerts.append(alert)
                state.add_alert(alert)

                # Side effect: escalate patient urgency
                pid = percept["patient_id"]
                patient = state.patients[pid]
                if patient.urgency != UrgencyLevel.CRITICAL:
                    patient.urgency = UrgencyLevel.CRITICAL
                    patient.status = PatientStatus.CRITICAL

        if new_alerts:
            self.last_action = f"Fired {len(new_alerts)} alarm(s)"
            self.alerts_fired = new_alerts[-3:]
        else:
            self.last_action = "All vitals nominal"
            self.alerts_fired = []
