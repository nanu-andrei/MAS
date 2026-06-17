# Autonomous Hospital — Multi-Agent System

A simulation of a smart hospital managed by five AI agents, visualised in real time with Pygame.

## Setup

```bash
pip install -r requirements.txt
python main.py
```

## Project Structure

```
autonomous_hospital/
├── main.py                         # Entry point
├── requirements.txt
├── core/
│   ├── models.py                   # Shared data classes (Patient, Nurse, Surgery, ...)
│   └── simulation.py               # Tick engine + vital evolution
├── agents/
│   ├── emergency_alarm.py          # Simple Reflex Agent
│   ├── patient_monitor.py          # Model-Based Agent
│   ├── nurse_scheduler.py          # Goal-Based Agent  (NetworkX routing)
│   ├── surgery_optimizer.py        # Utility-Based Agent
│   └── diagnostic_assistant.py    # Learning Agent   (online weight update)
└── ui/
    └── renderer.py                 # Pygame renderer
```

## Agents

| Agent | Type | Responsibility |
|---|---|---|
| Emergency Alarm | Simple Reflex | Fires instant alerts when vitals breach thresholds |
| Patient Monitor | Model-Based | Tracks vital trends over time; catches gradual deterioration |
| Nurse Scheduler | Goal-Based | Routes nurses via shortest-path to guarantee visit frequency |
| Surgery Optimizer | Utility-Based | Scores pending surgeries and fills available ORs greedily |
| Diagnostic Assistant | Learning | Updates feature weights from resolved cases; improves risk scoring |

## Controls

| Key | Action |
|---|---|
| `SPACE` | Pause / Resume |
| `C` | Inject a critically ill patient |
| `↑ / ↓` | Speed up / slow down simulation |
| `ESC` | Quit |

## UI Sections

- **Left** — Hospital floor grid: patient rooms, status colours, vitals, nurse positions
- **Centre** — Agent cards: live status, last action, and agent-specific details
- **Right** — Scrolling alert log + per-patient O₂ sparklines
