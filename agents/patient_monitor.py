"""
agents/patient_monitor.py - Model-Based Agent
Tracks patient state over time to detect real trends vs noise.
Maintains an internal model (history) and reasons over it.
"""
from collections import deque
from core.models import HospitalState, PatientStatus, UrgencyLevel


WINDOW = 5  # ticks of history to consider


class PatientMonitorAgent:
    """
    Model-Based Agent: maintains internal state (vitals history per patient)
    and uses it to detect genuine deterioration vs transient spikes.
    """

    def __init__(self):
        self.name = "Patient Monitor"
        self.agent_type = "Model-Based"
        self.last_action = "Initializing model..."
        self.vitals_history: dict[int, deque] = {}  # pid -> deque of Vitals
        self.trend_alerts: list[str] = []
        self.vitals_summary: list[str] = []  # current per-patient snapshot

    def _update_model(self, state: HospitalState):
        """Incorporate new vitals into internal history."""
        for pid, patient in state.patients.items():
            if pid not in self.vitals_history:
                self.vitals_history[pid] = deque(maxlen=WINDOW)
            self.vitals_history[pid].append(patient.vitals)

    def _detect_trend(self, pid: int, patient_name: str) -> list[str]:
        """Detect a worsening trend over the observation window."""
        history = self.vitals_history.get(pid, deque())
        if len(history) < 3:
            return []

        scores = [v.severity_score() for v in history]
        # Trend = consistently increasing severity
        worsening = all(scores[i] <= scores[i + 1] for i in range(len(scores) - 1))
        rate = scores[-1] - scores[0]

        alerts = []
        if worsening and rate > 0.15:
            alerts.append(f"📈 TREND: [{patient_name}] deteriorating (score {scores[-1]:.2f})")
        if scores[-1] > 0.6 and not worsening:
            alerts.append(f"⚠️  MONITOR: [{patient_name}] sustained high severity {scores[-1]:.2f}")
        return alerts

    def act(self, state: HospitalState):
        """Update internal model then fire trend-based alerts."""
        self._update_model(state)
        new_alerts = []
        summary = []

        for pid, patient in state.patients.items():
            if patient.status == PatientStatus.DISCHARGED:
                continue
            trend_alerts = self._detect_trend(pid, patient.name)
            for alert in trend_alerts:
                new_alerts.append(alert)
                state.add_alert(alert)
                # escalate if trend is confirmed bad
                if patient.urgency.value < UrgencyLevel.HIGH.value:
                    patient.urgency = UrgencyLevel.HIGH

            # Build a compact vitals snapshot for display
            v = patient.vitals
            score = v.severity_score()
            bar = "█" * int(score * 8) + "░" * (8 - int(score * 8))
            name_short = patient.name.split()[0][:8]
            summary.append(f"{name_short:<8} [{bar}] {score:.2f}")

        self.vitals_summary = summary[:4]  # show up to 4 patients

        if new_alerts:
            self.last_action = f"Detected {len(new_alerts)} trend(s)"
            self.trend_alerts = new_alerts[-3:]
        else:
            self.last_action = "No adverse trends detected"
            self.trend_alerts = []