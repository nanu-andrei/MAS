"""
agents/nurse_scheduler.py - Goal-Based Agent
Goal: ensure every patient is visited within MAX_WAIT ticks.
Uses NetworkX shortest-path to route nurses efficiently.
"""
import networkx as nx
from core.models import HospitalState, Nurse, UrgencyLevel

MAX_WAIT = 15          # ticks before patient must be visited
VISIT_DURATION = 3     # ticks a nurse spends with a patient
GRID_W, GRID_H = 6, 4  # hospital floor grid


def build_hospital_graph(num_rooms: int) -> nx.Graph:
    """Build a simple grid graph connecting hospital rooms."""
    G = nx.grid_2d_graph(GRID_W, GRID_H)
    return G


class NurseSchedulerAgent:
    """
    Goal-Based Agent: plans nurse assignments to satisfy
    the visit-frequency goal for every active patient.
    """

    def __init__(self, num_rooms: int = 10):
        self.name = "Nurse Scheduler"
        self.agent_type = "Goal-Based"
        self.last_action = "Standing by..."
        self.hospital_graph = build_hospital_graph(num_rooms)
        self.assignments: list[str] = []

    def _patients_needing_visit(self, state: HospitalState) -> list:
        """Return patients sorted by wait time + urgency (most urgent first)."""
        needs = []
        for pid, patient in state.patients.items():
            wait = state.tick - patient.last_visited
            if wait >= MAX_WAIT or patient.urgency in (UrgencyLevel.CRITICAL, UrgencyLevel.HIGH):
                priority = wait + patient.urgency.value * 10
                needs.append((priority, pid, patient))
        needs.sort(key=lambda x: -x[0])
        return needs

    def _free_nurses(self, state: HospitalState) -> list:
        """Return nurses not currently assigned."""
        return [n for n in state.nurses.values() if n.busy_until <= state.tick]

    def _assign(self, nurse: Nurse, patient_id: int, state: HospitalState):
        """Assign nurse to patient and update state."""
        patient = state.patients[patient_id]
        nurse.current_patient = patient_id
        nurse.busy_until = state.tick + VISIT_DURATION
        nurse.patients_visited += 1
        patient.last_visited = state.tick
        patient.assigned_nurse = nurse.id

        # Move nurse toward patient room on the grid
        try:
            target = (patient.room % GRID_W, patient.room // GRID_W)
            path = nx.shortest_path(self.hospital_graph, nurse.position, target)
            nurse.position = path[min(2, len(path) - 1)]
        except nx.NetworkXNoPath:
            pass

    def act(self, state: HospitalState):
        """Match free nurses to patients needing visits."""
        needy = self._patients_needing_visit(state)
        free = self._free_nurses(state)
        new_assignments = []

        for nurse in free:
            if not needy:
                break
            _, pid, patient = needy.pop(0)
            # Skip if another nurse is already assigned
            if patient.assigned_nurse is not None:
                already = state.nurses.get(patient.assigned_nurse)
                if already and already.busy_until > state.tick:
                    continue
            self._assign(nurse, pid, state)
            new_assignments.append(f"Nurse {nurse.name} → {patient.name}")

        if new_assignments:
            self.last_action = f"Dispatched {len(new_assignments)} nurse(s)"
            self.assignments = new_assignments[-3:]
        else:
            remaining_wait = max(
                (state.tick - p.last_visited for p in state.patients.values()), default=0
            )
            self.last_action = f"Goal met. Max wait: {remaining_wait:.0f}t"
            self.assignments = []
