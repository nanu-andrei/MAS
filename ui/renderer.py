"""
ui/renderer.py - Pygame UI
Visualises the hospital simulation with a dark medical aesthetic.
Layout:
  LEFT   : Hospital floor grid with patients & nurses
  CENTER : Agent status panels (one per agent)
  RIGHT  : Alert log + vital sparklines
"""
import pygame
import math
from typing import Optional
from core.models import PatientStatus, UrgencyLevel
from core.simulation import HospitalSimulation
from agents.nurse_scheduler import GRID_W, GRID_H

# ─── Palette ─────────────────────────────────────────────
BG          = (10,  14,  20)
PANEL_BG    = (18,  24,  34)
PANEL_BORDER= (35,  55,  80)
TEXT_MAIN   = (200, 215, 230)
TEXT_DIM    = (90,  110, 135)
TEXT_BRIGHT = (240, 248, 255)

STABLE_C    = (40,  180, 100)
CRITICAL_C  = (220, 60,  60)
SURGERY_C   = (80,  160, 240)
RECOVER_C   = (180, 130, 60)
NURSE_C     = (120, 200, 255)
ALERT_C     = (220, 80,  60)
ACCENT      = (60,  140, 220)
GRID_LINE   = (25,  38,  55)

AGENT_COLORS = {
    "Simple Reflex":  (220, 80,  80),
    "Model-Based":    (80,  180, 220),
    "Goal-Based":     (80,  200, 120),
    "Utility-Based":  (200, 160, 60),
    "Learning":       (180, 100, 220),
}

STATUS_COLOR = {
    PatientStatus.STABLE:     STABLE_C,
    PatientStatus.CRITICAL:   CRITICAL_C,
    PatientStatus.IN_SURGERY: SURGERY_C,
    PatientStatus.RECOVERING: RECOVER_C,
    PatientStatus.DISCHARGED: TEXT_DIM,
}

# ─── Layout constants ─────────────────────────────────────
W, H        = 1400, 860
GRID_AREA_W = 370
AGENT_AREA_W= 560
ALERT_AREA_W= W - GRID_AREA_W - AGENT_AREA_W   # 470
PADDING     = 12
CELL_W      = (GRID_AREA_W - PADDING * 2) // GRID_W
CELL_H      = 80


class Renderer:
    def __init__(self, sim: HospitalSimulation):
        pygame.init()
        self.screen = pygame.display.set_mode((W, H))
        pygame.display.set_caption("Autonomous Hospital — Multi-Agent System")
        self.clock = pygame.time.Clock()
        self.sim = sim

        # Fonts
        self.font_title  = pygame.font.SysFont("consolas", 17, bold=True)
        self.font_body   = pygame.font.SysFont("consolas", 13)
        self.font_small  = pygame.font.SysFont("consolas", 11)
        self.font_big    = pygame.font.SysFont("consolas", 22, bold=True)

        # Sparkline history per patient vital
        self.sparklines: dict[int, list[float]] = {}  # pid -> o2 history
        self.MAX_SPARK = 60

    # ─── Drawing helpers ─────────────────────────────────

    def _panel(self, x, y, w, h, label: Optional[str] = None, color=PANEL_BORDER):
        pygame.draw.rect(self.screen, PANEL_BG,  (x, y, w, h), border_radius=6)
        pygame.draw.rect(self.screen, color, (x, y, w, h), 1, border_radius=6)
        if label:
            lbl = self.font_small.render(label, True, TEXT_DIM)
            self.screen.blit(lbl, (x + 8, y + 4))

    def _text(self, txt, x, y, color=TEXT_MAIN, font=None):
        f = font or self.font_body
        surf = f.render(str(txt), True, color)
        self.screen.blit(surf, (x, y))
        return surf.get_width()

    def _pill(self, x, y, text, color):
        surf = self.font_small.render(text, True, BG)
        w = surf.get_width() + 12
        pygame.draw.rect(self.screen, color, (x, y, w, 16), border_radius=8)
        self.screen.blit(surf, (x + 6, y + 2))
        return w

    def _sparkline(self, data: list[float], x, y, w, h, color=STABLE_C):
        if len(data) < 2:
            return
        pygame.draw.rect(self.screen, (20, 30, 45), (x, y, w, h))
        pts = []
        for i, v in enumerate(data[-w:]):
            px = x + int(i * w / max(len(data[-w:]) - 1, 1))
            py = y + h - int(v * h)
            pts.append((px, py))
        if len(pts) > 1:
            pygame.draw.lines(self.screen, color, False, pts, 1)

    # ─── Section renderers ───────────────────────────────

    def draw_floor(self):
        """Left panel: hospital grid with patient rooms and nurses."""
        x0, y0 = PADDING, 50
        self._text("HOSPITAL FLOOR", x0, y0 - 22, ACCENT, self.font_title)

        state = self.sim.state
        nurse_positions = {n.position: n for n in state.nurses.values()}

        for pid, patient in sorted(state.patients.items()):
            col = patient.room % GRID_W
            row = patient.room // GRID_W
            rx = x0 + col * CELL_W
            ry = y0 + row * (CELL_H + 6)

            col_c = STATUS_COLOR.get(patient.status, TEXT_DIM)
            border_c = CRITICAL_C if patient.status == PatientStatus.CRITICAL else col_c

            self._panel(rx, ry, CELL_W - 4, CELL_H, color=border_c)

            # Patient name
            name_short = patient.name.split()[0][:8]
            self._text(name_short, rx + 6, ry + 5, TEXT_BRIGHT, self.font_small)

            # Status pill
            self._pill(rx + 4, ry + 20, patient.status.value[:6], col_c)

            # Urgency dots
            for u in range(patient.urgency.value):
                dot_c = CRITICAL_C if patient.urgency == UrgencyLevel.CRITICAL else RECOVER_C
                pygame.draw.circle(self.screen, dot_c,
                                   (rx + CELL_W - 14 + u * 6, ry + 8), 3)

            # Vitals compact
            v = patient.vitals
            o2_c = CRITICAL_C if v.oxygen_saturation < 90 else STABLE_C
            self._text(f"♥{v.heart_rate:.0f}", rx + 4, ry + 40, TEXT_DIM, self.font_small)
            self._text(f"O₂{v.oxygen_saturation:.0f}%", rx + 4, ry + 53, o2_c, self.font_small)
            self._text(f"BP{v.blood_pressure:.0f}", rx + 52, ry + 40, TEXT_DIM, self.font_small)
            self._text(f"{v.temperature:.1f}°C", rx + 52, ry + 53, TEXT_DIM, self.font_small)

            # Nurse badge if present
            if patient.assigned_nurse is not None:
                nurse = state.nurses.get(patient.assigned_nurse)
                if nurse and nurse.busy_until > state.tick:
                    self._text("👩‍⚕", rx + CELL_W - 22, ry + CELL_H - 20, NURSE_C, self.font_small)

            # Sparkline update
            if pid not in self.sparklines:
                self.sparklines[pid] = []
            self.sparklines[pid].append(max(0, min(1, (v.oxygen_saturation - 70) / 30)))
            if len(self.sparklines[pid]) > self.MAX_SPARK:
                self.sparklines[pid].pop(0)

        # Nurse movement dots on a mini-map
        mini_y = y0 + GRID_H * (CELL_H + 6) + 16
        self._text("NURSE POSITIONS", x0, mini_y, TEXT_DIM, self.font_small)
        mini_cell = 20
        for nid, nurse in state.nurses.items():
            nx_ = x0 + nurse.position[0] * mini_cell
            ny_ = mini_y + 14 + nurse.position[1] * mini_cell
            pygame.draw.circle(self.screen, NURSE_C, (nx_ + 8, ny_ + 8), 7)
            self._text(str(nid), nx_ + 4, ny_ + 2, BG, self.font_small)

    def draw_agents(self):
        """Center panel: one card per agent showing type, action, details."""
        x0 = GRID_AREA_W + PADDING
        y0 = 28
        card_h = (H - y0 - PADDING) // 5
        card_w = AGENT_AREA_W - PADDING * 2

        agents = [
            self.sim.alarm_agent,
            self.sim.monitor_agent,
            self.sim.scheduler_agent,
            self.sim.surgery_agent,
            self.sim.diagnostic_agent,
        ]

        self._text("AGENT STATUS", x0, y0 - 22, ACCENT, self.font_title)

        for i, agent in enumerate(agents):
            ay = y0 + i * (card_h + 4)
            ac = AGENT_COLORS.get(agent.agent_type, ACCENT)
            self._panel(x0, ay, card_w, card_h - 2, color=ac)

            # Header bar
            pygame.draw.rect(self.screen, ac, (x0, ay, card_w, 20), border_radius=5)
            self._text(agent.name.upper(), x0 + 8, ay + 2, BG, self.font_body)
            self._pill(x0 + card_w - 130, ay + 2, agent.agent_type, (30, 30, 30))

            # Last action
            self._text(agent.last_action[:62], x0 + 8, ay + 26, TEXT_MAIN, self.font_small)

            # Agent-specific details
            detail_y = ay + 42
            if hasattr(agent, "alerts_fired"):
                for line in agent.alerts_fired[:2]:
                    self._text(line[:65], x0 + 8, detail_y, ALERT_C, self.font_small)
                    detail_y += 13
            if hasattr(agent, "trend_alerts"):
                for line in agent.trend_alerts[:2]:
                    self._text(line[:65], x0 + 8, detail_y, RECOVER_C, self.font_small)
                    detail_y += 13
            if hasattr(agent, "vitals_summary"):
                for line in agent.vitals_summary[:3]:
                    self._text(line[:65], x0 + 8, detail_y, TEXT_DIM, self.font_small)
                    detail_y += 13
            if hasattr(agent, "assignments"):
                for line in agent.assignments[:2]:
                    self._text(f"  ▸ {line[:60]}", x0 + 8, detail_y, STABLE_C, self.font_small)
                    detail_y += 13
            if hasattr(agent, "scheduled"):
                for line in agent.scheduled[:2]:
                    self._text(f"  ✦ {line[:60]}", x0 + 8, detail_y, SURGERY_C, self.font_small)
                    detail_y += 13
            if hasattr(agent, "recent_diagnoses"):
                for line in agent.recent_diagnoses[:2]:
                    risk_c = CRITICAL_C if "HIGH" in line else (RECOVER_C if "MOD" in line else STABLE_C)
                    self._text(f"  ◉ {line[:60]}", x0 + 8, detail_y, risk_c, self.font_small)
                    detail_y += 13

            # Learning agent weight bar
            if hasattr(agent, "weights"):
                bx = x0 + 8
                by = ay + card_h - 22
                self._text("Weights:", bx, by, TEXT_DIM, self.font_small)
                bx += 55
                for k, wv in agent.weights.items():
                    bar_w = int(wv * 80)
                    pygame.draw.rect(self.screen, (60, 60, 90), (bx, by, 80, 10))
                    pygame.draw.rect(self.screen, AGENT_COLORS["Learning"], (bx, by, bar_w, 10))
                    bx += 90

    def draw_alerts(self):
        """Right panel: scrolling alert log + sparklines."""
        x0 = GRID_AREA_W + AGENT_AREA_W + PADDING
        y0 = 28
        aw = ALERT_AREA_W - PADDING * 2

        self._text("ALERT LOG", x0, y0 - 22, ACCENT, self.font_title)

        # Tick + OR status
        state = self.sim.state
        tick_str = f"TICK {state.tick:.0f}  |  ORs FREE: {state.available_or}/3"
        tick_c = STABLE_C if state.available_or > 0 else CRITICAL_C
        self._text(tick_str, x0, y0, tick_c, self.font_small)

        pause_lbl = "[ PAUSED ]" if self.sim.paused else "[ RUNNING ]"
        self._text(pause_lbl, x0 + aw - 80, y0, RECOVER_C if self.sim.paused else STABLE_C, self.font_small)

        # Alerts (most recent first)
        ay = y0 + 20
        alerts = list(reversed(state.alerts[-28:]))
        for tick_, msg in alerts:
            col = ALERT_C if "🚨" in msg or "ALARM" in msg else (
                SURGERY_C if "SURGERY" in msg or "🔪" in msg else (
                STABLE_C if "✅" in msg else TEXT_DIM))
            self._text(f"t{tick_:.0f} {msg[:45]}", x0, ay, col, self.font_small)
            ay += 14
            if ay > H - 220:
                break

        # Sparklines for first 4 patients
        spark_y = H - 200
        self._text("O₂ SPARKLINES (patients)", x0, spark_y - 16, TEXT_DIM, self.font_small)
        for pid in sorted(self.sparklines.keys())[:4]:
            patient = state.patients.get(pid)
            if not patient:
                continue
            data = self.sparklines[pid]
            sp_c = CRITICAL_C if patient.status == PatientStatus.CRITICAL else STABLE_C
            self._text(patient.name.split()[0][:6], x0, spark_y, sp_c, self.font_small)
            self._sparkline(data, x0 + 48, spark_y, aw - 48, 18, sp_c)
            spark_y += 24

    def draw_controls(self):
        """Bottom bar with keyboard shortcuts."""
        by = H - 28
        controls = [
            ("SPACE", "Pause/Resume"),
            ("C", "Add Critical Patient"),
            ("↑↓", "Speed"),
            ("ESC", "Quit"),
        ]
        cx = PADDING
        for key, desc in controls:
            w = self._pill(cx, by, key, ACCENT)
            cx += w + 4
            cx += self._text(desc, cx, by + 1, TEXT_DIM, self.font_small) + 20

    def draw_hud(self):
        """Global stats bar at top."""
        state = self.sim.state
        stable   = sum(1 for p in state.patients.values() if p.status == PatientStatus.STABLE)
        critical = sum(1 for p in state.patients.values() if p.status == PatientStatus.CRITICAL)
        surgery  = sum(1 for p in state.patients.values() if p.status == PatientStatus.IN_SURGERY)
        recover  = sum(1 for p in state.patients.values() if p.status == PatientStatus.RECOVERING)

        pygame.draw.rect(self.screen, PANEL_BG, (0, 0, W, 28))
        self._text("AUTONOMOUS HOSPITAL — MAS", PADDING, 6, ACCENT, self.font_title)
        stats = [
            (f"Stable:{stable}", STABLE_C),
            (f"Critical:{critical}", CRITICAL_C),
            (f"Surgery:{surgery}", SURGERY_C),
            (f"Recover:{recover}", RECOVER_C),
        ]
        sx = 340
        for lbl, col in stats:
            sx += self._text(lbl, sx, 6, col, self.font_body) + 20

        fps = self.clock.get_fps()
        self._text(f"FPS:{fps:.0f}  Speed:{self.sim.speed:.1f}x", W - 160, 6, TEXT_DIM, self.font_small)

    def render(self):
        self.screen.fill(BG)
        self.draw_hud()
        self.draw_floor()
        self.draw_agents()
        self.draw_alerts()
        self.draw_controls()
        pygame.display.flip()

    def handle_events(self) -> bool:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if event.key == pygame.K_SPACE:
                    self.sim.toggle_pause()
                if event.key == pygame.K_c:
                    self.sim.add_critical_patient()
                if event.key == pygame.K_UP:
                    self.sim.speed = min(10.0, self.sim.speed + 0.5)
                if event.key == pygame.K_DOWN:
                    self.sim.speed = max(0.5, self.sim.speed - 0.5)
        return True

    def run(self):
        """Main loop."""
        tick_accumulator = 0.0
        running = True
        while running:
            dt = self.clock.tick(60) / 1000.0   # seconds since last frame
            running = self.handle_events()
            tick_accumulator += dt * self.sim.speed
            while tick_accumulator >= 1.0:
                self.sim.tick()
                tick_accumulator -= 1.0
            self.render()
        pygame.quit()