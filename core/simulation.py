"""
core/simulation.py - Simulation engine
Manages state, ticks, and agent orchestration.
"""
import random
import math
from core.models import (
    HospitalState, Patient, Nurse, Vitals,
    PatientStatus, UrgencyLevel
)
from agents.emergency_alarm import EmergencyAlarmAgent
from agents.patient_monitor import PatientMonitorAgent
from agents.nurse_scheduler import NurseSchedulerAgent, GRID_W, GRID_H
from agents.surgery_optimizer import SurgeryOptimizerAgent
from agents.diagnostic_assistant import DiagnosticAssistantAgent

PATIENT_NAMES = [
    "Alice Chen", "Bob Martin", "Carol Davis", "David Lee",
    "Eva Torres", "Frank Wilson", "Grace Kim", "Henry Brown",
    "Irene Scott", "James Park"
]

NURSE_NAMES = ["Nurse Ada", "Nurse Ben", "Nurse Cara", "Nurse Dan"]


def random_vitals(seed_severity: float = 0.0) -> Vitals:
    """Generate vitals with optional severity bias [0,1]."""
    def jitter(base, spread, severity_pull, danger_val):
        noise = random.gauss(0, spread)
        pull = severity_pull * (danger_val - base)
        return base + noise + pull * seed_severity

    return Vitals(
        heart_rate=jitter(80, 8, 0.8, 150),
        blood_pressure=jitter(105, 10, 0.8, 170),
        oxygen_saturation=max(70, jitter(98, 2, -0.9, 70)),
        temperature=jitter(37.0, 0.3, 0.8, 40.5),
    )


class HospitalSimulation:
    def __init__(self, num_patients: int = 8, num_nurses: int = 4):
        self.state = HospitalState()
        self._init_patients(num_patients)
        self._init_nurses(num_nurses)

        # Agent instances
        self.alarm_agent = EmergencyAlarmAgent()
        self.monitor_agent = PatientMonitorAgent()
        self.scheduler_agent = NurseSchedulerAgent(num_rooms=num_patients)
        self.surgery_agent = SurgeryOptimizerAgent()
        self.diagnostic_agent = DiagnosticAssistantAgent()

        self.agents = [
            self.alarm_agent,
            self.monitor_agent,
            self.scheduler_agent,
            self.surgery_agent,
            self.diagnostic_agent,
        ]

        self.paused = False
        self.speed = 1.0   # ticks per second

    def _init_patients(self, n: int):
        for i in range(n):
            severity = random.uniform(0.0, 0.4)
            p = Patient(
                id=i,
                name=PATIENT_NAMES[i % len(PATIENT_NAMES)],
                age=random.randint(20, 85),
                vitals=random_vitals(severity),
                room=i,
            )
            p.update_urgency()
            self.state.patients[i] = p

    def _init_nurses(self, n: int):
        for i in range(n):
            nurse = Nurse(
                id=i,
                name=NURSE_NAMES[i % len(NURSE_NAMES)],
                position=(random.randint(0, GRID_W - 1), random.randint(0, GRID_H - 1)),
            )
            self.state.nurses[i] = nurse

    def _evolve_vitals(self):
        """Naturally drift vitals each tick, with some random events."""
        for pid, patient in self.state.patients.items():
            if patient.status in (PatientStatus.DISCHARGED, PatientStatus.IN_SURGERY):
                continue

            v = patient.vitals
            # Recovering patients improve gradually
            if patient.status == PatientStatus.RECOVERING:
                v.heart_rate += random.gauss(-0.5, 1) + 0.2 * (80 - v.heart_rate)
                v.blood_pressure += random.gauss(-0.3, 1) + 0.2 * (105 - v.blood_pressure)
                v.oxygen_saturation = min(100, v.oxygen_saturation + random.gauss(0.5, 0.3))
                v.temperature += random.gauss(-0.05, 0.1) + 0.1 * (37 - v.temperature)
                # Graduate to STABLE once vitals are sufficiently normal
                if v.severity_score() < 0.25:
                    patient.status = PatientStatus.STABLE
                    patient.urgency = UrgencyLevel.LOW
                    self.state.add_alert(f"💚 STABLE: {patient.name} fully recovered")
            else:
                # Random walk with mean reversion toward normal
                v.heart_rate += random.gauss(0, 2) + 0.1 * (80 - v.heart_rate)
                v.blood_pressure += random.gauss(0, 2) + 0.1 * (105 - v.blood_pressure)
                v.oxygen_saturation = min(100, v.oxygen_saturation + random.gauss(0, 0.5))
                v.temperature += random.gauss(0, 0.1) + 0.05 * (37 - v.temperature)

                # Rare deterioration event
                if random.random() < 0.02:
                    event = random.choice(["tachycardia", "hypoxia", "fever"])
                    if event == "tachycardia":
                        v.heart_rate += random.uniform(20, 40)
                    elif event == "hypoxia":
                        v.oxygen_saturation -= random.uniform(5, 15)
                    elif event == "fever":
                        v.temperature += random.uniform(1.5, 3.0)
                    self.state.add_alert(f"⚡ EVENT: {patient.name} - {event}")

            # Clamp values to physiological range
            v.heart_rate = max(30, min(200, v.heart_rate))
            v.blood_pressure = max(50, min(220, v.blood_pressure))
            v.oxygen_saturation = max(60, min(100, v.oxygen_saturation))
            v.temperature = max(33, min(42, v.temperature))

            patient.update_urgency()

    def tick(self):
        """Advance simulation by one tick."""
        if self.paused:
            return

        self.state.tick += 1
        self._evolve_vitals()

        # Run all agents in order
        self.alarm_agent.act(self.state)
        self.monitor_agent.act(self.state)
        self.scheduler_agent.act(self.state)
        self.surgery_agent.act(self.state)
        self.diagnostic_agent.act(self.state)

    def toggle_pause(self):
        self.paused = not self.paused

    def add_critical_patient(self):
        """Inject a critically ill patient for demo purposes."""
        pid = max(self.state.patients.keys(), default=-1) + 1
        if pid >= len(PATIENT_NAMES):
            return
        p = Patient(
            id=pid,
            name=PATIENT_NAMES[pid % len(PATIENT_NAMES)] + " (ER)",
            age=random.randint(20, 85),
            vitals=random_vitals(seed_severity=0.9),
            room=pid % (GRID_W * GRID_H),
            urgency=UrgencyLevel.CRITICAL,
            status=PatientStatus.CRITICAL,
        )
        self.state.patients[pid] = p
        self.state.add_alert(f"🚑 NEW ADMIT: {p.name} — CRITICAL")