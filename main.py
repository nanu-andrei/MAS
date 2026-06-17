"""
main.py - Entry point for the Autonomous Hospital MAS
Run: python main.py
"""
from core.simulation import HospitalSimulation
from ui.renderer import Renderer


def main():
    print("=" * 60)
    print("  AUTONOMOUS HOSPITAL — Multi-Agent System")
    print("=" * 60)
    print("  Agents:")
    print("    1. Simple Reflex   — Emergency Alarm")
    print("    2. Model-Based     — Patient Monitor")
    print("    3. Goal-Based      — Nurse Scheduler")
    print("    4. Utility-Based   — Surgery Optimizer")
    print("    5. Learning        — Diagnostic Assistant")
    print()
    print("  Controls:")
    print("    SPACE    — Pause / Resume")
    print("    C        — Inject critical patient")
    print("    UP/DOWN  — Speed up / slow down")
    print("    ESC      — Quit")
    print("=" * 60)

    sim = HospitalSimulation(num_patients=8, num_nurses=4)
    renderer = Renderer(sim)
    renderer.run()


if __name__ == "__main__":
    main()
