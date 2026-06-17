"""
agents/surgery_optimizer.py - Utility-Based Agent
Prioritizes surgical procedures by maximizing a utility function
that weighs urgency, wait time, and available operating rooms.
"""
from core.models import HospitalState, Surgery, PatientStatus, UrgencyLevel


class SurgeryOptimizerAgent:
    """
    Utility-Based Agent: ranks all pending surgeries by a computed
    utility score and schedules the highest-utility ones first,
    subject to available operating-room resources.
    """

    def __init__(self):
        self.name = "Surgery Optimizer"
        self.agent_type = "Utility-Based"
        self.last_action = "No surgeries pending"
        self.scheduled: list[str] = []
        self.surgery_counter = 0

    def _pending_surgeries(self, state: HospitalState) -> list:
        """Collect surgeries that are not yet scheduled or completed."""
        pending = []
        for sid, surg in state.surgeries.items():
            if not surg.scheduled and not surg.completed:
                score = surg.utility_score(state.tick, state.available_or)
                pending.append((score, sid, surg))
        pending.sort(key=lambda x: -x[0])  # highest utility first
        return pending

    def _start_surgery(self, surg: Surgery, state: HospitalState):
        """Book an operating room and mark patient IN_SURGERY."""
        state.available_or -= 1
        surg.scheduled = True
        surg.started_at = state.tick
        patient = state.patients.get(surg.patient_id)
        if patient:
            patient.status = PatientStatus.IN_SURGERY
            state.add_alert(f"🔪 SURGERY: {patient.name} started (OR {3 - state.available_or})")

    def _complete_surgeries(self, state: HospitalState):
        """Check if any running surgeries have finished."""
        for surg in state.surgeries.values():
            if surg.scheduled and not surg.completed:
                elapsed = state.tick - surg.started_at
                if elapsed >= surg.duration_ticks:
                    surg.completed = True
                    state.available_or = min(3, state.available_or + 1)
                    patient = state.patients.get(surg.patient_id)
                    if patient:
                        patient.status = PatientStatus.RECOVERING
                        patient.urgency = UrgencyLevel.LOW
                        patient.surgery_scheduled = False
                        state.add_alert(f"✅ DONE: {patient.name}'s surgery complete")

    def maybe_create_surgery(self, state: HospitalState):
        """Auto-create surgery entries for critical patients who need one."""
        for pid, patient in state.patients.items():
            if (patient.urgency == UrgencyLevel.CRITICAL
                    and not patient.surgery_scheduled
                    and patient.status not in (PatientStatus.IN_SURGERY, PatientStatus.RECOVERING)):
                self.surgery_counter += 1
                new_surg = Surgery(
                    id=self.surgery_counter,
                    patient_id=pid,
                    urgency=patient.urgency,
                    duration_ticks=20 + (4 - patient.urgency.value) * 5,
                )
                state.surgeries[self.surgery_counter] = new_surg
                patient.surgery_scheduled = True

    def act(self, state: HospitalState):
        """Complete finished surgeries, then schedule highest-utility pending ones."""
        self._complete_surgeries(state)
        self.maybe_create_surgery(state)

        pending = self._pending_surgeries(state)
        new_scheduled = []

        for score, sid, surg in pending:
            if state.available_or <= 0:
                break
            self._start_surgery(surg, state)
            patient = state.patients.get(surg.patient_id)
            name = patient.name if patient else f"P{surg.patient_id}"
            new_scheduled.append(f"{name} (util={score:.2f})")

        if new_scheduled:
            self.last_action = f"Scheduled: {', '.join(new_scheduled)}"
            self.scheduled = new_scheduled
        elif pending:
            self.last_action = f"Waiting: {len(pending)} in queue, {state.available_or} ORs free"
            self.scheduled = []
        else:
            self.last_action = f"No pending surgeries. ORs free: {state.available_or}"
            self.scheduled = []