"""Tkinter desktop version of Crane Operator."""

from __future__ import annotations

import math
import random
import time
import tkinter as tk
from dataclasses import dataclass


WIDTH = 1200
HEIGHT = 720
MAST_X = 600
MIN_RADIUS = 50
MAX_RADIUS = 150
LOAD_CHART = ((50, 20_000), (75, 13_000), (100, 9_000), (125, 7_000), (150, 5_500))

PALETTE = {
    "background": "#79bce5",
    "navy": "#24364f",
    "dark": "#17243b",
    "gold": "#d9a441",
    "pale": "#fff4c7",
    "yellow": "#ffd56a",
    "cyan": "#9ecfdc",
    "red": "#d85d42",
    "green": "#65a85a",
}

LOAD_TEMPLATES = {
    "green": ("Green", 18_000, 72, 72, "#65a85a", (50, 55)),
    "blue": ("Blue", 14_000, 72, 72, "#4d82c7", (55, 65)),
    "yellow": ("Yellow", 12_000, 72, 72, "#e6c84d", (70, 75)),
    "red": ("Red", 8_000, 72, 72, "#d85d42", (90, 100)),
    "purple": ("Purple", 5_000, 72, 24, "#8a69c7", (100, 145)),
}

LOAD_TOP_COLORS = {
    "red": "#9e3e32",
    "purple": "#604394",
    "yellow": "#9f862d",
    "blue": "#315b92",
    "green": "#4b803f",
}


@dataclass
class Load:
    id: str
    name: str
    weight: int
    x: float
    y: float
    home_x: float
    home_y: float
    width: int
    height: int
    color: str
    delivered: bool = False


@dataclass
class Target:
    x: float
    y: float
    width: int
    height: int
    load_id: str
    delivered: bool = False


@dataclass
class BonusTruck:
    x: float
    y: float
    speed: float
    width: int = 96
    height: int = 48
    active: bool = True
    delivered: bool = False

    @property
    def id(self) -> str:
        return "bonus"

    @property
    def name(self) -> str:
        return "Bonus"

    @property
    def weight(self) -> int:
        return 5_000


@dataclass
class RoundLayout:
    loads: list[Load]
    targets: list[Target]
    building_height: int
    arm_y: int


@dataclass
class FirstRoundTutorial:
    active: bool = False
    step: str = "move"

    @property
    def prompt(self) -> str:
        return {
            "move": (
                "1/3  Use Left/Right to position the trolley over a staging load. "
                "Use Up/Down to lower the hook, then Space to attach. Check the "
                "load chart; the warning starts at 90% capacity."
            ),
            "deliver": (
                "2/3  Load attached. Move over any open target and use Up/Down "
                "to align the load bottom with its top. Press Space to deliver. "
                "Keep the load below capacity."
            ),
            "round": (
                "First delivery complete! Deliver the remaining loads to finish "
                "Round 1. Watch the load chart and capacity warning."
            ),
        }[self.step]

    def begin(self) -> None:
        self.active = True
        self.step = "move"

    def skip(self) -> None:
        self.active = False

    def picked_up(self) -> None:
        if self.active:
            self.step = "deliver"

    def dropped(self) -> None:
        if self.active:
            self.step = "move"

    def delivered(self) -> None:
        if self.active:
            self.step = "round"

    def finish_round(self) -> None:
        self.active = False


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def calculate_capacity(radius: float) -> float:
    """Interpolate crane capacity from the load chart."""
    bounded_radius = clamp(radius, MIN_RADIUS, MAX_RADIUS)
    for (lower_radius, lower_capacity), (upper_radius, upper_capacity) in zip(
        LOAD_CHART, LOAD_CHART[1:]
    ):
        if lower_radius <= bounded_radius <= upper_radius:
            ratio = (bounded_radius - lower_radius) / (upper_radius - lower_radius)
            return lower_capacity + (upper_capacity - lower_capacity) * ratio
    return float(LOAD_CHART[-1][1])


def _targets_for_loads(
    loads: list[Load], building_height: int
) -> list[Target]:
    building_top = HEIGHT - building_height
    rows = [
        row
        for row in range(building_top + 70, HEIGHT - 70, 72)
        if row + 28 <= HEIGHT
    ]
    centers = (760, 780, 820, 840, 900, 960, 1020, 1080)
    candidates: dict[str, list[tuple[int, int]]] = {}
    for load in loads:
        positions = [
            (center - 36, row)
            for center in centers
            for row in rows
            if calculate_capacity(abs(center - MAST_X) / 3.2) >= load.weight
        ]
        random.shuffle(positions)
        candidates[load.id] = positions

    ordered_loads = sorted(loads, key=lambda load: len(candidates[load.id]))
    assigned: dict[str, tuple[int, int]] = {}
    occupied: list[tuple[int, int]] = []

    def place(index: int) -> bool:
        if index == len(ordered_loads):
            return True
        load = ordered_loads[index]
        for x, y in candidates[load.id]:
            overlaps = any(
                not (
                    x + 72 + 20 <= used_x
                    or used_x + 72 + 20 <= x
                    or y + 28 + 16 <= used_y
                    or used_y + 28 + 16 <= y
                )
                for used_x, used_y in occupied
            )
            if overlaps:
                continue
            assigned[load.id] = (x, y)
            occupied.append((x, y))
            if place(index + 1):
                return True
            occupied.pop()
            del assigned[load.id]
        return False

    if not place(0):
        raise RuntimeError("Could not create capacity-feasible target positions.")

    return [
        Target(*assigned[load.id], 72, 28, load.id)
        for load in loads
    ]


def generate_round() -> RoundLayout:
    """Create randomized loads and capacity-feasible target assignments."""
    count = random.randint(3, 5)
    selected_ids = random.sample(tuple(LOAD_TEMPLATES), count)
    loads: list[Load] = []
    for index, load_id in enumerate(selected_ids):
        name, weight, width, height, color, staging_band = LOAD_TEMPLATES[load_id]
        radius = random.uniform(*staging_band)
        home_x = clamp(MAST_X - radius * 3.2 - width / 2, 150, 520)
        stagger = (18, 0, -18)[index % 3]
        home_y = (606 if load_id == "purple" else 558) + stagger
        load = Load(
            id=load_id,
            name=name,
            weight=weight,
            x=home_x,
            y=home_y,
            home_x=home_x,
            home_y=home_y,
            width=width,
            height=height,
            color=color,
        )
        staging_radius = abs(load.x + load.width / 2 - MAST_X) / 3.2
        if calculate_capacity(staging_radius) < load.weight:
            safe_radius = {
                18_000: 55,
                14_000: 65,
                12_000: 75,
                8_000: 100,
                5_000: 145,
            }[weight]
            load.home_x = clamp(
                MAST_X - safe_radius * 3.2 - load.width / 2, 150, 520
            )
            load.x = load.home_x
        loads.append(load)

    building_height, arm_y = random.choice(((288, 222), (360, 150), (432, 88)))
    targets = _targets_for_loads(loads, building_height)
    return RoundLayout(loads, targets, building_height, arm_y)


class CraneOperator:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title("Crane Operator")
        root.configure(bg=PALETTE["dark"])
        root.resizable(False, False)

        self.state = "start"
        self.keys: set[str] = set()
        self.pressed_keys: set[str] = set()
        self.radius_offset = 100.0
        self.hook_height = 50.0
        self.loads: list[Load] = []
        self.targets: list[Target] = []
        self.attached_load: Load | BonusTruck | None = None
        self.bonus_truck: BonusTruck | None = None
        self.round_number = 1
        self.building_height = 372
        self.arm_y = 88
        self.score = 0
        self.consecutive_deliveries = 0
        self.remaining_seconds = 120.0
        self.round_transition = False
        self.round_transition_after_id: str | None = None
        self.tip_started_at: float | None = None
        self.game_over_after_id: str | None = None
        self.tutorial = FirstRoundTutorial()
        self.load_status_text = "READY"
        self.previous_time = 0.0

        self._build_ui()
        self._generate_round()
        self._update_readouts()
        self._show_overlay("start")
        root.bind("<KeyPress>", self._on_key_press)
        root.bind("<KeyRelease>", self._on_key_release)
        root.bind("<FocusOut>", self._on_focus_out)
        self.canvas.focus_set()
        self.previous_time = self._now()
        self.root.after(30, self._tick)

    def _build_ui(self) -> None:
        outer = tk.Frame(self.root, bg=PALETTE["gold"], padx=8, pady=8)
        outer.pack()

        hud = tk.Frame(outer, bg=PALETTE["navy"], height=72)
        hud.pack(fill="x")
        hud.pack_propagate(False)
        self._label(hud, "TIME", "#9ecfdc", 10, "bold").place(
            x=16, y=8, anchor="nw"
        )
        self.timer_label = self._label(
            hud, "02:00", PALETTE["pale"], 22, "bold"
        )
        self.timer_label.place(x=16, y=28, anchor="nw")
        self._label(
            hud, "CRANE OPERATOR", PALETTE["yellow"], 24, "bold"
        ).place(relx=0.5, rely=0.5, anchor="center")
        self._label(hud, "SCORE", "#9ecfdc", 10, "bold").place(
            relx=1.0, x=-110, y=8, anchor="nw"
        )
        self.score_label = self._label(
            hud, "000000", PALETTE["pale"], 22, "bold"
        )
        self.score_label.place(relx=1.0, x=-110, y=28, anchor="nw")
        self.pause_button = tk.Button(
            hud,
            text="PAUSE",
            command=self._toggle_pause,
            state="disabled",
            font=("Courier New", 10, "bold"),
            bg=PALETTE["gold"],
            fg=PALETTE["navy"],
            activebackground=PALETTE["yellow"],
            relief="raised",
            bd=3,
        )
        self.pause_button.place(relx=1.0, x=-16, y=51, anchor="ne")

        stage = tk.Frame(outer, bg=PALETTE["background"])
        stage.pack()
        self._build_sidebar(stage)

        self.scene_frame = tk.Frame(stage, width=WIDTH, height=HEIGHT, bg=PALETTE["background"])
        self.scene_frame.pack(side="left")
        self.scene_frame.pack_propagate(False)
        self.canvas = tk.Canvas(
            self.scene_frame,
            width=WIDTH,
            height=HEIGHT,
            bg=PALETTE["background"],
            highlightthickness=0,
            takefocus=True,
        )
        self.canvas.pack()
        self.overlay = tk.Frame(
            self.scene_frame,
            bg="#17243b",
            highlightbackground=PALETTE["gold"],
            highlightthickness=6,
        )

    def _build_sidebar(self, parent: tk.Frame) -> None:
        panel = tk.Frame(
            parent,
            width=228,
            height=HEIGHT,
            bg=PALETTE["navy"],
            highlightbackground=PALETTE["gold"],
            highlightthickness=0,
            padx=8,
            pady=8,
        )
        panel.pack(side="left", fill="y")
        panel.pack_propagate(False)

        self.round_label = self._label(
            panel, "ROUND 1", PALETTE["yellow"], 12, "bold"
        )
        self.round_label.pack(fill="x", pady=(2, 12))
        self._label(
            panel, "CAPACITY BY RADIUS", PALETTE["yellow"], 10, "bold"
        ).pack(fill="x", pady=(0, 5))
        self.capacity_graph = tk.Canvas(
            panel,
            width=196,
            height=142,
            bg=PALETTE["dark"],
            highlightbackground="#9ecfdc",
            highlightthickness=1,
        )
        self.capacity_graph.pack(fill="x", pady=(0, 10))

        self._label(panel, "POSITION", PALETTE["yellow"], 12, "bold").pack(
            fill="x", pady=(0, 5)
        )
        position = tk.Frame(panel, bg="#9ecfdc", padx=2, pady=2)
        position.pack(fill="x")
        self.readouts: dict[str, tk.Label] = {}
        for row, (key, title) in enumerate(
            (
                ("radius", "RADIUS"),
                ("hook", "HOOK"),
                ("side", "SIDE"),
                ("capacity", "CAPACITY"),
                ("streak", "STREAK"),
            )
        ):
            self._label(
                position, title, "#9ecfdc", 9, "normal", PALETTE["dark"]
            ).grid(row=row, column=0, sticky="w", padx=4, pady=2)
            value = self._label(
                position, "--", "#ffffff", 9, "bold", PALETTE["dark"]
            )
            value.grid(row=row, column=1, sticky="e", padx=4, pady=2)
            self.readouts[key] = value
        position.grid_columnconfigure(0, weight=1)
        position.grid_columnconfigure(1, weight=1)

        self.warning_label = self._label(
            panel, "90% CAPACITY WARNING", PALETTE["pale"], 9, "bold", PALETTE["red"]
        )
        self.warning_label.pack(fill="x", pady=(8, 0))
        self.warning_label.pack_forget()
        self.status_label = self._label(
            panel, "READY", PALETTE["yellow"], 9, "bold", PALETTE["dark"]
        )
        self.status_label.pack(fill="x", ipady=11, pady=(8, 0))

        self.tutorial_frame = tk.Frame(
            panel,
            bg="#31557d",
            highlightbackground=PALETTE["yellow"],
            highlightthickness=2,
            padx=4,
            pady=4,
        )
        self._label(
            self.tutorial_frame, "FIRST ROUND GUIDE", PALETTE["yellow"], 9, "bold"
        ).pack(fill="x", pady=(1, 4))
        self.tutorial_message = tk.Label(
            self.tutorial_frame,
            text="",
            font=("Courier New", 8, "bold"),
            fg=PALETTE["pale"],
            bg="#31557d",
            justify="left",
            wraplength=190,
        )
        self.tutorial_message.pack(fill="x", padx=2, pady=(0, 5))
        self.tutorial_skip_button = tk.Button(
            self.tutorial_frame,
            text="SKIP TUTORIAL",
            command=self._skip_tutorial,
            font=("Courier New", 8, "bold"),
            bg=PALETTE["gold"],
            fg=PALETTE["navy"],
            activebackground=PALETTE["yellow"],
            relief="raised",
            bd=2,
        )
        self.tutorial_skip_button.pack(fill="x")
        self.tutorial_frame.pack_forget()

        self.controls_frame = tk.Frame(panel, bg=PALETTE["navy"])
        self.controls_frame.pack(fill="x", pady=(13, 5))
        self._label(
            self.controls_frame, "CONTROLS", PALETTE["yellow"], 11, "bold"
        ).pack(fill="x", pady=(0, 5))
        for control in ("ARROWS  MOVE", "SPACE  ATTACH / DROP", "P OR ESC  PAUSE"):
            self._label(
                self.controls_frame, control, "#9ecfdc", 8, "bold", PALETTE["dark"]
            ).pack(
                fill="x", ipady=5, pady=2
            )

    @staticmethod
    def _label(
        parent: tk.Misc,
        text: str,
        foreground: str,
        size: int,
        weight: str = "normal",
        background: str | None = None,
    ) -> tk.Label:
        return tk.Label(
            parent,
            text=text,
            font=("Courier New", size, weight),
            fg=foreground,
            bg=background or parent.cget("bg"),
            anchor="center",
        )

    @staticmethod
    def _now() -> float:
        return time.monotonic()

    def _generate_round(self) -> None:
        layout = generate_round()
        self.loads = layout.loads
        self.targets = layout.targets
        self.building_height = layout.building_height
        self.arm_y = layout.arm_y
        self.hook_height = 50.0
        self.attached_load = None
        self.bonus_truck = BonusTruck(
            x=-110,
            y=666,
            speed=random.uniform(55, 85),
        )
        self.load_status_text = f"ROUND {self.round_number} - READY"
        self.round_label.configure(text=f"ROUND {self.round_number}")

    def _show_overlay(self, mode: str) -> None:
        for child in self.overlay.winfo_children():
            child.destroy()
        self.overlay.configure(bg="#17243b")
        self.overlay.place(relx=0, rely=0, relwidth=1, relheight=1)
        if mode == "start":
            title, message, button_text, command = (
                "CRANE OPERATOR",
                "Deliver the loads before time expires.",
                "START GAME",
                self._start_game,
            )
        elif mode == "paused":
            title, message, button_text, command = (
                "PAUSED",
                "Press P or Resume to continue.",
                "RESUME",
                self._toggle_pause,
            )
        else:
            title = "CRANE TIP" if self.remaining_seconds > 0 else "TIME UP"
            message = (
                "The crane tipped under an overload."
                if self.remaining_seconds > 0
                else "The two-minute timer expired."
            )
            button_text, command = "PLAY AGAIN", self._reset_game

        tk.Label(
            self.overlay,
            text=title,
            font=("Courier New", 34, "bold"),
            fg=PALETTE["yellow"],
            bg="#17243b",
        ).pack(pady=(180, 18))
        tk.Label(
            self.overlay,
            text=message,
            font=("Courier New", 14, "bold"),
            fg=PALETTE["pale"],
            bg="#17243b",
        ).pack(pady=8)
        if mode == "over":
            tk.Label(
                self.overlay,
                text=f"FINAL SCORE: {self.score:06d}",
                font=("Courier New", 16, "bold"),
                fg=PALETTE["pale"],
                bg="#17243b",
            ).pack(pady=8)
        button = tk.Button(
            self.overlay,
            text=button_text,
            command=command,
            font=("Courier New", 14, "bold"),
            fg=PALETTE["pale"],
            bg=PALETTE["red"] if mode != "paused" else PALETTE["green"],
            activebackground=PALETTE["green"],
            relief="raised",
            bd=4,
            padx=20,
            pady=10,
        )
        button.pack(pady=18)
        if mode != "paused":
            button.focus_set()

    def _hide_overlay(self) -> None:
        self.overlay.place_forget()
        self.canvas.focus_set()

    def _start_game(self) -> None:
        self.state = "playing"
        self.remaining_seconds = 120.0
        self.tutorial.begin()
        self.pause_button.configure(state="normal", text="PAUSE")
        self._hide_overlay()
        self._sync_tutorial()
        self._update_readouts()
        self.previous_time = self._now()

    def _reset_game(self) -> None:
        self.state = "playing"
        self.radius_offset = 100.0
        self.hook_height = 50.0
        self.attached_load = None
        self.round_number = 1
        self.score = 0
        self.consecutive_deliveries = 0
        self.remaining_seconds = 120.0
        self.round_transition = False
        self.tutorial.begin()
        if self.round_transition_after_id is not None:
            self.root.after_cancel(self.round_transition_after_id)
            self.round_transition_after_id = None
        if self.game_over_after_id is not None:
            self.root.after_cancel(self.game_over_after_id)
            self.game_over_after_id = None
        self.tip_started_at = None
        self.keys.clear()
        self._generate_round()
        self.pause_button.configure(state="normal", text="PAUSE")
        self._hide_overlay()
        self._sync_tutorial()
        self._update_readouts()
        self.previous_time = self._now()

    def _on_key_press(self, event: tk.Event) -> None:
        key = str(event.keysym)
        if self.state == "start":
            if key in ("Return", "space") and key not in self.pressed_keys:
                self.pressed_keys.add(key)
                self._start_game()
            return
        if self.state == "over":
            if key in ("Return", "space") and key not in self.pressed_keys:
                self.pressed_keys.add(key)
                self._reset_game()
            return
        if key.lower() in ("p", "escape"):
            if key not in self.pressed_keys:
                self.pressed_keys.add(key)
                self._toggle_pause()
            return
        if self.state != "playing":
            return
        if key in ("Left", "Right", "Up", "Down"):
            self.keys.add(key)
        elif key == "space" and key not in self.pressed_keys:
            self.pressed_keys.add(key)
            self._handle_load_action()

    def _on_key_release(self, event: tk.Event) -> None:
        key = str(event.keysym)
        self.keys.discard(key)
        self.pressed_keys.discard(key)

    def _on_focus_out(self, _event: tk.Event) -> None:
        self.keys.clear()

    def _toggle_pause(self) -> None:
        if self.state == "playing":
            self.state = "paused"
            self.keys.clear()
            self.pause_button.configure(text="RESUME")
            self._show_overlay("paused")
        elif self.state == "paused":
            self.state = "playing"
            self.pause_button.configure(text="PAUSE")
            self._hide_overlay()
            self.previous_time = self._now()

    def _sync_tutorial(self) -> None:
        if not self.tutorial.active:
            self.tutorial_frame.pack_forget()
            self.controls_frame.pack(fill="x", pady=(13, 5))
            return
        self.controls_frame.pack_forget()
        self.tutorial_message.configure(text=self.tutorial.prompt)
        self.tutorial_frame.pack(fill="x", pady=(8, 0))

    def _skip_tutorial(self) -> None:
        self.tutorial.skip()
        self._sync_tutorial()
        self.canvas.focus_set()

    def _get_geometry(self) -> tuple[float, float, float]:
        radius = clamp(abs(self.radius_offset), MIN_RADIUS, MAX_RADIUS)
        trolley_x = MAST_X + (-radius if self.radius_offset < 0 else radius) * 3.2
        cable_length = (HEIGHT - self.arm_y) * (1 - self.hook_height / 100)
        hook_y = self.arm_y + cable_length
        return trolley_x, trolley_x, hook_y

    def _current_radius(self) -> int:
        return round(abs(self.radius_offset))

    def _safety_status(self) -> tuple[str, float] | None:
        load = self.attached_load
        if load is None:
            return None
        capacity = calculate_capacity(self._current_radius())
        ratio = load.weight / capacity
        if ratio > 1:
            return "tip", ratio
        if ratio >= 0.9:
            return "warning", ratio
        return "safe", ratio

    def _intersects_load(self, load: Load, hook_x: float, hook_y: float) -> bool:
        return (
            load.x + 16 <= hook_x <= load.x + 56
            and load.y - 16 <= hook_y <= load.y
        )

    def _drop_target(self) -> Target | None:
        if self.attached_load is None:
            return None
        hook_x, _, hook_y = self._get_geometry()
        load_bottom = hook_y + 16 + self.attached_load.height
        for target in self.targets:
            horizontal_overlap = (
                hook_x + self.attached_load.width / 2 + 18 >= target.x
                and hook_x - self.attached_load.width / 2 - 18
                <= target.x + target.width
            )
            aligned = abs(load_bottom - target.y) <= 12
            if not target.delivered and horizontal_overlap and aligned:
                return target
        return None

    def _handle_load_action(self) -> None:
        if self.attached_load is not None:
            target = self._drop_target()
            if target is None:
                if isinstance(self.attached_load, BonusTruck):
                    self.attached_load.active = False
                else:
                    self.attached_load.x = self.attached_load.home_x
                    self.attached_load.y = self.attached_load.home_y
                self.attached_load = None
                self.consecutive_deliveries = 0
                self.load_status_text = "INCORRECT DROP"
                self.tutorial.dropped()
                self._sync_tutorial()
                self._update_readouts()
                return

            target.delivered = True
            load = self.attached_load
            if isinstance(load, BonusTruck):
                load.delivered = True
                load.active = False
            else:
                load.delivered = True
            self._award_delivery(load)
            self.tutorial.delivered()
            self._sync_tutorial()
            self.attached_load = None
            if self._round_complete() and not self.round_transition:
                self.round_transition = True
                self.load_status_text = "ROUND COMPLETE"
                self.round_transition_after_id = self.root.after(
                    900, self._finish_round
                )
            return

        hook_x, _, hook_y = self._get_geometry()
        truck = self.bonus_truck
        if (
            truck is not None
            and truck.active
            and not truck.delivered
            and truck.x + 16 <= hook_x <= truck.x + 56
            and truck.y - 16 <= hook_y <= truck.y
        ):
            self.attached_load = truck
        else:
            self.attached_load = next(
                (
                    load
                    for load in self.loads
                    if not load.delivered and self._intersects_load(load, hook_x, hook_y)
                ),
                None,
            )
        if self.attached_load is None:
            self.load_status_text = "NO LOAD UNDER HOOK"
            return
        safety = self._safety_status()
        if safety is not None and safety[0] == "tip":
            self._trigger_tip_over()
        elif safety is not None and safety[0] == "warning":
            self.load_status_text = (
                f"WARNING - {self.attached_load.weight:,} LB AT 90%+"
            )
        else:
            self.load_status_text = (
                f"LOAD ATTACHED - {self.attached_load.weight:,} LB"
            )
        if self.state != "over":
            self.tutorial.picked_up()
            self._sync_tutorial()

    def _award_delivery(self, load: Load | BonusTruck) -> None:
        self.consecutive_deliveries += 1
        weight_points = math.floor(load.weight / 100 + 0.5)
        time_bonus = math.floor(self.remaining_seconds * 10 + 0.5)
        multiplier = 1 + (self.consecutive_deliveries - 1) * 0.25
        points = math.floor((weight_points + time_bonus) * multiplier + 0.5)
        self.score += points
        self.load_status_text = f"DELIVERY SUCCESS +{points}"
        self._update_readouts()

    def _round_complete(self) -> bool:
        return bool(self.loads and self.targets) and (
            all(load.delivered for load in self.loads)
            or all(target.delivered for target in self.targets)
        )

    def _finish_round(self) -> None:
        self.round_transition_after_id = None
        if self.state == "paused":
            self.round_transition_after_id = self.root.after(900, self._finish_round)
            return
        if self.state != "playing":
            return
        self.tutorial.finish_round()
        self._sync_tutorial()
        self.round_number += 1
        self.round_transition = False
        self._generate_round()
        self._update_readouts()

    def _trigger_tip_over(self) -> None:
        if self.state == "over":
            return
        self.state = "over"
        self.keys.clear()
        self.tip_started_at = self._now()
        self.load_status_text = "OVERLOAD - GAME OVER"
        self.pause_button.configure(state="disabled")
        self.overlay.place_forget()
        self.game_over_after_id = self.root.after(900, self._show_tip_game_over)

    def _show_tip_game_over(self) -> None:
        self.game_over_after_id = None
        if self.state == "over" and self.remaining_seconds > 0:
            self._show_overlay("over")

    def _trigger_time_over(self) -> None:
        if self.state == "over":
            return
        self.state = "over"
        self.remaining_seconds = 0
        self.keys.clear()
        self.load_status_text = "TIME UP - GAME OVER"
        self.pause_button.configure(state="disabled")
        self._show_overlay("over")

    def _update_readouts(self) -> None:
        radius = self._current_radius()
        capacity = calculate_capacity(radius)
        multiplier = (
            0
            if self.consecutive_deliveries == 0
            else 1 + (self.consecutive_deliveries - 1) * 0.25
        )
        streak = f"{multiplier:g}x" if multiplier else "0x"
        self.readouts["radius"].configure(text=f"{radius} ft")
        self.readouts["hook"].configure(text=f"{round(self.hook_height)}%")
        self.readouts["side"].configure(
            text="LEFT" if self.radius_offset < 0 else "RIGHT"
        )
        self.readouts["capacity"].configure(text=f"{round(capacity):,} lb")
        self.readouts["streak"].configure(text=streak)
        self.timer_label.configure(text=self._format_timer())
        self.score_label.configure(text=f"{self.score:06d}")
        self.status_label.configure(text=self.load_status_text)
        self._draw_capacity_graph()

        safety = self._safety_status()
        if safety is not None and safety[0] == "warning":
            self.warning_label.pack(fill="x", pady=(8, 0))
        else:
            self.warning_label.pack_forget()

    def _draw_capacity_graph(self) -> None:
        graph = self.capacity_graph
        graph.delete("graph")
        left, right = 42, 190
        top, bottom = 8, 82

        def x_position(radius: float) -> float:
            return left + (radius - MIN_RADIUS) / (MAX_RADIUS - MIN_RADIUS) * (
                right - left
            )

        def y_position(capacity: float) -> float:
            bounded_capacity = clamp(capacity, 0, 20_000)
            return bottom - bounded_capacity / 20_000 * (bottom - top)

        graph.create_text(
            7, top, text="lb", fill=PALETTE["cyan"], anchor="nw",
            font=("Courier New", 7), tags="graph",
        )
        for capacity, label in ((20_000, "20k"), (10_000, "10k"), (0, "0")):
            y = y_position(capacity)
            graph.create_line(
                left, y, right, y, fill="#36506b", tags="graph"
            )
            graph.create_text(
                left - 4,
                y,
                text=label,
                fill=PALETTE["cyan"],
                anchor="e",
                font=("Courier New", 7),
                tags="graph",
            )

        load = self.attached_load
        if load is not None:
            weight_y = y_position(load.weight)
            warning_y = y_position(load.weight / 0.9)
            graph.create_rectangle(
                left,
                min(weight_y, warning_y),
                right,
                max(weight_y, warning_y),
                fill="#715b31",
                stipple="gray50",
                outline="",
                tags=("graph", "warning-zone"),
            )

        for radius in (point[0] for point in LOAD_CHART):
            x = x_position(radius)
            graph.create_line(x, top, x, bottom, fill="#293d55", tags="graph")
            graph.create_text(
                x,
                bottom + 3,
                text=str(radius),
                fill=PALETTE["cyan"],
                anchor="n",
                font=("Courier New", 7),
                tags="graph",
            )

        curve_points = [
            coordinate
            for radius, capacity in LOAD_CHART
            for coordinate in (x_position(radius), y_position(capacity))
        ]
        graph.create_line(
            *curve_points,
            fill=PALETTE["yellow"],
            width=2,
            tags=("graph", "capacity-curve"),
        )
        for radius, capacity in LOAD_CHART:
            x, y = x_position(radius), y_position(capacity)
            graph.create_oval(
                x - 2,
                y - 2,
                x + 2,
                y + 2,
                fill=PALETTE["yellow"],
                outline="",
                tags="graph",
            )

        if load is not None:
            graph.create_line(
                left,
                y_position(load.weight),
                right,
                y_position(load.weight),
                fill=PALETTE["red"],
                dash=(3, 2),
                tags=("graph", "load-weight"),
            )
            graph.create_line(
                left,
                y_position(load.weight / 0.9),
                right,
                y_position(load.weight / 0.9),
                fill=PALETTE["gold"],
                dash=(2, 2),
                tags=("graph", "warning-threshold"),
            )

        radius = self._current_radius()
        current_capacity = calculate_capacity(radius)
        status = self._safety_status()
        marker_color = (
            PALETTE["red"]
            if status is not None and status[0] == "tip"
            else PALETTE["gold"]
            if status is not None and status[0] == "warning"
            else PALETTE["cyan"]
        )
        current_x, current_y = x_position(radius), y_position(current_capacity)
        graph.create_line(
            current_x,
            top,
            current_x,
            bottom,
            fill=marker_color,
            dash=(2, 2),
            tags=("graph", "current-radius"),
        )
        graph.create_oval(
            current_x - 4,
            current_y - 4,
            current_x + 4,
            current_y + 4,
            fill=marker_color,
            outline=PALETTE["pale"],
            tags=("graph", "current-radius"),
        )
        graph.create_text(
            (left + right) / 2,
            98,
            text="Radius (ft)",
            fill=PALETTE["cyan"],
            font=("Courier New", 7),
            tags="graph",
        )
        self._draw_graph_legend(8, 116, PALETTE["yellow"], "CAPACITY")
        self._draw_graph_legend(104, 116, PALETTE["cyan"], "RADIUS")
        self._draw_graph_legend(8, 132, PALETTE["red"], "LOAD")
        self._draw_graph_legend(104, 132, PALETTE["gold"], "90%")

    def _draw_graph_legend(
        self, x: int, y: int, color: str, label: str
    ) -> None:
        self.capacity_graph.create_line(
            x, y, x + 12, y, fill=color, width=2, tags="graph"
        )
        self.capacity_graph.create_text(
            x + 16,
            y,
            text=label,
            fill=PALETTE["pale"],
            anchor="w",
            font=("Courier New", 7, "bold"),
            tags="graph",
        )

    def _format_timer(self) -> str:
        seconds = max(0, math.ceil(self.remaining_seconds))
        return f"{seconds // 60:02d}:{seconds % 60:02d}"

    def _draw_rect(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        color: str,
        outline: str = "",
        tag: str = "scene",
    ) -> None:
        self.canvas.create_rectangle(
            round(x),
            round(y),
            round(x + width),
            round(y + height),
            fill=color,
            outline=outline,
            tags=tag,
        )

    def _draw_text(
        self,
        x: float,
        y: float,
        text: str,
        color: str,
        size: int = 14,
        anchor: str = "nw",
        bold: bool = True,
        tag: str = "scene",
    ) -> None:
        self.canvas.create_text(
            x,
            y,
            text=text,
            fill=color,
            font=("Courier New", size, "bold" if bold else "normal"),
            anchor=anchor,
            tags=tag,
        )

    def _draw_background(self) -> None:
        self._draw_rect(0, 0, WIDTH, HEIGHT, PALETTE["background"])
        self._draw_rect(1040, 58, 72, 72, "#f7dfa0")
        self._draw_rect(1028, 82, 96, 12, "#8fc8dd")
        self._draw_rect(1052, 46, 48, 12, "#8fc8dd")
        self._draw_rect(120, 94, 110, 12, "#d7edf4")
        self._draw_rect(132, 82, 86, 12, "#d7edf4")
        self._draw_rect(0, 630, WIDTH, 90, "#d5a55d")
        self._draw_rect(0, 630, WIDTH, 8, "#9e7d4f")
        for x in range(0, WIDTH, 48):
            self._draw_rect(
                x, 638, 24, 82, "#b58a55" if x % 96 == 0 else "#c29b61"
            )

    def _draw_building(self) -> None:
        building_top = HEIGHT - self.building_height
        self._draw_rect(680, building_top, 460, self.building_height, "#b2b0a1")
        for floor in range(building_top, HEIGHT, 72):
            self._draw_rect(680, floor, 460, 10, "#7d7e77")
            for column in range(698, 1124, 92):
                self._draw_rect(column, floor + 14, 58, 30, "#31557d")
                self._draw_rect(column + 10, floor + 20, 38, 18, "#78a8bd")
        self._draw_rect(680, building_top - 14, 460, 14, "#ddbd70")
        self._draw_rect(668, building_top - 30, 484, 16, "#8a6a44")

    def _draw_targets(self) -> None:
        hook_x, _, hook_y = self._get_geometry()
        for target in self.targets:
            ready = False
            if self.attached_load is not None:
                bottom = hook_y + 16 + self.attached_load.height
                horizontal = (
                    hook_x + self.attached_load.width / 2 + 18 >= target.x
                    and hook_x - self.attached_load.width / 2 - 18
                    <= target.x + target.width
                )
                ready = horizontal and abs(bottom - target.y) <= 12
            color = (
                PALETTE["green"]
                if target.delivered
                else "#65d66d"
                if ready
                else "#f4df84"
            )
            inset = "#8ccc78" if target.delivered else "#a6efa9" if ready else "#fff1ad"
            self._draw_rect(target.x, target.y, target.width, target.height, color)
            self._draw_rect(target.x + 12, target.y + 10, target.width - 24, 10, inset)
            self._draw_rect(target.x - 6, target.y - 6, 12, 6, "#26384a")
            self._draw_rect(
                target.x + target.width - 6, target.y - 6, 12, 6, "#26384a"
            )

    def _draw_load_shape(
        self,
        load: Load | BonusTruck,
        x: float,
        y: float,
        width: int,
        height: int,
        color: str,
        top_color: str,
    ) -> None:
        self._draw_rect(x + 6, y + 6, width, height, "#26384a")
        self._draw_rect(x, y, width, height, color)
        self._draw_rect(x + 8, y + 8, width - 16, 8, "#ffffff")
        self._draw_rect(x + 16, y - 16, 40, 16, top_color)

    def _draw_loads(self) -> None:
        for load in self.loads:
            if load.delivered or load is self.attached_load:
                continue
            self._draw_load_shape(
                load,
                load.x,
                load.y,
                load.width,
                load.height,
                load.color,
                LOAD_TOP_COLORS[load.id],
            )
        truck = self.bonus_truck
        if truck is not None and truck.active and not truck.delivered and truck is not self.attached_load:
            self._draw_rect(truck.x + 8, truck.y + 8, truck.width, truck.height, "#26384a")
            self._draw_rect(truck.x, truck.y, truck.width, truck.height - 12, "#e6c84d")
            self._draw_rect(truck.x + 16, truck.y - 16, 40, 16, PALETTE["pale"])
            self._draw_rect(truck.x + 10, truck.y + 36, 18, 18, "#26384a")
            self._draw_rect(truck.x + truck.width - 28, truck.y + 36, 18, 18, "#26384a")
            self._draw_rect(truck.x + 14, truck.y + 40, 10, 10, PALETTE["cyan"])
            self._draw_rect(
                truck.x + truck.width - 24, truck.y + 40, 10, 10, PALETTE["cyan"]
            )
        if self.attached_load is not None:
            hook_x, _, hook_y = self._get_geometry()
            self._draw_rect(
                hook_x - self.attached_load.width / 2,
                hook_y + 16,
                self.attached_load.width,
                self.attached_load.height,
                getattr(self.attached_load, "color", "#e6c84d"),
            )

    def _draw_crane(self) -> None:
        trolley_x, hook_x, hook_y = self._get_geometry()
        arm_start = clamp(min(MAST_X, trolley_x), MAST_X - MAX_RADIUS * 3.2, MAST_X)
        arm_end = clamp(max(MAST_X, trolley_x), MAST_X, MAST_X + MAX_RADIUS * 3.2)
        tilt = (
            min(22, (self._now() - self.tip_started_at) * 1000 / 18)
            if self.state == "over" and self.tip_started_at is not None
            else 0
        )
        tilt *= -1 if self.radius_offset < 0 else 1
        self._draw_rotated_rect(
            588, self.arm_y - 12, 24, HEIGHT - self.arm_y + 12, "#e6e0b8", tilt
        )
        self._draw_rotated_rect(570, self.arm_y, 60, 14, "#81755a", tilt)
        self._draw_rotated_rect(594, 146, 12, 14, "#b14d3f", tilt)
        self._draw_rotated_rect(
            arm_start, self.arm_y - 9, arm_end - arm_start, 18, "#f3c64f", tilt
        )
        self._draw_rotated_rect(
            arm_start, self.arm_y + 9, arm_end - arm_start, 8, "#9a6f30", tilt
        )
        self._draw_rotated_rect(
            trolley_x - 46, self.arm_y - 10, 92, 20, "#c94f43", tilt
        )
        self._draw_rotated_rect(
            trolley_x - 30, self.arm_y + 10, 60, 12, "#7d3b34", tilt
        )
        self._draw_rotated_rect(
            hook_x - 4,
            self.arm_y + 22,
            8,
            max(0, hook_y - self.arm_y - 22),
            "#27384a",
            tilt,
        )
        self._draw_rotated_rect(
            hook_x - 12, hook_y - 12, 24, 12, PALETTE["yellow"], tilt
        )
        self._draw_rotated_rect(0, HEIGHT - 90, 600, 90, "#4d5e62", tilt)
        self._draw_rotated_rect(0, HEIGHT - 90, 430, 8, "#263840", tilt)

    def _draw_rotated_rect(
        self, x: float, y: float, width: float, height: float, color: str, angle: float
    ) -> None:
        radians = math.radians(angle)
        pivot_x, pivot_y = MAST_X, HEIGHT
        points: list[float] = []
        for point_x, point_y in (
            (x, y),
            (x + width, y),
            (x + width, y + height),
            (x, y + height),
        ):
            offset_x, offset_y = point_x - pivot_x, point_y - pivot_y
            points.extend(
                (
                    pivot_x + offset_x * math.cos(radians) - offset_y * math.sin(radians),
                    pivot_y + offset_x * math.sin(radians) + offset_y * math.cos(radians),
                )
            )
        self.canvas.create_polygon(
            *points, fill=color, outline="", tags="scene"
        )

    def _draw_weights_legend(self) -> None:
        x, y = 16, 12
        self._draw_rect(x, y, 150, 158, "#24364f", PALETTE["gold"])
        self._draw_text(x + 75, y + 8, "LOAD WEIGHTS", PALETTE["yellow"], 10, "n")
        for index, (load_id, (name, weight, *_)) in enumerate(LOAD_TEMPLATES.items()):
            row_y = y + 32 + index * 23
            self._draw_rect(x + 8, row_y, 134, 20, PALETTE["dark"], "#9ecfdc")
            self._draw_rect(x + 13, row_y + 5, 10, 10, LOAD_TEMPLATES[load_id][4])
            self._draw_text(x + 28, row_y + 3, name, PALETTE["pale"], 8)
            self._draw_text(
                x + 137, row_y + 3, f"{weight:,} lb", "#ffffff", 8, "ne"
            )

    def _draw_capacity_warning(self) -> None:
        safety = self._safety_status()
        if safety is None or safety[0] != "warning":
            return
        self._draw_rect(430, 24, 340, 44, PALETTE["red"], PALETTE["pale"])
        self._draw_text(
            600, 46, "90% CAPACITY WARNING", PALETTE["pale"], 18, "center"
        )

    def _draw_tip_over(self) -> None:
        if self.state != "over" or self.tip_started_at is None:
            return
        if self.game_over_after_id is not None:
            self._draw_rect(390, 275, 420, 108, "#5c1010", PALETTE["pale"])
            self._draw_text(600, 292, "CRANE TIP", PALETTE["pale"], 40, "center")
            self._draw_text(600, 346, "OVERLOAD", PALETTE["pale"], 22, "center")

    def _draw_scene(self) -> None:
        self.canvas.delete("scene")
        self._draw_background()
        self._draw_building()
        self._draw_rect(150, 708, 432, 12, "#5f4b38")
        self._draw_targets()
        self._draw_loads()
        self._draw_crane()
        self._draw_text(340, 678, "STAGING", "#26384a", 14, "center")
        self._draw_text(878, 694, "BUILDING", "#26384a", 14, "center")
        self._draw_weights_legend()
        self._draw_capacity_warning()
        self._draw_tip_over()

    def _tick(self) -> None:
        now = self._now()
        delta = min(now - self.previous_time, 0.05)
        self.previous_time = now
        if self.state == "playing":
            self._update_game(delta)
        self._draw_scene()
        self.root.after(30, self._tick)

    def _update_game(self, delta: float) -> None:
        truck = self.bonus_truck
        if truck is not None and truck.active and not truck.delivered:
            truck.x += truck.speed * delta
            if truck.x > WIDTH:
                truck.active = False

        self.remaining_seconds -= delta
        if self.remaining_seconds <= 0:
            self._trigger_time_over()
            return

        old_offset = self.radius_offset
        if "Left" in self.keys:
            self.radius_offset -= 25 * delta
        if "Right" in self.keys:
            self.radius_offset += 25 * delta
        if "Up" in self.keys:
            self.hook_height -= 35 * delta
        if "Down" in self.keys:
            self.hook_height += 35 * delta
        if -MIN_RADIUS < self.radius_offset < MIN_RADIUS and old_offset != 0:
            self.radius_offset = -MIN_RADIUS if old_offset > 0 else MIN_RADIUS
        self.radius_offset = clamp(self.radius_offset, -MAX_RADIUS, MAX_RADIUS)
        self.hook_height = clamp(self.hook_height, 0, 100)

        self._update_readouts()
        if self.attached_load is None:
            return
        safety = self._safety_status()
        if safety is not None and safety[0] == "tip":
            self._trigger_tip_over()
        elif safety is not None and safety[0] == "warning":
            percent = math.floor(safety[1] * 100)
            self.load_status_text = (
                f"WARNING - {self.attached_load.weight:,} LB / "
                f"{round(calculate_capacity(self._current_radius())):,} LB ({percent}%)"
            )
        elif not self.load_status_text.startswith("DELIVERY"):
            self.load_status_text = (
                f"LOAD ATTACHED - {self.attached_load.weight:,} LB"
            )
        self.status_label.configure(text=self.load_status_text)

def main() -> None:
    root = tk.Tk()
    CraneOperator(root)
    root.mainloop()


if __name__ == "__main__":
    main()
