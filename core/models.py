"""
core/models.py - Data models shared across agents
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import random


class PatientStatus(Enum):
    STABLE = "STABLE"
    CRITICAL = "CRITICAL"
    IN_SURGERY = "IN_SURGERY"
    RECOVERING = "RECOVERING"
    DISCHARGED = "DISCHARGED"


class UrgencyLevel(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


@dataclass
class Vitals:
    heart_rate: float        # bpm, normal 60-100
    blood_pressure: float    # systolic mmHg, normal 90-120
    oxygen_saturation: float # %, normal 95-100
    temperature: float       # Celsius, normal 36.5-37.5

    def is_critical(self) -> bool:
        return (
            self.heart_rate < 50 or self.heart_rate > 130 or
            self.blood_pressure < 80 or self.blood_pressure > 160 or
            self.oxygen_saturation < 90 or
            self.temperature < 35 or self.temperature > 39.5
        )

    def severity_score(self) -> float:
        """0.0 = perfect, 1.0 = critical"""
        hr_score = max(0, (abs(self.heart_rate - 80) - 20) / 50)
        bp_score = max(0, (abs(self.blood_pressure - 105) - 15) / 55)
        o2_score = max(0, (95 - self.oxygen_saturation) / 10)
        temp_score = max(0, (abs(self.temperature - 37) - 0.5) / 2.5)
        return min(1.0, max(hr_score, bp_score, o2_score, temp_score))


@dataclass
class Patient:
    id: int
    name: str
    age: int
    vitals: Vitals
    status: PatientStatus = PatientStatus.STABLE
    urgency: UrgencyLevel = UrgencyLevel.LOW
    last_visited: float = 0.0       # simulation tick
    surgery_scheduled: bool = False
    diagnosis_confidence: float = 0.5
    assigned_nurse: Optional[int] = None  # nurse id
    room: int = 0

    def update_urgency(self):
        # Don't override status for patients currently in surgery or recovering
        if self.status in (PatientStatus.IN_SURGERY, PatientStatus.RECOVERING):
            return

        score = self.vitals.severity_score()
        if score > 0.75:
            self.urgency = UrgencyLevel.CRITICAL
            self.status = PatientStatus.CRITICAL
        elif score > 0.5:
            self.urgency = UrgencyLevel.HIGH
        elif score > 0.25:
            self.urgency = UrgencyLevel.MEDIUM
        else:
            self.urgency = UrgencyLevel.LOW
            self.status = PatientStatus.STABLE


@dataclass
class Nurse:
    id: int
    name: str
    current_patient: Optional[int] = None  # patient id
    position: tuple = (0, 0)               # grid position
    busy_until: float = 0.0                # tick when free again
    patients_visited: int = 0


@dataclass
class Surgery:
    id: int
    patient_id: int
    urgency: UrgencyLevel
    duration_ticks: int
    started_at: float = -1.0
    scheduled: bool = False
    completed: bool = False

    def utility_score(self, current_tick: float, available_resources: int) -> float:
        """Utility-based scoring: urgency × resource_fit × wait_penalty"""
        urgency_weight = self.urgency.value / 4.0
        wait_bonus = min(1.0, (current_tick - self.started_at) / 50) if self.started_at >= 0 else 0
        resource_ok = 1.0 if available_resources > 0 else 0.1
        return (urgency_weight * 0.6 + wait_bonus * 0.4) * resource_ok


@dataclass
class HospitalState:
    patients: dict = field(default_factory=dict)       # id -> Patient
    nurses: dict = field(default_factory=dict)         # id -> Nurse
    surgeries: dict = field(default_factory=dict)      # id -> Surgery
    alerts: list = field(default_factory=list)         # list of alert strings
    tick: float = 0.0
    available_or: int = 3                              # operating rooms
    diagnostic_history: list = field(default_factory=list)

    def add_alert(self, msg: str):
        self.alerts.append((self.tick, msg))
        if len(self.alerts) > 50:
            self.alerts.pop(0)