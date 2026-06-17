"""
agents/diagnostic_assistant.py - Learning Agent
Improves diagnosis confidence by learning patterns from past outcomes.
Uses a simple Naive Bayes-style feature weight update (no external ML lib).
"""
import math
from core.models import HospitalState, PatientStatus


FEATURE_KEYS = ["heart_rate", "blood_pressure", "oxygen_saturation", "temperature"]

# Initial prior weights for each feature contributing to diagnosis risk
INITIAL_WEIGHTS = {
    "heart_rate": 0.25,
    "blood_pressure": 0.25,
    "oxygen_saturation": 0.30,
    "temperature": 0.20,
}


def vitals_to_features(v) -> dict:
    """Normalise vitals to [0,1] risk features."""
    return {
        "heart_rate":        min(1.0, max(0.0, (abs(v.heart_rate - 80) - 20) / 50)),
        "blood_pressure":    min(1.0, max(0.0, (abs(v.blood_pressure - 105) - 15) / 55)),
        "oxygen_saturation": min(1.0, max(0.0, (95 - v.oxygen_saturation) / 10)),
        "temperature":       min(1.0, max(0.0, (abs(v.temperature - 37) - 0.5) / 2.5)),
    }


class DiagnosticAssistantAgent:
    """
    Learning Agent: maintains feature weights updated via online learning.
    Each confirmed critical outcome reinforces the weights of features
    that were elevated at the time of diagnosis.
    """

    def __init__(self):
        self.name = "Diagnostic Assistant"
        self.agent_type = "Learning"
        self.last_action = "Ready. No history yet."
        self.weights = dict(INITIAL_WEIGHTS)
        self.learning_rate = 0.05
        self.episodes = 0
        self.recent_diagnoses: list[str] = []

        # Memory: {patient_id: features at last assessment}
        self.last_features: dict[int, dict] = {}

    def _compute_confidence(self, features: dict) -> float:
        """Weighted dot product → sigmoid → confidence in [0,1]."""
        raw = sum(self.weights[k] * features[k] for k in FEATURE_KEYS)
        # Sigmoid: higher raw = higher risk confidence
        return 1 / (1 + math.exp(-5 * (raw - 0.3)))

    def _update_weights(self, features: dict, outcome_was_critical: bool):
        """
        Perceptron-style update:
        - If outcome critical and we under-predicted: reinforce relevant features.
        - If outcome stable and we over-predicted: dampen them.
        """
        predicted = self._compute_confidence(features)
        target = 1.0 if outcome_was_critical else 0.0
        error = target - predicted

        for k in FEATURE_KEYS:
            gradient = error * features[k]
            self.weights[k] += self.learning_rate * gradient
            self.weights[k] = max(0.05, min(0.95, self.weights[k]))  # clip

        # Re-normalise so weights sum to 1
        total = sum(self.weights.values())
        for k in FEATURE_KEYS:
            self.weights[k] /= total

        self.episodes += 1

    def act(self, state: HospitalState):
        """Assess each patient, update confidence, learn from resolved cases."""
        new_diagnoses = []

        for pid, patient in state.patients.items():
            if patient.status == PatientStatus.DISCHARGED:
                continue

            features = vitals_to_features(patient.vitals)
            confidence = self._compute_confidence(features)
            patient.diagnosis_confidence = confidence

            outcome_known = patient.status in (PatientStatus.RECOVERING,)
            if pid in self.last_features and outcome_known:
                # Patient recovered: was the prior assessment critical?
                prior_conf = self._compute_confidence(self.last_features[pid])
                was_critical = prior_conf > 0.6
                self._update_weights(self.last_features[pid], was_critical)

            self.last_features[pid] = features
            risk_label = "HIGH RISK" if confidence > 0.6 else ("MODERATE" if confidence > 0.35 else "LOW RISK")
            new_diagnoses.append(f"{patient.name}: {risk_label} ({confidence:.0%})")

        if new_diagnoses:
            self.last_action = f"Assessed {len(new_diagnoses)} patients. Episodes: {self.episodes}"
            self.recent_diagnoses = new_diagnoses[:3]
        else:
            self.last_action = "No patients to assess"
            self.recent_diagnoses = []
