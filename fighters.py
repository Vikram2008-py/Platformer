"""Thanos & Thor fighters: animations, move sets, projectiles, combos, AI, and ultimates."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from pathlib import Path
import pygame
from engine_fx import INFINITY_COLORS, Particle, RingEffect, VFXEngine
from progression import DEFAULT_EQUIPPED, get_cosmetic, get_rank, get_title, has_ability, level_stat_bonus

ASSETS_DIR = Path(__file__).resolve().parent / "assets" / "platformer"
STAGE_LEFT = 72.0
STAGE_RIGHT = 1208.0
FLOOR_Y = 580.0
CHAR_DRAW_SIZE = (122, 122)


@dataclass
class AttackSpec:
    name: str
    damage: float
    windup: float
    active: float
    recovery: float
    reach: float
    height: float
    knockback_x: float
    knockback_y: float
    hitstun: float
    energy_gain: float
    hitstop: float
    shake: float
    color: tuple[int, int, int]
    is_heavy: bool = False
    is_air: bool = False
    cooldown: float = 0.0
    sfx: str = "punch_light"


@dataclass
class Projectile:
    owner_id: int
    kind: str  # "cosmic_blast", "mjolnir"
    x: float
    y: float
    vx: float
    vy: float
    radius: float
    damage: float
    color: tuple[int, int, int]
    life: float
    max_life: float
    returning: bool = False
    rot: float = 0.0
    hit_cooldown: float = 0.0
    trail: list[tuple[float, float]] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.trail is None:
            self.trail = [(self.x, self.y)]


class FighterSprites:
    def __init__(self, char_id: str) -> None:
        def load_scaled(name: str, size: tuple[int, int] = CHAR_DRAW_SIZE) -> pygame.Surface:
            img = pygame.image.load(str(ASSETS_DIR / name)).convert_alpha()
            return pygame.transform.scale(img, size)

        if char_id == "thanos":
            self.idle_r = load_scaled("character.png")
            self.walk_r = [load_scaled(f"walk_{i}.png") for i in range(4)]
            self.jump_r = load_scaled("jump.png", (128, 128))
            self.fall_r = load_scaled("fall.png", (130, 130))
            self.mjolnir = None
            self.portrait = pygame.image.load(str(ASSETS_DIR / "portrait_thanos.png")).convert_alpha()
        else:
            self.idle_r = load_scaled("thor_idle.png")
            self.walk_r = [load_scaled(f"thor_walk_{i}.png") for i in range(4)]
            self.jump_r = load_scaled("thor_jump.png")
            self.fall_r = load_scaled("thor_fall.png")
            self.mjolnir = pygame.transform.scale(
                pygame.image.load(str(ASSETS_DIR / "mjolnir.png")).convert_alpha(),
                (52, 52),
            )
            self.portrait = pygame.image.load(str(ASSETS_DIR / "portrait_thor.png")).convert_alpha()

        self.idle_l = pygame.transform.flip(self.idle_r, True, False)
        self.walk_l = [pygame.transform.flip(s, True, False) for s in self.walk_r]
        self.jump_l = pygame.transform.flip(self.jump_r, True, False)
        self.fall_l = pygame.transform.flip(self.fall_r, True, False)
        self.ghost_tint_r = self._tint(self.jump_r, (206, 82, 255) if char_id == "thanos" else (96, 224, 255))
        self.ghost_tint_l = pygame.transform.flip(self.ghost_tint_r, True, False)

    @staticmethod
    def _tint(surf: pygame.Surface, color: tuple[int, int, int]) -> pygame.Surface:
        t = surf.copy()
        m = pygame.Surface(t.get_size(), pygame.SRCALPHA)
        m.fill((*color, 255))
        t.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        return t


def get_move_table(char_id: str) -> dict[str, AttackSpec]:
    if char_id == "thanos":
        return {
            "light1": AttackSpec("GAUNTLET JAB", 44, 0.06, 0.09, 0.14, 96, 78, 3.8, -1.2, 0.28, 8, 0.03, 3.5, (217, 70, 239), sfx="punch_light"),
            "light2": AttackSpec("TITAN CROSS", 52, 0.07, 0.10, 0.16, 108, 82, 5.2, -1.8, 0.32, 9, 0.04, 5.0, (238, 128, 255), sfx="punch_light"),
            "light3": AttackSpec("INFINITY UPPER", 72, 0.09, 0.12, 0.22, 114, 108, 7.6, -7.8, 0.44, 12, 0.065, 8.5, (253, 224, 71), is_heavy=True, sfx="punch_heavy"),
            "heavy": AttackSpec("GROUND SMASH", 108, 0.18, 0.14, 0.30, 148, 96, 10.5, -8.5, 0.52, 15, 0.09, 13.0, (186, 62, 248), is_heavy=True, cooldown=0.9, sfx="ground_slam"),
            "air": AttackSpec("COSMIC DIVE", 82, 0.06, 0.18, 0.18, 110, 92, 8.0, -4.2, 0.38, 11, 0.06, 9.0, (217, 70, 239), is_air=True, sfx="punch_heavy"),
            "grapple": AttackSpec("TITAN THROW", 118, 0.10, 0.16, 0.30, 118, 90, 15.5, -9.8, 0.65, 16, 0.095, 13.0, (249, 115, 22), is_heavy=True, cooldown=2.2, sfx="grapple"),
        }
    return {
        "light1": AttackSpec("MJÖLNIR JAB", 40, 0.05, 0.09, 0.12, 102, 76, 3.6, -1.0, 0.26, 8, 0.03, 3.5, (96, 224, 255), sfx="hammer_hit"),
        "light2": AttackSpec("STORM SLASH", 48, 0.06, 0.10, 0.14, 118, 86, 4.8, -1.8, 0.30, 9, 0.04, 5.2, (148, 238, 255), sfx="hammer_hit"),
        "light3": AttackSpec("ASGARD SPIN", 68, 0.08, 0.14, 0.20, 128, 106, 8.0, -7.2, 0.42, 12, 0.06, 8.0, (190, 248, 255), is_heavy=True, sfx="lightning"),
        "heavy": AttackSpec("THUNDER SLAM", 100, 0.15, 0.14, 0.27, 154, 102, 9.8, -8.8, 0.50, 15, 0.085, 12.5, (86, 212, 255), is_heavy=True, cooldown=0.85, sfx="ground_slam"),
        "air": AttackSpec("VALKYRIE DROP", 78, 0.05, 0.18, 0.16, 116, 98, 7.6, -4.5, 0.36, 11, 0.06, 9.0, (112, 232, 255), is_air=True, sfx="hammer_hit"),
        "spin": AttackSpec("WHIRLWIND HAMMER", 88, 0.08, 0.28, 0.24, 132, 108, 9.0, -6.5, 0.44, 14, 0.07, 9.5, (130, 242, 255), is_heavy=True, cooldown=2.0, sfx="lightning"),
    }


class Fighter:
    """Complete fighting-game character controller for Thanos and Thor."""

    def __init__(
        self,
        player_id: int,
        char_id: str,
        x: float,
        facing: int,
        is_ai: bool = False,
        level: int = 1,
        unlock_all: bool = False,
        equipped: dict[str, str] | None = None,
    ) -> None:
        self.player_id = player_id
        self.char_id = char_id
        self.display_name = "THANOS" if char_id == "thanos" else "THOR"
        self.is_ai = is_ai
        self.level = 30 if unlock_all else max(1, min(30, int(level)))
        self.unlock_all = unlock_all
        self.rank = get_rank(self.level)
        self.title = get_title(char_id, self.level)
        self.equipped: dict[str, str] = dict(DEFAULT_EQUIPPED.get(char_id, {}))
        if equipped:
            self.equipped.update(equipped)
        fx_cat = "lightning" if char_id == "thor" else "cosmic"
        fx_item = get_cosmetic(char_id, self.equipped.get(fx_cat, ""))
        self.fx_primary: tuple[int, int, int] = fx_item.primary if fx_item else ((96, 224, 255) if char_id == "thor" else (206, 82, 255))
        self.fx_secondary: tuple[int, int, int] = fx_item.secondary if fx_item else ((242, 252, 255) if char_id == "thor" else (255, 224, 140))
        self.accent_color = self.fx_primary
        self.sprites = FighterSprites(char_id)
        self.moves = get_move_table(char_id)

        # Fair competitive base stats + optional progression scaling
        base_hp = 1200.0 if char_id == "thanos" else 1100.0
        hp_bonus, dmg_mult, energy_mult = level_stat_bonus(self.level)
        self.max_hp = base_hp + hp_bonus
        self.dmg_mult = dmg_mult
        self.energy_mult = energy_mult
        self.base_run_speed = 6.2 if char_id == "thanos" else 7.4
        self.run_speed = self.base_run_speed
        self.jump_vel = -13.6 if char_id == "thanos" else -14.8
        self.gravity = 0.62

        # Match stats (feed real XP, achievement & challenge tracking!)
        self.total_damage_dealt = 0.0
        self.damage_taken = 0.0
        self.total_hits_landed = 0
        self.highest_combo = 0
        self.perfect_blocks_count = 0
        self.critical_hits_count = 0
        self.ultimates_used_count = 0
        self.lightning_attacks_count = 0
        self.gauntlet_attacks_count = 0
        self.combos_over_5_count = 0
        self.combo_over_5_awarded = False
        self.used_non_hammer = False
        self.used_infinity_ability = False
        self.combo_count = 0
        self.combo_timer = 0.0
        self.level_up_glow = 0.0
        self.victory_time = 0.0

        self.reset(x, facing)

    def unlocked(self, key_id: str) -> bool:
        return self.unlock_all or has_ability(self.char_id, self.level, key_id)

    def reset(self, x: float, facing: int) -> None:
        self.x = x
        self.y = FLOOR_Y
        self.vx = 0.0
        self.vy = 0.0
        self.facing = facing
        self.hp = self.max_hp
        self.display_hp = self.max_hp
        self.damage_flash = 0.0
        self.energy = 25.0
        self.max_energy = 100.0
        self.ult_cooldown = 0.0
        self.special1_cd = 0.0
        self.special2_cd = 0.0
        self.heavy_cd = 0.0
        self.dodge_cd = 0.0

        self.state = "idle"  # idle, walk, jump, fall, dodge, block, attack, hitstun, knockdown, getup, ultimate, victory, defeat
        self.state_timer = 0.0
        self.on_ground = True
        self.jumps_left = 2
        self.blocking = False
        self.block_start_time = 0.0
        self.invuln_timer = 0.0
        self.crouching = False

        self.active_move: AttackSpec | None = None
        self.move_timer = 0.0
        self.move_hit_applied = False
        self.combo_step = 0
        self.combo_window = 0.0
        self.received_combo_hits = 0
        self.received_combo_timer = 0.0

        # Hammer state (Thor)
        self.hammer_out = False
        self.ultimate_phase = 0
        self.ultimate_triggered_hit = False

        # Visual polish
        self.scale_x = 1.0
        self.scale_y = 1.0
        self.tilt = 0.0
        self.walk_time = 0.0
        self.footstep_flag = False
        self.hit_glow = 0.0
        self.glow_eyes = False
        self._breath_timer = 2.0
        self._stone_idx = 0
        self._attack_swing_played = False
        self._ultimate_silence_played = False

        # Stats reset per match
        self.total_damage_dealt = 0.0
        self.damage_taken = 0.0
        self.total_hits_landed = 0
        self.highest_combo = 0
        self.perfect_blocks_count = 0
        self.critical_hits_count = 0
        self.ultimates_used_count = 0
        self.lightning_attacks_count = 0
        self.gauntlet_attacks_count = 0
        self.combos_over_5_count = 0
        self.combo_over_5_awarded = False
        self.used_non_hammer = False
        self.used_infinity_ability = False
        self.combo_count = 0
        self.combo_timer = 0.0
        self.level_up_glow = 0.0
        self.victory_time = 0.0

        # AI timers
        self._ai_timer = 0.0
        self._ai_action = "approach"

    @property
    def hurtbox(self) -> pygame.Rect:
        h = 74 if self.crouching else 108
        return pygame.Rect(int(self.x - 36), int(self.y - h), 72, h)

    def current_attack_hitbox(self) -> pygame.Rect | None:
        if self.state != "attack" or self.active_move is None:
            return None
        m = self.active_move
        if not (m.windup <= self.move_timer <= m.windup + m.active):
            return None
        cx = self.x + self.facing * (m.reach * 0.55)
        cy = self.y - 58
        return pygame.Rect(int(cx - m.reach * 0.5), int(cy - m.height * 0.5), int(m.reach), int(m.height))

    def apply_equipped(self, equipped: dict[str, str]) -> None:
        """Hot-swap equipped cosmetics (e.g. live inside Customize preview)."""
        self.equipped.update(equipped)
        fx_cat = "lightning" if self.char_id == "thor" else "cosmic"
        fx_item = get_cosmetic(self.char_id, self.equipped.get(fx_cat, ""))
        if fx_item is not None:
            self.fx_primary = fx_item.primary
            self.fx_secondary = fx_item.secondary
            self.accent_color = self.fx_primary

    def gain_energy(self, amount: float) -> bool:
        was_ready = self.energy >= self.max_energy and self.ult_cooldown <= 0
        surge = 1.12 if (self.hp < self.max_hp * 0.5 and self.unlocked("god_mode" if self.char_id == "thor" else "infinity_mode")) else 1.0
        self.energy = min(self.max_energy, self.energy + amount * self.energy_mult * surge)
        return (not was_ready) and self.energy >= self.max_energy and self.ult_cooldown <= 0

    def can_act(self) -> bool:
        return self.state in ("idle", "walk", "jump", "fall", "block")

    def start_attack(self, move_key: str, audio=None) -> bool:
        if self.state in ("hitstun", "knockdown", "getup", "ultimate", "defeat", "victory", "dodge"):
            return False
        if self.state == "attack":
            # Allow smooth light combo chaining during recovery
            if move_key == "light" and self.active_move and self.active_move.name in ("GAUNTLET JAB", "TITAN CROSS", "MJÖLNIR JAB", "STORM SLASH"):
                if self.move_timer >= self.active_move.windup + self.active_move.active * 0.7:
                    pass
                else:
                    return False
            else:
                return False

        if move_key == "light":
            if not self.on_ground:
                spec = self.moves["air"]
            else:
                if self.combo_window > 0:
                    self.combo_step = (self.combo_step % 3) + 1
                else:
                    self.combo_step = 1
                spec = self.moves[f"light{self.combo_step}"]
                self.combo_window = 0.52
        elif move_key == "heavy":
            if self.heavy_cd > 0:
                return False
            spec = self.moves["air" if not self.on_ground else "heavy"]
            self.heavy_cd = spec.cooldown if self.on_ground else 0.35
            self.combo_step = 0
        elif move_key in self.moves:
            spec = self.moves[move_key]
            if move_key in ("grapple", "spin"):
                if self.special2_cd > 0:
                    return False
                self.special2_cd = spec.cooldown
        else:
            return False

        self.state = "attack"
        self.active_move = spec
        self.move_timer = 0.0
        self.move_hit_applied = False
        self._attack_swing_played = False
        self.blocking = False
        # Small forward lunge for punchy feel
        if self.on_ground:
            self.vx = self.facing * (5.2 if spec.is_heavy else 3.2)
        else:
            self.vy = min(self.vy, 10.5)
        self.scale_x = 1.18 if spec.is_heavy else 1.10
        self.scale_y = 0.88 if spec.is_heavy else 0.94
        # Mechanical gauntlet prep sound on Thanos heavy windup (synced to start of windup!)
        if audio and self.char_id == "thanos" and spec.is_heavy:
            audio.play_event("thanos/attacks/gauntlet_move", x=self.x, bus="sfx", volume=0.72, priority=2)
        elif audio and self.char_id == "thor" and spec.is_heavy:
            audio.play_event("thor/lightning/charge", x=self.x, bus="sfx", volume=0.45, priority=2)
        return True

    def start_dodge(self, direction: int, vfx: VFXEngine, opponent: Fighter | None = None, camera=None, audio=None) -> bool:
        if not self.can_act() or self.dodge_cd > 0:
            return False
        self.state = "dodge"
        self.state_timer = 0.22
        self.dodge_cd = 0.72
        self.invuln_timer = 0.22
        self.blocking = False
        d = direction if direction != 0 else self.facing
        old_x = self.x
        self.vx = d * 15.0
        self.vy = min(self.vy, 0.0)
        self.scale_x = 1.28
        self.scale_y = 0.76
        vfx.spawn_dust(self.x, self.y, 7, spread=3.5, color=self.fx_primary)
        vfx.spawn_afterimage(self.sprites.ghost_tint_r if d == 1 else self.sprites.ghost_tint_l, (round(self.x), round(self.y)), life=0.22)
        if self.char_id == "thor" and self.unlocked("lightning_dash"):
            # Lv 10 Lightning Dash leaves a crackling damaging trail!
            self.lightning_attacks_count += 1
            trail_end = old_x + d * 120
            vfx.spawn_lightning(old_x, self.y - 52, trail_end, self.y - 52, color=self.fx_primary, core_color=self.fx_secondary, width=6, life=0.26, jitter=18)
            if opponent is not None and camera is not None and opponent.invuln_timer <= 0:
                lo, hi = min(old_x, trail_end), max(old_x, trail_end)
                if lo - 28 <= opponent.x <= hi + 28 and abs(opponent.y - self.y) < 92:
                    self._deal_direct_hit(opponent, 28.0, d * 4.5, -2.5, 0.22, self.fx_primary, vfx, camera, audio, is_heavy=False)
        if audio:
            audio.play_event(f"{self.char_id}/movement/dodge", x=self.x, bus="sfx", volume=0.85, priority=2)
        return True

    def trigger_special1(self, opponent: Fighter, projectiles: list[Projectile], vfx: VFXEngine, audio=None) -> bool:
        """Thanos: Purple Energy Blast | Thor: Mjölnir Throw & Recall."""
        if self.state in ("hitstun", "knockdown", "getup", "ultimate", "defeat", "victory"):
            return False
        if self.char_id == "thor" and self.hammer_out:
            # Recall hammer immediately!
            for pr in projectiles:
                if pr.owner_id == self.player_id and pr.kind == "mjolnir":
                    pr.returning = True
                    pr.hit_cooldown = 0.0
                    vfx.spawn_lightning(pr.x, pr.y, self.x, self.y - 54, width=3, life=0.14)
                    if audio:
                        audio.play_event("thor/attacks/hammer_recall", x=pr.x, bus="sfx", volume=0.85, priority=3)
                        audio.play_event("thor/lightning/zap", x=pr.x, bus="sfx", volume=0.5, priority=2)
            return True
        if self.special1_cd > 0 or self.state == "attack":
            return False
        # Real Lv 5 RPG unlock gate (unlocked automatically in Practice Mode!)
        if self.char_id == "thor" and not self.unlocked("hammer_throw"):
            vfx.spawn_callout("HAMMER THROW: LV 5", self.x, self.y - 135, (140, 220, 255), scale=0.85)
            return False
        if self.char_id == "thanos" and not self.unlocked("purple_blast"):
            vfx.spawn_callout("ENERGY BLAST: LV 5", self.x, self.y - 135, (226, 130, 255), scale=0.85)
            return False

        self.special1_cd = 1.35 if self.char_id == "thanos" else 1.15
        self.state = "attack"
        self.active_move = AttackSpec("BLAST" if self.char_id == "thanos" else "THROW", 0, 0.08, 0.06, 0.22, 0, 0, 0, 0, 0, 0, 0, 0, self.accent_color)
        self.move_timer = 0.0
        self.move_hit_applied = True
        self.vx *= 0.25

        if self.char_id == "thanos":
            self.gauntlet_attacks_count += 1
            self.used_infinity_ability = True
            bx = self.x + self.facing * 52
            by = self.y - 62
            projectiles.append(
                Projectile(
                    owner_id=self.player_id,
                    kind="cosmic_blast",
                    x=bx,
                    y=by,
                    vx=self.facing * 16.5,
                    vy=0.0,
                    radius=22.0,
                    damage=88.0,
                    color=self.fx_primary,
                    life=1.8,
                    max_life=1.8,
                )
            )
            vfx.spawn_hit_sparks(bx, by, self.fx_secondary, count=14, speed=6.5)
            vfx.rings.append(RingEffect(bx, by, 42, 0.22, self.fx_primary, flatten=0.9))
            if audio:
                stone_names = ("power", "space", "reality", "soul", "time", "mind")
                stone = stone_names[self._stone_idx % 6]
                self._stone_idx += 1
                audio.play_layers([
                    (f"thanos/infinity_stones/{stone}", 0.65, 0.0, "sfx", 3),
                    ("thanos/attacks/energy_blast", 0.92, 0.02, "sfx", 4),
                    ("thanos/attacks/gauntlet_move", 0.55, 0.0, "sfx", 2),
                ], x=bx)
        else:
            self.hammer_out = True
            bx = self.x + self.facing * 44
            by = self.y - 58
            projectiles.append(
                Projectile(
                    owner_id=self.player_id,
                    kind="mjolnir",
                    x=bx,
                    y=by,
                    vx=self.facing * 18.0,
                    vy=0.0,
                    radius=26.0,
                    damage=80.0,
                    color=self.fx_primary,
                    life=2.4,
                    max_life=2.4,
                )
            )
            vfx.spawn_hit_sparks(bx, by, self.fx_secondary, count=10, speed=6.0)
            if audio:
                audio.play_layers([
                    ("thor/attacks/hammer_throw", 0.95, 0.0, "sfx", 4),
                    ("thor/lightning/zap", 0.58, 0.06, "sfx", 2),
                ], x=bx)
        self.gain_energy(6.0)
        return True

    def trigger_special2(self, opponent: Fighter, battlefield, vfx: VFXEngine, camera, audio=None) -> bool:
        """Thanos: Grapple/Throw (close) or Space Teleport (far) | Thor: Sky Lightning Strike (far) or Spinning Hammer (close)."""
        if self.state in ("hitstun", "knockdown", "getup", "ultimate", "defeat", "victory", "attack"):
            return False
        if self.special2_cd > 0:
            return False
        dist = abs(opponent.x - self.x)
        if self.char_id == "thanos":
            if dist < 135:
                return self.start_attack("grapple", audio)
            if not self.unlocked("teleport"):
                vfx.spawn_callout("TELEPORT: LV 10", self.x, self.y - 135, (226, 130, 255), scale=0.85)
                return False
            # Space Stone Teleport behind opponent!
            self.used_infinity_ability = True
            self.gauntlet_attacks_count += 1
            self.special2_cd = 2.1
            vfx.spawn_explosion(self.x, self.y - 52, self.fx_primary, radius=64, rock_count=0)
            vfx.spawn_afterimage(self.sprites.ghost_tint_r if self.facing == 1 else self.sprites.ghost_tint_l, (round(self.x), round(self.y)), life=0.28)
            side = -1 if opponent.x > 640 else 1
            self.x = max(STAGE_LEFT, min(STAGE_RIGHT, opponent.x + side * 112))
            self.y = min(self.y, FLOOR_Y)
            self.facing = 1 if opponent.x > self.x else -1
            self.invuln_timer = 0.22
            vfx.spawn_explosion(self.x, self.y - 52, (56, 189, 248), radius=58, rock_count=0)
            self.gain_energy(7.0)
            if audio:
                audio.play_layers([
                    ("thanos/infinity_stones/space", 0.85, 0.0, "sfx", 4),
                    ("thanos/movement/dodge", 0.9, 0.02, "sfx", 3),
                ], x=self.x)
            return True
        else:
            if dist < 140:
                return self.start_attack("spin", audio)
            if not self.unlocked("storm_explosion"):
                vfx.spawn_callout("STORM STRIKE: LV 15", self.x, self.y - 135, (140, 220, 255), scale=0.85)
                return False
            # Call lightning straight down from the heavens onto the opponent!
            self.lightning_attacks_count += 1
            self.used_non_hammer = True
            self.special2_cd = 2.2
            tx = opponent.x
            vfx.spawn_lightning(tx + random.uniform(-20, 20), 0, tx, FLOOR_Y, color=self.fx_primary, core_color=self.fx_secondary, width=10, life=0.35, jitter=34)
            vfx.spawn_lightning(tx + random.uniform(-40, 40), 0, tx + 18, FLOOR_Y, color=self.fx_secondary, core_color=(255, 255, 255), width=5, life=0.28, jitter=42)
            vfx.spawn_explosion(tx, FLOOR_Y - 12, self.fx_primary, radius=96, rock_count=7)
            vfx.spawn_crack(tx, FLOOR_Y, span=100, color=self.fx_primary)
            battlefield.set_mood((22, 48, 92), 110.0, storm=0.75)
            battlefield.jolt_rocks(12.0)
            battlefield.damage_props_in_radius(tx, FLOOR_Y - 30, 120, 45, vfx, audio)
            camera.add_shake(12.0, 0.25)
            if audio:
                audio.play_layers([
                    ("thor/lightning/zap", 0.9, 0.0, "sfx", 4),
                    ("thor/lightning/thunder", 0.95, 0.03, "sfx", 4),
                    ("explosions/ground_crack", 0.72, 0.04, "sfx", 3),
                    ("impacts/debris", 0.55, 0.2, "sfx", 2),
                ], x=tx)
            # Check hit on opponent
            if abs(opponent.x - tx) < 104 and opponent.invuln_timer <= 0:
                self._deal_direct_hit(opponent, 92.0, (1 if opponent.x >= self.x else -1) * 7.5, -9.5, 0.48, self.fx_primary, vfx, camera, audio, is_heavy=True)
            self.gain_energy(8.0)
            return True

    def start_ultimate(self, audio=None, battlefield=None, camera=None) -> bool:
        if self.energy < self.max_energy or self.ult_cooldown > 0:
            return False
        if self.state in ("hitstun", "knockdown", "getup", "ultimate", "defeat", "victory"):
            return False
        self.energy = 0.0
        self.ult_cooldown = 8.0
        self.state = "ultimate"
        self.state_timer = 2.05
        self.ultimate_phase = 0
        self.ultimate_triggered_hit = False
        self._ultimate_silence_played = False
        self.ultimates_used_count += 1
        if self.char_id == "thor":
            self.lightning_attacks_count += 1
            self.used_non_hammer = True
        else:
            self.gauntlet_attacks_count += 1
            self.used_infinity_ability = True
        self.invuln_timer = 2.2
        self.blocking = False
        self.glow_eyes = True
        self.vx = 0.0
        self.vy = 0.0
        if audio:
            audio.play_music("ultimate", fade_ms=250)
            if self.char_id == "thanos":
                audio.play_event("thanos/ultimate/build", x=self.x, bus="sfx", volume=0.95, priority=5)
                for idx, st in enumerate(("power", "space", "reality", "soul", "time", "mind")):
                    audio.schedule_layer(0.08 + idx * 0.11, f"thanos/infinity_stones/{st}", x=self.x, bus="sfx", volume=0.55, priority=4)
            else:
                audio.play_event("thor/ultimate/build", x=self.x, bus="sfx", volume=0.95, priority=5)
                audio.schedule_layer(0.18, "thor/lightning/charge", x=self.x, bus="sfx", volume=0.8, priority=4)
        if camera:
            camera.focus_point(self.x, self.y - 64, zoom=1.42, duration=1.1)
        if battlefield:
            if self.char_id == "thanos":
                battlefield.set_mood((22, 6, 38), 165.0, storm=0.35)
            else:
                battlefield.set_mood((10, 26, 58), 155.0, storm=1.0)
        return True

    def _deal_direct_hit(
        self,
        target: Fighter,
        raw_damage: float,
        kb_x: float,
        kb_y: float,
        hitstun: float,
        color: tuple[int, int, int],
        vfx: VFXEngine,
        camera,
        audio=None,
        is_heavy: bool = False,
        is_ultimate: bool = False,
    ) -> None:
        if target.invuln_timer > 0 and not is_ultimate:
            return
        if target.state == "defeat":
            return

        # Block / Perfect Block check (ultimates break guard for partial damage)
        if target.blocking and not is_ultimate:
            elapsed_block = target.block_start_time
            is_perfect = elapsed_block <= 0.18
            if is_perfect:
                target.perfect_blocks_count += 1
                vfx.spawn_callout("PERFECT BLOCK!", target.x, target.y - 135, (255, 232, 92), scale=1.12)
                vfx.spawn_hit_sparks((self.x + target.x) * 0.5, target.y - 62, (255, 238, 120), count=18, speed=9.0)
                vfx.flash((255, 238, 140), 95.0)
                target.gain_energy(18.0)
                self.state = "hitstun"
                self.state_timer = 0.42
                self.vx = -self.facing * 5.0
                camera.trigger_hitstop(0.08)
                camera.add_shake(7.0, 0.16)
                if audio:
                    audio.play_event("impacts/block_perfect", x=target.x, bus="sfx", volume=0.98, priority=5)
                return
            chip_ratio = 0.10 if (target.char_id == "thanos" and target.unlocked("energy_shield")) else 0.22
            chip = raw_damage * chip_ratio
            target.hp = max(0.0, target.hp - chip)
            target.damage_taken += chip
            target.vx = (1 if target.x >= self.x else -1) * abs(kb_x) * 0.35
            target.gain_energy(5.0)
            vfx.spawn_hit_sparks(target.x - target.facing * 24, target.y - 62, color, count=8, speed=4.5)
            vfx.spawn_callout("SHIELD ABSORB" if (target.char_id == "thanos" and target.unlocked("energy_shield")) else "BLOCKED", target.x, target.y - 128, (186, 212, 255), scale=0.82)
            if audio:
                audio.play_event("impacts/block_normal", x=target.x, bus="sfx", volume=0.85, priority=3)
            return

        # Combo scaling prevents infinite exploits + balanced fair progression tuning
        target.received_combo_hits += 1
        target.received_combo_timer = 1.1
        scale = max(0.45, 1.0 - max(0, target.received_combo_hits - 2) * 0.11)
        crit_bonus = 0.04 if self.unlocked("infinity_domination" if self.char_id == "thanos" else "supreme_thunder") else 0.0
        crit = (not is_ultimate) and (random.random() < ((0.18 if target.state == "attack" else 0.11) + crit_bonus))
        if crit:
            self.critical_hits_count += 1
        counter = target.state == "attack" and not is_ultimate
        ult_bonus = 1.0
        if is_ultimate:
            if self.unlocked("infinity_domination" if self.char_id == "thanos" else "supreme_thunder"):
                ult_bonus = 1.15
            elif self.unlocked("enhanced_ult"):
                ult_bonus = 1.08
        mult = scale * self.dmg_mult * ult_bonus * (1.42 if crit else 1.0) * (1.18 if counter else 1.0)
        final_dmg = round(raw_damage * mult, 1)

        target.hp = max(0.0, target.hp - final_dmg)
        target.damage_taken += final_dmg
        target.damage_flash = 0.28
        target.hit_glow = 0.22
        target.blocking = False
        target.vx = kb_x
        target.vy = kb_y
        if kb_y < -2.0:
            target.on_ground = False

        # Stats & combo counter
        self.total_damage_dealt += final_dmg
        self.total_hits_landed += 1
        self.combo_count += 1
        self.combo_timer = 1.65
        if self.combo_count > self.highest_combo:
            self.highest_combo = self.combo_count
        if self.combo_count >= 6 and not self.combo_over_5_awarded:
            self.combo_over_5_awarded = True
            self.combos_over_5_count += 1

        # Energy gain (both attacker and defender gain a little so comebacks happen!)
        if not is_ultimate:
            if self.gain_energy(10.0 if is_heavy else 6.5):
                vfx.spawn_callout("ULTIMATE READY!", self.x, self.y - 150, (255, 226, 86), scale=1.08)
                if audio:
                    audio.play_event("interface/ult_ready", x=self.x, bus="sfx", volume=0.85, priority=4)
            if target.gain_energy(5.5):
                vfx.spawn_callout("ULTIMATE READY!", target.x, target.y - 150, (255, 226, 86), scale=1.08)
                if audio:
                    audio.play_event("interface/ult_ready", x=target.x, bus="sfx", volume=0.85, priority=4)

        # Callouts
        if is_ultimate:
            vfx.spawn_callout(f"-{int(final_dmg)}", target.x, target.y - 125, (255, 110, 95), scale=1.35)
        elif crit:
            vfx.spawn_callout("CRITICAL HIT!", target.x, target.y - 140, (255, 224, 68), scale=1.18)
        elif counter:
            vfx.spawn_callout("COUNTER!", target.x, target.y - 135, (255, 168, 64), scale=1.0)
        if self.combo_count in (2, 3, 5, 10) or (self.combo_count > 5 and self.combo_count % 5 == 0):
            vfx.spawn_callout(f"COMBO x{self.combo_count}!", self.x + self.facing * 35, self.y - 165, (255, 240, 125), scale=1.05)

        # Frame-synced character-specific layered hit audio!
        if audio:
            hit_x = (self.x + target.x) * 0.5
            audio.play_hit_stack(
                attacker_char=self.char_id,
                defender_char=target.char_id,
                x=hit_x,
                is_heavy=is_heavy,
                is_crit=crit,
                is_counter=counter,
                is_ultimate=is_ultimate,
                is_ko=(target.hp <= 0),
                uses_lightning=(self.char_id == "thor" and is_heavy),
            )

        # Knockdown on fatal, heavy launcher, or combo cap (prevents infinites!)
        if target.hp <= 0:
            target.state = "defeat"
            target.state_timer = 3.0
            target.vx = (1 if target.x >= self.x else -1) * 11.5
            target.vy = -10.5
            target.on_ground = False
            vfx.spawn_explosion(target.x, target.y - 54, color, radius=135, rock_count=14)
            vfx.spawn_crack(target.x, FLOOR_Y, span=140, color=color)
            vfx.spawn_callout("KNOCKOUT!", 640, 270, (255, 224, 88), scale=1.9)
            camera.trigger_hitstop(0.18)
            camera.trigger_slowmo(0.85, 0.25)
            camera.add_shake(20.0, 0.45)
            camera.focus_point(target.x, target.y - 52, zoom=1.45, duration=1.8)
        elif is_ultimate or target.received_combo_hits >= 6 or (is_heavy and abs(kb_y) > 7.5):
            target.state = "knockdown"
            target.state_timer = 0.72
            target.invuln_timer = 0.52
            target.received_combo_hits = 0
            vfx.spawn_explosion(target.x, target.y - 48, color, radius=88, rock_count=7)
            camera.trigger_hitstop(0.08 if not is_ultimate else 0.14)
            camera.add_shake(14.0 if not is_ultimate else 22.0, 0.32)
            if is_heavy or is_ultimate:
                camera.trigger_slowmo(0.28 if not is_ultimate else 0.55, 0.35)
        else:
            target.state = "hitstun"
            target.state_timer = hitstun
            vfx.spawn_hit_sparks((self.x + target.x) * 0.5, target.y - 60, color, count=14 if is_heavy else 9, speed=8.0)
            camera.trigger_hitstop(0.045 if not is_heavy else 0.08)
            camera.add_shake(5.5 if not is_heavy else 11.0, 0.16)

    def update(
        self,
        dt: float,
        step: float,
        elapsed: float,
        controls: dict[str, bool | int],
        opponent: Fighter,
        projectiles: list[Projectile],
        battlefield,
        vfx: VFXEngine,
        camera,
        audio=None,
    ) -> None:
        # Cooldowns & smooth HUD bar decay
        self.display_hp += (self.hp - self.display_hp) * min(1.0, dt * 6.5)
        self.damage_flash = max(0.0, self.damage_flash - dt)
        self.hit_glow = max(0.0, self.hit_glow - dt)
        self.invuln_timer = max(0.0, self.invuln_timer - dt)
        self.ult_cooldown = max(0.0, self.ult_cooldown - dt)
        self.special1_cd = max(0.0, self.special1_cd - dt)
        self.special2_cd = max(0.0, self.special2_cd - dt)
        self.heavy_cd = max(0.0, self.heavy_cd - dt)
        self.dodge_cd = max(0.0, self.dodge_cd - dt)
        self.combo_window = max(0.0, self.combo_window - dt)

        if self.combo_timer > 0:
            self.combo_timer -= dt
            if self.combo_timer <= 0:
                self.combo_count = 0
                self.combo_over_5_awarded = False
        if self.received_combo_timer > 0:
            self.received_combo_timer -= dt
            if self.received_combo_timer <= 0:
                self.received_combo_hits = 0

        # Lv 20 Mode passive speed surge when below 50% HP
        empowered_mode = (self.hp < self.max_hp * 0.5) and self.unlocked("god_mode" if self.char_id == "thor" else "infinity_mode")
        self.run_speed = self.base_run_speed * (1.08 if empowered_mode else 1.0)
        if empowered_mode and self.state not in ("defeat", "victory") and random.random() < 0.22:
            vfx.particles.append(
                Particle(
                    self.x + random.uniform(-34, 34),
                    self.y - random.uniform(12, 92),
                    random.uniform(-1.0, 1.0),
                    random.uniform(-2.6, -0.8),
                    3.2,
                    0.35,
                    self.fx_primary,
                    additive=True,
                )
            )

        # Auto-face opponent when neutral
        if self.state in ("idle", "walk", "block") and self.state != "defeat":
            self.facing = 1 if opponent.x >= self.x else -1

        # Handle active ULTIMATE cinematic sequence!
        if self.state == "ultimate":
            self._update_ultimate(dt, elapsed, opponent, battlefield, vfx, camera, audio)
            return

        # Victory / defeat poses (honors equipped Victory Pose cosmetic!)
        if self.state == "victory":
            self.vx *= 0.85
            self.victory_time += dt
            pose = self.equipped.get("victory_pose", "")
            if pose in ("thor_pose_levitate", "thanos_pose_throne"):
                target_y = FLOOR_Y - 52.0 + math.sin(self.victory_time * 3.0) * 10.0
                self.y += (target_y - self.y) * min(1.0, dt * 6.0)
                self.on_ground = True
            else:
                self._apply_physics(step, vfx, audio)
            self.glow_eyes = True
            self.scale_x += (1.03 - self.scale_x) * min(1.0, dt * 8.0)
            self.scale_y += (1.05 - self.scale_y) * min(1.0, dt * 8.0)
            return
        if self.state == "defeat":
            self._apply_physics(step, vfx, audio)
            if self.on_ground:
                self.vx *= 0.82
                self.tilt += ((90.0 * -self.facing) - self.tilt) * min(1.0, dt * 9.0)
            else:
                self.tilt += -self.facing * 260.0 * dt
            return

        # Knockdown / Getup / Hitstun
        if self.state == "knockdown":
            self.state_timer -= dt
            self._apply_physics(step, vfx, audio)
            if self.on_ground:
                self.vx *= 0.84
                self.tilt += ((86.0 * -self.facing) - self.tilt) * min(1.0, dt * 11.0)
            if self.state_timer <= 0 and self.on_ground:
                self.state = "getup"
                self.state_timer = 0.28
                self.invuln_timer = 0.35
                vfx.spawn_dust(self.x, self.y, 6, spread=3.0)
            return

        if self.state == "getup":
            self.state_timer -= dt
            self.tilt += (0.0 - self.tilt) * min(1.0, dt * 15.0)
            if self.state_timer <= 0:
                self.state = "idle"
            return

        if self.state == "hitstun":
            self.state_timer -= dt
            self._apply_physics(step, vfx, audio)
            self.vx *= 0.90 if self.on_ground else 0.97
            self.tilt += (-self.facing * 14.0 - self.tilt) * min(1.0, dt * 14.0)
            if self.state_timer <= 0:
                self.state = "idle" if self.on_ground else "fall"
            return

        if self.state == "dodge":
            self.state_timer -= dt
            self._apply_physics(step, vfx, audio)
            if int(self.state_timer * 45) % 2 == 0:
                vfx.spawn_afterimage(self.sprites.ghost_tint_r if self.vx >= 0 else self.sprites.ghost_tint_l, (round(self.x), round(self.y)), life=0.14)
            if self.state_timer <= 0:
                self.state = "idle" if self.on_ground else "fall"
                self.vx *= 0.45
            return

        # Process AI controls if enabled
        if self.is_ai:
            controls = self._compute_ai(dt, opponent, projectiles)

        move_dir = int(controls.get("move", 0))
        jump_pressed = bool(controls.get("jump", False))
        crouch_held = bool(controls.get("crouch", False))
        block_held = bool(controls.get("block", False))
        dodge_pressed = bool(controls.get("dodge", False))
        light_pressed = bool(controls.get("light", False))
        heavy_pressed = bool(controls.get("heavy", False))
        sp1_pressed = bool(controls.get("special1", False))
        sp2_pressed = bool(controls.get("special2", False))
        ult_pressed = bool(controls.get("ultimate", False))

        # Trigger actions (buffered nicely even during neutral/movement)
        if ult_pressed and self.start_ultimate(audio, battlefield, camera):
            return
        if dodge_pressed:
            self.start_dodge(move_dir, vfx, opponent=opponent, camera=camera, audio=audio)
        elif sp1_pressed:
            self.trigger_special1(opponent, projectiles, vfx, audio)
        elif sp2_pressed:
            self.trigger_special2(opponent, battlefield, vfx, camera, audio)
        elif heavy_pressed:
            self.start_attack("heavy", audio)
        elif light_pressed:
            self.start_attack("light", audio)

        # Attack frame execution & hit detection (swing synced to active frame start!)
        if self.state == "attack" and self.active_move is not None:
            m = self.active_move
            self.move_timer += dt
            self.vx *= 0.86 if self.on_ground else 0.96
            self._apply_physics(step, vfx, audio)

            # Fire swing whoosh precisely when strike begins moving (not during windup!)
            if self.move_timer >= m.windup and not self._attack_swing_played and m.reach > 0:
                self._attack_swing_played = True
                if audio:
                    if m.is_air:
                        audio.play_event("thor/attacks/aerial_whoosh" if self.char_id == "thor" else "impacts/miss_whoosh", x=self.x, bus="sfx", volume=0.78, priority=2)
                    elif self.char_id == "thor":
                        audio.play_event("thor/attacks/hammer_swing", x=self.x, bus="sfx", volume=0.82 if m.is_heavy else 0.65, priority=2)
                    else:
                        audio.play_event("impacts/miss_whoosh", x=self.x, bus="sfx", volume=0.72, priority=2)

            hb = self.current_attack_hitbox()
            if hb is not None and not self.move_hit_applied:
                # Damage destructible props too!
                battlefield.damage_props_in_radius(hb.centerx, hb.centery, m.reach * 0.45, m.damage * 0.65, vfx, audio)
                hit_col = self.fx_primary if m.name in ("ASGARD SPIN", "THUNDER SLAM", "WHIRLWIND HAMMER", "GROUND SMASH", "INFINITY UPPER", "TITAN THROW") else m.color
                if hb.colliderect(opponent.hurtbox):
                    self.move_hit_applied = True
                    kb_dir = 1 if opponent.x >= self.x else -1
                    bonus_dmg = 0.0
                    # Track character mastery attacks for God of Thunder / Infinity Master achievements
                    if self.char_id == "thanos":
                        self.gauntlet_attacks_count += 1
                        if m.name == "TITAN THROW":
                            self.used_infinity_ability = True
                    elif m.name in ("ASGARD SPIN", "THUNDER SLAM", "WHIRLWIND HAMMER"):
                        self.lightning_attacks_count += 1
                    # Lv 3: Lightning Punch / Gauntlet Strike on combo finisher
                    if m.name in ("ASGARD SPIN", "INFINITY UPPER") and self.unlocked("lightning_punch" if self.char_id == "thor" else "gauntlet_strike"):
                        bonus_dmg = m.damage * 0.12
                        if self.char_id == "thor":
                            self.lightning_attacks_count += 1
                            vfx.spawn_lightning(self.x, self.y - 62, opponent.x, opponent.y - 62, color=self.fx_primary, core_color=self.fx_secondary, width=4, life=0.14)
                        else:
                            vfx.rings.append(RingEffect(opponent.x, opponent.y - 58, 72, 0.24, self.fx_primary, flatten=0.85, width=4))
                    self._deal_direct_hit(
                        opponent,
                        m.damage + bonus_dmg,
                        kb_dir * m.knockback_x,
                        m.knockback_y,
                        m.hitstun,
                        hit_col,
                        vfx,
                        camera,
                        audio,
                        is_heavy=m.is_heavy,
                    )
                    if m.is_heavy:
                        vfx.spawn_crack(opponent.x, FLOOR_Y, span=95, color=hit_col)
                        battlefield.jolt_rocks(9.0)
                        if audio and m.name in ("GROUND SMASH", "THUNDER SLAM"):
                            audio.play_event("thanos/attacks/ground_smash" if self.char_id == "thanos" else "thor/ultimate/slam", x=opponent.x, bus="sfx", volume=0.75, priority=4)
                # Lv 8: Thunder Shockwave / Ground Smash ACTUAL AoE splash wave even at outer range!
                if m.name in ("GROUND SMASH", "THUNDER SLAM") and self.unlocked("thunder_shockwave" if self.char_id == "thor" else "ground_smash"):
                    wave_x = self.x + self.facing * 68
                    if not self.move_hit_applied and abs(opponent.x - wave_x) < 175 and abs(opponent.y - FLOOR_Y) < 95 and opponent.invuln_timer <= 0:
                        self.move_hit_applied = True
                        kb_dir = 1 if opponent.x >= self.x else -1
                        vfx.rings.append(RingEffect(wave_x, FLOOR_Y - 12, 185, 0.34, self.fx_primary, flatten=0.35, width=6))
                        vfx.spawn_callout("SHOCKWAVE!", wave_x, FLOOR_Y - 120, self.fx_secondary, scale=0.88)
                        self._deal_direct_hit(opponent, 48.0, kb_dir * 7.2, -6.5, 0.34, self.fx_primary, vfx, camera, audio, is_heavy=False)
                    elif self.move_hit_applied and self.move_timer <= m.windup + 0.04:
                        vfx.rings.append(RingEffect(opponent.x, FLOOR_Y - 12, 165, 0.34, self.fx_primary, flatten=0.35, width=6))
            total = m.windup + m.active + m.recovery
            if self.move_timer >= total:
                self.state = "idle" if self.on_ground else "fall"
                self.active_move = None
            self.scale_x += (1.0 - self.scale_x) * min(1.0, dt * 14.0)
            self.scale_y += (1.0 - self.scale_y) * min(1.0, dt * 14.0)
            return

        # Blocking state (tracks start time for PERFECT BLOCK window!)
        if block_held and self.on_ground:
            if not self.blocking:
                self.block_start_time = 0.0
            else:
                self.block_start_time += dt
            self.blocking = True
            self.state = "block"
            self.vx *= 0.72
        else:
            self.blocking = False
            self.crouching = crouch_held and self.on_ground
            if move_dir != 0 and not self.crouching:
                target_vx = move_dir * self.run_speed
                self.vx += (target_vx - self.vx) * min(1.0, dt * 14.0)
            else:
                self.vx *= 0.78 if self.on_ground else 0.95

        # Jumping (double jump supported!)
        if jump_pressed and self.jumps_left > 0:
            self.vy = self.jump_vel if self.on_ground else self.jump_vel * 0.88
            self.on_ground = False
            self.jumps_left -= 1
            self.scale_x = 0.78
            self.scale_y = 1.24
            vfx.spawn_dust(self.x, self.y, 7, spread=3.2)
            if audio:
                audio.play_event(f"{self.char_id}/movement/jump", x=self.x, bus="sfx", volume=0.65, priority=1)

        if crouch_held and not self.on_ground:
            self.vy += 1.0 * step

        self._apply_physics(step, vfx, audio)

        # Low-HP heavy breathing cue (voice bus, cooldown-gated)
        if self.hp > 0 and (self.hp / self.max_hp) < 0.28 and audio:
            self._breath_timer -= dt
            if self._breath_timer <= 0:
                self._breath_timer = random.uniform(2.6, 3.8)
                audio.play_event(f"{self.char_id}/reactions/heavy_breath", x=self.x, bus="voice", volume=0.52, priority=1, cooldown=1.5)

        # Animation state & breathing/tilt polish
        if not self.blocking:
            if not self.on_ground:
                self.state = "jump" if self.vy < 0 else "fall"
                self.tilt += (-self.vx * 1.4 - self.tilt) * min(1.0, dt * 10.0)
            elif abs(self.vx) > 0.6:
                self.state = "walk"
                self.walk_time += dt * (8.5 + abs(self.vx) * 0.7)
                if int(self.walk_time) % 2 == 0 and not self.footstep_flag:
                    self.footstep_flag = True
                    vfx.spawn_dust(self.x - self.facing * 14, self.y, 2, spread=1.4)
                    if audio and self.on_ground:
                        spd_vol = min(0.55, 0.25 + (abs(self.vx) / max(1.0, self.run_speed)) * 0.28)
                        audio.play_event(f"{self.char_id}/movement/footstep", x=self.x, bus="sfx", volume=spd_vol, priority=0, cooldown=0.18)
                elif int(self.walk_time) % 2 == 1:
                    self.footstep_flag = False
                self.tilt += (-self.facing * 6.0 - self.tilt) * min(1.0, dt * 12.0)
            else:
                self.state = "idle"
                self.tilt += (0.0 - self.tilt) * min(1.0, dt * 12.0)

        breath = math.sin(elapsed * 3.2 + self.player_id)
        target_sx = 1.14 if self.crouching else (1.0 - breath * 0.018)
        target_sy = 0.78 if self.crouching else (1.0 + breath * 0.025)
        self.scale_x += (target_sx - self.scale_x) * min(1.0, dt * 12.0)
        self.scale_y += (target_sy - self.scale_y) * min(1.0, dt * 12.0)
        self.glow_eyes = self.energy >= self.max_energy and self.ult_cooldown <= 0

    def _update_ultimate(self, dt: float, elapsed: float, opponent: Fighter, battlefield, vfx: VFXEngine, camera, audio) -> None:
        self.state_timer -= dt
        prog = 1.0 - max(0.0, self.state_timer / 2.05)

        if self.char_id == "thanos":
            # Levitate slightly & surround with all 6 Infinity Stones
            self.y = FLOOR_Y - math.sin(min(1.0, prog * 1.4) * math.pi) * 56.0
            battlefield.set_mood((22, 6, 38), 185.0, storm=0.2)
            # Brief dramatic silence RIGHT before the finger snap!
            if 0.43 <= prog < 0.56 and not self._ultimate_silence_played:
                self._ultimate_silence_played = True
                if audio:
                    audio.duck(0.0, 0.36)
            if prog < 0.56:
                if random.random() < 0.65:
                    ang = random.uniform(0, 6.28)
                    col = random.choice(INFINITY_COLORS)
                    vfx.particles.append(
                        Particle(
                            self.x + math.cos(ang) * 90,
                            self.y - 60 + math.sin(ang) * 90,
                            -math.cos(ang) * 4.5,
                            -math.sin(ang) * 4.5,
                            5.0,
                            0.32,
                            col,
                            additive=True,
                        )
                    )
            elif not self.ultimate_triggered_hit:
                self.ultimate_triggered_hit = True
                if audio:
                    audio.play_layers([
                        ("thanos/ultimate/snap", 1.0, 0.0, "sfx", 5),
                        ("thanos/ultimate/aftermath", 1.0, 0.06, "sfx", 5),
                        ("impacts/bass_sub", 1.0, 0.05, "sfx", 5),
                        ("explosions/exp_big", 0.92, 0.08, "sfx", 5),
                    ], x=self.x)
                vfx.flash((255, 240, 255), 225.0)
                has_enh = self.unlocked("enhanced_ult")
                has_dom = self.unlocked("infinity_domination")
                ult_lbl = "INFINITY DOMINATION!" if has_dom else "INFINITY SNAP!"
                vfx.spawn_callout(ult_lbl, self.x, self.y - 165, self.fx_secondary, scale=1.45)
                extra_rings = 2 if has_dom else (1 if has_enh else 0)
                for col in INFINITY_COLORS:
                    vfx.rings.append(RingEffect(self.x, self.y - 60, (480 if has_enh else 420) + random.randint(0, 180), 0.72, col, flatten=0.92, width=7))
                for k in range(extra_rings):
                    vfx.rings.append(RingEffect(opponent.x, FLOOR_Y - 24, 340 + k * 140, 0.65 + k * 0.14, self.fx_primary if k % 2 == 0 else self.fx_secondary, flatten=0.45, width=8))
                vfx.spawn_explosion(opponent.x, opponent.y - 54, self.fx_primary, radius=215 if has_enh else 190, rock_count=18 if has_enh else 16)
                vfx.spawn_crack(self.x, FLOOR_Y, span=260, color=self.fx_primary)
                vfx.spawn_crack(opponent.x, FLOOR_Y, span=220 if has_dom else 180, color=(253, 224, 71))
                battlefield.jolt_rocks(20.0)
                battlefield.damage_props_in_radius(640, FLOOR_Y, 640, 120, vfx, audio)
                self._deal_direct_hit(opponent, 280.0, (1 if opponent.x >= self.x else -1) * 16.0, -11.5, 1.05 if has_dom else 0.9, self.fx_primary, vfx, camera, audio, is_heavy=True, is_ultimate=True)
                camera.focus_point((self.x + opponent.x) * 0.5, FLOOR_Y - 70, zoom=1.22, duration=0.8)
        else:
            # THOR: GOD OF THUNDER
            battlefield.set_mood((8, 24, 56), 170.0, storm=1.0)
            if prog < 0.52:
                self.y = FLOOR_Y - prog * 280.0
                if 0.40 <= prog < 0.52 and not self._ultimate_silence_played:
                    self._ultimate_silence_played = True
                    if audio:
                        audio.duck(0.05, 0.28)
                if random.random() < 0.55:
                    vfx.spawn_lightning(self.x + random.uniform(-160, 160), 0, self.x + random.uniform(-30, 30), self.y - 55, color=self.fx_primary, core_color=self.fx_secondary, width=5, life=0.14)
                    if audio:
                        audio.play_event("thor/lightning/zap", x=self.x, bus="sfx", volume=0.45, priority=2, cooldown=0.18)
            elif not self.ultimate_triggered_hit:
                self.ultimate_triggered_hit = True
                # Dive slam onto opponent's position!
                self.x = max(STAGE_LEFT, min(STAGE_RIGHT, opponent.x - self.facing * 45))
                self.y = FLOOR_Y
                has_enh = self.unlocked("enhanced_ult")
                has_sup = self.unlocked("supreme_thunder")
                if audio:
                    audio.play_layers([
                        ("thor/ultimate/slam", 1.0, 0.0, "sfx", 5),
                        ("thor/lightning/thunder", 1.0, 0.02, "sfx", 5),
                        ("impacts/bass_sub", 1.0, 0.0, "sfx", 5),
                        ("explosions/ground_crack", 0.85, 0.06, "sfx", 4),
                        ("impacts/debris", 0.72, 0.22, "sfx", 3),
                    ], x=opponent.x)
                vfx.flash((205, 248, 255), 220.0)
                vfx.spawn_callout("SUPREME THUNDER!" if has_sup else "GOD OF THUNDER!", self.x, self.y - 165, self.fx_secondary, scale=1.45)
                bolt_count = 10 if has_sup else (8 if has_enh else 6)
                for i in range(bolt_count):
                    lx = opponent.x + (i - (bolt_count - 1) * 0.5) * 58
                    vfx.spawn_lightning(lx, 0, lx, FLOOR_Y, color=self.fx_primary, core_color=self.fx_secondary, width=14 if abs(i - (bolt_count - 1) * 0.5) < 1.2 else 7, life=0.45, jitter=38)
                if has_sup:
                    vfx.rings.append(RingEffect(opponent.x, FLOOR_Y - 14, 340, 0.58, self.fx_primary, flatten=0.36, width=9))
                    vfx.rings.append(RingEffect(opponent.x, FLOOR_Y - 14, 480, 0.74, self.fx_secondary, flatten=0.34, width=6))
                vfx.spawn_explosion(opponent.x, FLOOR_Y - 10, self.fx_primary, radius=240 if has_enh else 210, rock_count=20 if has_enh else 18)
                vfx.spawn_crack(opponent.x, FLOOR_Y, span=280 if has_sup else 260, color=self.fx_primary)
                battlefield.jolt_rocks(22.0)
                battlefield.damage_props_in_radius(opponent.x, FLOOR_Y, 340, 140, vfx, audio)
                self._deal_direct_hit(opponent, 275.0, (1 if opponent.x >= self.x else -1) * 14.5, -13.0, 1.05 if has_sup else 0.9, self.fx_primary, vfx, camera, audio, is_heavy=True, is_ultimate=True)
                camera.focus_point(opponent.x, FLOOR_Y - 60, zoom=1.28, duration=0.8)

        if self.state_timer <= 0:
            self.y = FLOOR_Y
            self.state = "idle"
            self.glow_eyes = False
            if audio:
                audio.play_music("battle", fade_ms=500)

    def _apply_physics(self, step: float, vfx: VFXEngine, audio=None) -> None:
        self.x += self.vx * step
        self.x = max(STAGE_LEFT, min(STAGE_RIGHT, self.x))
        if not self.on_ground:
            self.vy = min(20.0, self.vy + self.gravity * step)
            self.y += self.vy * step
            if self.y >= FLOOR_Y:
                impact = self.vy
                self.y = FLOOR_Y
                self.vy = 0.0
                self.on_ground = True
                self.jumps_left = 2
                if impact > 5.0:
                    self.scale_x = 1.24
                    self.scale_y = 0.78
                    vfx.spawn_dust(self.x, FLOOR_Y, 8, spread=4.0)
                    if audio:
                        audio.play_event(f"{self.char_id}/movement/land", x=self.x, bus="sfx", volume=min(0.85, impact / 14.0), priority=2, cooldown=0.15)

    def _compute_ai(self, dt: float, opponent: Fighter, projectiles: list[Projectile]) -> dict[str, bool | int]:
        """Smart, fun, aggressive-yet-fair AI for solo/demo battles."""
        ctrl: dict[str, bool | int] = {"move": 0}
        self._ai_timer -= dt
        dist = abs(opponent.x - self.x)
        toward = 1 if opponent.x > self.x else -1

        # Dodge/block incoming projectiles or close heavy attacks
        for pr in projectiles:
            if pr.owner_id != self.player_id and abs(pr.x - self.x) < 160 and abs(pr.y - (self.y - 56)) < 70:
                if random.random() < 0.6:
                    ctrl["block"] = True
                else:
                    ctrl["jump"] = True
                return ctrl

        if opponent.state == "attack" and dist < 155 and random.random() < 0.09:
            ctrl["block"] = True
            return ctrl

        if self.energy >= self.max_energy and self.ult_cooldown <= 0 and dist < 560 and random.random() < 0.04:
            ctrl["ultimate"] = True
            return ctrl

        if self._ai_timer <= 0:
            self._ai_timer = random.uniform(0.18, 0.42)
            if dist > 260:
                self._ai_action = random.choice(["approach", "approach", "special1", "special2"])
            elif dist > 125:
                self._ai_action = random.choice(["approach", "heavy", "special1", "dodge"])
            else:
                self._ai_action = random.choice(["light", "light", "heavy", "special2", "block", "retreat"])

        if self._ai_action == "approach":
            ctrl["move"] = toward
            if random.random() < 0.015:
                ctrl["jump"] = True
        elif self._ai_action == "retreat":
            ctrl["move"] = -toward
        elif self._ai_action == "light":
            ctrl["move"] = toward if dist > 90 else 0
            ctrl["light"] = True
        elif self._ai_action == "heavy":
            ctrl["heavy"] = True
        elif self._ai_action == "special1":
            ctrl["special1"] = True
        elif self._ai_action == "special2":
            ctrl["special2"] = True
        elif self._ai_action == "block":
            ctrl["block"] = True
        elif self._ai_action == "dodge":
            ctrl["move"] = toward
            ctrl["dodge"] = True
        return ctrl

    def _draw_cape_layer(self, surface: pygame.Surface, elapsed: float, cx: float, bottom_y: float) -> None:
        if self.char_id != "thor":
            return
        cape_id = self.equipped.get("cape", "thor_cape_crimson")
        c_item = get_cosmetic("thor", cape_id)
        col = c_item.primary if c_item else (196, 36, 48)
        trim = c_item.secondary if c_item else (128, 18, 28)
        sway = math.sin(elapsed * 4.5 + self.player_id) * 12.0 - self.vx * 3.8
        back = -self.facing
        sh_x = cx + back * 14
        sh_y = bottom_y - 84
        if cape_id == "thor_cape_royal":
            # Split twin-tailed sapphire & gold trimmed mantle
            p1 = [(sh_x, sh_y), (sh_x + back * 44 + sway, bottom_y - 12), (sh_x + back * 24 + sway * 0.7, bottom_y - 36), (sh_x + back * 8, bottom_y - 4)]
            pygame.draw.polygon(surface, col, p1)
            pygame.draw.polygon(surface, trim, p1, width=2)
        elif cape_id == "thor_cape_storm":
            # Tattered tempest cloak with crackling edges
            pts = [(sh_x, sh_y), (sh_x + back * 54 + sway * 1.2, bottom_y - 26), (sh_x + back * 38 + sway, bottom_y - 8), (sh_x + back * 22 + sway * 0.8, bottom_y - 20), (sh_x + back * 12 + sway * 0.5, bottom_y - 4)]
            pygame.draw.polygon(surface, col, pts)
            pygame.draw.lines(surface, trim, False, pts[1:], 2)
        elif cape_id == "thor_cape_allfather":
            # Long imperial cloak with gold rune stripe
            pts = [(sh_x, sh_y - 4), (sh_x + back * 62 + sway * 1.15, bottom_y - 2), (sh_x + back * 18 + sway * 0.4, bottom_y - 2), (sh_x, sh_y + 18)]
            pygame.draw.polygon(surface, col, pts)
            pygame.draw.polygon(surface, trim, pts, width=2)
            pygame.draw.line(surface, trim, (sh_x + back * 22, sh_y + 18), (sh_x + back * 40 + sway * 0.85, bottom_y - 10), 2)
        else:
            # Classic flowing crimson war cloak
            pts = [(sh_x, sh_y), (sh_x + back * 46 + sway, bottom_y - 8), (sh_x + back * 14 + sway * 0.4, bottom_y - 10)]
            pygame.draw.polygon(surface, col, pts)
            pygame.draw.polygon(surface, trim, pts, width=1)

    def _draw_armor_rig_layer(self, surface: pygame.Surface, elapsed: float, cx: float, bottom_y: float) -> None:
        armor_id = self.equipped.get("armor", "")
        if not armor_id or armor_id.endswith("_classic"):
            return
        a_item = get_cosmetic(self.char_id, armor_id)
        if a_item is None:
            return
        col, glow = a_item.primary, a_item.secondary
        sh_y = bottom_y - 82
        # Layered shoulder pauldrons & crest sigils
        for side in (-1, 1):
            px = cx + side * 28
            if "rune" in armor_id or "eternal" in armor_id:
                # Floating crown/halo rig plates
                bob = math.sin(elapsed * 4.2 + side) * 3.0
                pts = [(px - 10, sh_y + bob), (px, sh_y - 14 + bob), (px + 10, sh_y + bob), (px + side * 6, sh_y + 8 + bob)]
                pygame.draw.polygon(surface, col, pts)
                pygame.draw.polygon(surface, glow, pts, width=2)
            else:
                pts = [(px - 12, sh_y + 4), (px, sh_y - 8), (px + 12, sh_y + 4), (px, sh_y + 10)]
                pygame.draw.polygon(surface, col, pts)
                pygame.draw.polygon(surface, glow, pts, width=2)
        # Crown / collar arc for high-tier rigs
        if "gold" in armor_id or "rune" in armor_id or "sanctuary" in armor_id or "eternal" in armor_id:
            halo_r = 26
            pygame.draw.arc(surface, glow, (round(cx - halo_r), round(bottom_y - 126), halo_r * 2, 22), 0.15, math.pi - 0.15, 3)

    def _draw_stone_fx(self, surface: pygame.Surface, elapsed: float, cx: float, cy: float, force: bool = False) -> None:
        if self.char_id != "thanos":
            return
        mode = self.equipped.get("stones", "thanos_stones_orbit")
        empowered = (self.hp < self.max_hp * 0.5 and self.unlocked("infinity_mode"))
        if not (force or self.state in ("ultimate", "victory") or self.level_up_glow > 0 or empowered or mode in ("thanos_stones_constellation", "thanos_stones_master")):
            return
        pts: list[tuple[float, float]] = []
        speed = 5.5 if (self.state == "ultimate" or self.level_up_glow > 0) else 2.6
        for i, sc in enumerate(INFINITY_COLORS):
            ang = elapsed * speed + i * (6.283 / 6.0)
            if mode == "thanos_stones_helix":
                sx = cx + math.sin(ang) * 76
                sy = cy + math.sin(ang * 2.0) * 32
            elif mode == "thanos_stones_master":
                sx = cx + math.cos(ang) * 58
                sy = cy - 48 + math.sin(ang) * 18
            else:
                sx = cx + math.cos(ang) * 74
                sy = cy + math.sin(ang) * 40
            pts.append((sx, sy))
        if mode == "thanos_stones_constellation" and len(pts) == 6:
            for i in range(6):
                pygame.draw.line(surface, (*INFINITY_COLORS[i],), (round(pts[i][0]), round(pts[i][1])), (round(pts[(i + 1) % 6][0]), round(pts[(i + 1) % 6][1])), 2)
        rad = 9 if (self.state == "ultimate" or self.level_up_glow > 0) else 5
        for i, (sx, sy) in enumerate(pts):
            pygame.draw.circle(surface, INFINITY_COLORS[i], (round(sx), round(sy)), rad)
            pygame.draw.circle(surface, (255, 255, 240), (round(sx), round(sy)), max(2, rad // 2))

    def draw(self, surface: pygame.Surface, elapsed: float, ox: int = 0, oy: int = 0) -> None:
        # Contact shadow on floor
        height_above = max(0.0, FLOOR_Y - self.y)
        sh_scale = max(0.28, 1.0 - height_above / 320.0)
        sw = int(96 * sh_scale)
        sh = int(20 * sh_scale)
        sh_s = pygame.Surface((sw, sh), pygame.SRCALPHA)
        pygame.draw.ellipse(sh_s, (10, 6, 20, int(185 * sh_scale)), (0, 0, sw, sh))
        surface.blit(sh_s, sh_s.get_rect(center=(round(self.x + ox), round(FLOOR_Y + 4 + oy))))

        # Signature glowing energy aura for Ultimate, Lv20 Mode, Victory, or Level-Up Cinematic!
        empowered = (self.hp < self.max_hp * 0.5) and self.unlocked("god_mode" if self.char_id == "thor" else "infinity_mode")
        if self.state == "ultimate" or self.level_up_glow > 0 or empowered:
            strength = max(1.0 if self.state == "ultimate" else 0.0, self.level_up_glow, 0.52 if empowered else 0.0)
            sz = int(230 + 60 * strength)
            aura = pygame.Surface((sz, sz), pygame.SRCALPHA)
            pulse = 0.78 + 0.22 * math.sin(elapsed * 20.0)
            r0 = int(sz * 0.44 * pulse)
            r1 = int(sz * 0.30 * pulse)
            pygame.draw.circle(aura, (*self.fx_primary, min(170, int(92 * strength * pulse))), (sz // 2, sz // 2), r0)
            pygame.draw.circle(aura, (*self.fx_secondary, min(200, int(125 * strength * pulse))), (sz // 2, sz // 2), r1)
            surface.blit(aura, aura.get_rect(center=(round(self.x + ox), round(self.y - 60 + oy))))

        # Flowing layered cape behind Thor!
        if self.state != "defeat":
            self._draw_cape_layer(surface, elapsed, self.x + ox, self.y + oy)

        # Pick active sprite frame
        if not self.on_ground:
            base = (self.sprites.jump_r if self.vy < 0 else self.sprites.fall_r) if self.facing == 1 else (self.sprites.jump_l if self.vy < 0 else self.sprites.fall_l)
        elif self.state == "walk":
            idx = int(self.walk_time) % 4
            base = self.sprites.walk_r[idx] if self.facing == 1 else self.sprites.walk_l[idx]
        else:
            base = self.sprites.idle_r if self.facing == 1 else self.sprites.idle_l

        # Apply squash/stretch & tilt
        bw, bh = base.get_size()
        dw = max(24, round(bw * self.scale_x))
        dh = max(24, round(bh * self.scale_y))
        posed = pygame.transform.smoothscale(base, (dw, dh))
        if abs(self.tilt) > 0.6:
            posed = pygame.transform.rotozoom(posed, self.tilt, 1.0)
        if self.hit_glow > 0:
            flash_s = posed.copy()
            white = pygame.Surface(flash_s.get_size(), pygame.SRCALPHA)
            white.fill((255, 175, 175, 255))
            flash_s.blit(white, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            posed = flash_s

        # Small visual bob when walking
        bounce = round(abs(math.sin(self.walk_time * 1.6)) * 6.0) if self.state == "walk" else 0
        rect = posed.get_rect(midbottom=(round(self.x + ox), round(self.y - bounce + oy)))
        surface.blit(posed, rect)

        # Layered armor rig overlay (pauldrons / crest / halo)
        if self.state != "defeat":
            self._draw_armor_rig_layer(surface, elapsed, self.x + ox, self.y - bounce + oy)

        # Orbiting Infinity Stone FX (Thanos)
        self._draw_stone_fx(surface, elapsed, self.x + ox, self.y - 62 - bounce + oy)

        # Thor's Mjölnir in hand when not thrown (with cosmetic overlays!)
        if self.char_id == "thor" and self.sprites.mjolnir is not None and not self.hammer_out and self.state != "defeat":
            hx = self.x + self.facing * 44 + ox
            hy = self.y - 60 - bounce + oy
            swing = 0.0
            pose = self.equipped.get("victory_pose", "")
            if self.state == "attack":
                swing = -75.0 * self.facing * math.sin(min(1.0, self.move_timer / 0.2) * math.pi)
            elif self.state == "ultimate" or (self.state == "victory" and pose in ("thor_pose_raise", "thor_pose_levitate")):
                hy -= 42
                hx = self.x + self.facing * 24 + ox
                swing = 14 * math.sin(elapsed * 20)
                if self.state == "victory" and pose == "thor_pose_raise":
                    for off in (-18, 18):
                        pygame.draw.line(surface, self.fx_primary, (round(hx + off), round(hy - 180)), (round(hx), round(hy)), 3)
            m_rot = pygame.transform.rotate(self.sprites.mjolnir, swing)
            surface.blit(m_rot, m_rot.get_rect(center=(round(hx), round(hy))))
            h_id = self.equipped.get("hammer", "thor_hammer_mjolnir")
            if h_id == "thor_hammer_rune":
                pygame.draw.circle(surface, self.fx_primary, (round(hx), round(hy)), 18, width=2)
            elif h_id == "thor_hammer_stormbreaker":
                blade = [(round(hx + self.facing * 8), round(hy - 20)), (round(hx + self.facing * 24), round(hy)), (round(hx + self.facing * 8), round(hy + 20))]
                pygame.draw.polygon(surface, self.fx_primary, blade, width=3)
            elif h_id == "thor_hammer_hammer_master":
                for ci, sc in enumerate(INFINITY_COLORS[:3]):
                    pygame.draw.circle(surface, sc, (round(hx), round(hy)), 18 + ci * 5, width=2)
            # Crackling electricity around Thor when powered up
            if self.glow_eyes or self.state == "ultimate" or self.level_up_glow > 0:
                for _ in range(3 if self.level_up_glow > 0 else 2):
                    ex = hx + random.uniform(-28, 28)
                    ey = hy + random.uniform(-28, 28)
                    pygame.draw.line(surface, self.fx_primary, (round(hx), round(hy)), (round(ex), round(ey)), 2)

        # Thanos Gauntlet glow & cosmetic overlay!
        g_pose = self.equipped.get("victory_pose", "")
        if self.char_id == "thanos" and (self.state in ("attack", "ultimate") or (self.state == "victory" and g_pose in ("thanos_pose_snap", "thanos_pose_throne")) or self.level_up_glow > 0):
            gx = self.x + self.facing * (28 if (self.state == "victory" and g_pose == "thanos_pose_snap") else 46) + ox
            gy = self.y - (94 if (self.state == "victory" and g_pose == "thanos_pose_snap") else 58) - bounce + oy
            g_item = get_cosmetic("thanos", self.equipped.get("gauntlet", "thanos_gauntlet_gold"))
            g_col = g_item.primary if g_item else (236, 186, 64)
            g_sec = g_item.secondary if g_item else self.fx_primary
            glow = pygame.Surface((74, 74), pygame.SRCALPHA)
            pygame.draw.circle(glow, (*g_sec, 130), (37, 37), 30)
            pygame.draw.circle(glow, (*g_col, 190), (37, 37), 14)
            surface.blit(glow, (round(gx - 37), round(gy - 37)))
            if g_item and g_item.cosmetic_id == "thanos_gauntlet_nano":
                pygame.draw.polygon(surface, self.fx_primary, [(round(gx - 14), round(gy)), (round(gx), round(gy - 14)), (round(gx + 14), round(gy)), (round(gx), round(gy + 14))], width=2)
            elif g_item and g_item.cosmetic_id == "thanos_gauntlet_eternal":
                pygame.draw.circle(surface, (255, 248, 190), (round(gx), round(gy)), 22, width=2)

        # Glowing eyes indicator when Ultimate Ready, Victory, Level-Up, or active!
        if self.glow_eyes and self.state != "defeat":
            ey = self.y - 84 - bounce + oy
            col = self.fx_secondary if self.char_id == "thanos" else (196, 252, 255)
            for ex_off in (self.facing * 6, self.facing * 20):
                pygame.draw.circle(surface, col, (round(self.x + ex_off + ox), round(ey)), 4)

        # Attack slash arc feedback
        if self.state == "attack" and self.active_move is not None and self.current_attack_hitbox() is not None:
            arc_r = int(self.active_move.reach * 0.58)
            asurf = pygame.Surface((arc_r * 2 + 12, arc_r * 2 + 12), pygame.SRCALPHA)
            start_a = -0.9 if self.facing == 1 else math.pi - 0.9
            end_a = 0.9 if self.facing == 1 else math.pi + 0.9
            pygame.draw.arc(asurf, (*self.fx_primary, 210), (6, 6, arc_r * 2, arc_r * 2), start_a, end_a, 8)
            pygame.draw.arc(asurf, (255, 252, 240, 235), (10, 10, arc_r * 2 - 8, arc_r * 2 - 8), start_a, end_a, 3)
            surface.blit(asurf, asurf.get_rect(center=(round(self.x + self.facing * 28 + ox), round(self.y - 60 + oy))))

        # Defensive Energy Shield / Storm Guard dome (Lv 15 Thanos reinforced dome!)
        if self.blocking:
            sh = pygame.Surface((136, 140), pygame.SRCALPHA)
            col = self.fx_primary
            reinforced = self.char_id == "thanos" and self.unlocked("energy_shield")
            pygame.draw.ellipse(sh, (*col, 96 if reinforced else 72), (8, 8, 120, 124))
            pygame.draw.ellipse(sh, (*col, 240 if reinforced else 225), (8, 8, 120, 124), width=6 if reinforced else 4)
            pygame.draw.ellipse(sh, (255, 255, 255, 210 if reinforced else 190), (22, 22, 92, 96), width=2 if reinforced else 1)
            if reinforced:
                hex_pts = [(68 + math.cos(a) * 44, 70 + math.sin(a) * 44) for a in [i * 1.0472 + elapsed for i in range(6)]]
                pygame.draw.polygon(sh, (*self.fx_secondary, 185), hex_pts, width=2)
            surface.blit(sh, sh.get_rect(center=(round(self.x + ox), round(self.y - 56 + oy))))

        # Player tag chevron above head
        tag_y = round(self.y - 128 - bounce + oy)
        tag_col = (232, 130, 255) if self.player_id == 1 else (112, 232, 255)
        pygame.draw.polygon(surface, tag_col, [(round(self.x + ox), tag_y + 10), (round(self.x - 8 + ox), tag_y), (round(self.x + 8 + ox), tag_y)])
