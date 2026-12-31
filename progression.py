"""RPG-style Character Leveling, Ranks, Ability Unlocks, Cosmetics, Achievements,
Daily/Weekly Challenges & Persistent Progression for THOR VS THANOS.

Pure-Python module (zero pygame dependency) supporting desktop JSON atomic saves
and browser Emscripten localStorage persistence.
"""
from __future__ import annotations

import datetime
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

MAX_LEVEL = 30
SAVE_PATH = Path(__file__).resolve().parent / "save_progression.json"
SCHEMA_VERSION = 2

# Fair competitive default: stats stay equal between Lv 1 and Lv 30 so skill decides
# every match; leveling unlocks abilities, titles, ranks, and cosmetics.
COMPETITIVE_FAIR_MODE = True

# ---------------------------------------------------------------------------
# Titles by Character Level Milestone
# ---------------------------------------------------------------------------
TITLES: dict[str, list[tuple[int, str]]] = {
    "thor": [
        (30, "God of Gods"),
        (25, "King of Asgard"),
        (20, "The Almighty Thor"),
        (15, "Stormbringer"),
        (10, "God of Thunder"),
        (5, "Thunder Awakened"),
        (1, "The Asgardian Warrior"),
    ],
    "thanos": [
        (30, "The Eternal Threat"),
        (25, "Infinity Titan"),
        (20, "Universal Conqueror"),
        (15, "Infinity Wielder"),
        (10, "Mad Titan"),
        (5, "Warlord"),
        (1, "The Conqueror"),
    ],
}


# ---------------------------------------------------------------------------
# Progression Ranks (Unique Badge Shapes, Borders & Unlock Requirements)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class RankInfo:
    name: str
    min_level: int
    color: tuple[int, int, int]
    border_color: tuple[int, int, int]
    badge_bg: tuple[int, int, int]
    badge_shape: str      # chevron, shield, diamond, star, crown, wings, cosmic
    border_effect: str    # solid, sheen, glow, pulse, radiant, mythic, prism
    unlock_req: str


RANKS: list[RankInfo] = [
    RankInfo("Cosmic", 30, (255, 248, 156), (96, 232, 255), (56, 20, 92), "cosmic", "prism", "Reach Level 30"),
    RankInfo("Mythic", 25, (255, 118, 128), (255, 72, 98), (68, 16, 30), "wings", "mythic", "Reach Level 25"),
    RankInfo("Legendary", 20, (255, 224, 86), (255, 188, 44), (62, 42, 12), "crown", "radiant", "Reach Level 20"),
    RankInfo("Champion", 15, (226, 134, 255), (192, 72, 255), (48, 18, 72), "star", "pulse", "Reach Level 15"),
    RankInfo("Elite", 10, (112, 226, 255), (56, 189, 248), (16, 40, 72), "diamond", "glow", "Reach Level 10"),
    RankInfo("Warrior", 5, (220, 228, 242), (164, 182, 208), (34, 42, 60), "shield", "sheen", "Reach Level 5"),
    RankInfo("Novice", 1, (202, 168, 136), (148, 116, 86), (38, 30, 24), "chevron", "solid", "Default Rank"),
]


def get_rank(level: int) -> RankInfo:
    for r in RANKS:
        if level >= r.min_level:
            return r
    return RANKS[-1]


def get_title(char_id: str, level: int) -> str:
    for min_lv, title in TITLES.get(char_id, TITLES["thor"]):
        if level >= min_lv:
            return title
    return "Challenger"


# ---------------------------------------------------------------------------
# Functional Ability Unlocks (checked directly inside fighters.py)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class AbilityUnlock:
    level: int
    key_id: str
    name: str
    desc: str
    keybind: str


ABILITY_UNLOCKS: dict[str, list[AbilityUnlock]] = {
    "thor": [
        AbilityUnlock(1, "basic_hammer", "Basic Hammer Attacks", "3-hit melee combo, jump slam & core block", "F / J"),
        AbilityUnlock(3, "lightning_punch", "Lightning Punch", "Combo finisher adds electric burst (+12% dmg)", "F×3 / J×3"),
        AbilityUnlock(5, "hammer_throw", "Hammer Throw", "Throws Mjölnir & recalls it with lightning (SP1)", "R / L"),
        AbilityUnlock(8, "thunder_shockwave", "Thunder Shockwave", "Heavy slam triggers AoE electric shockwave", "G / K"),
        AbilityUnlock(10, "lightning_dash", "Lightning Dash", "Dodge leaves damaging lightning trail behind", "SHIFT / M"),
        AbilityUnlock(15, "storm_explosion", "Storm Explosion", "Calls down AoE sky lightning strike (SP2 far)", "T / I"),
        AbilityUnlock(20, "god_mode", "God of Thunder Mode", "Storm aura & +12% energy surge below 50% HP", "Passive"),
        AbilityUnlock(25, "enhanced_ult", "Enhanced Ultimate", "Wider storm radius & extra sky bolts", "Q / U"),
        AbilityUnlock(30, "supreme_thunder", "Supreme Thunder", "Twin shockwaves, bonus lightning & +15% Ult", "Q / U"),
    ],
    "thanos": [
        AbilityUnlock(1, "basic_punches", "Basic Punches", "3-hit melee combo, air dive & core block", "F / J"),
        AbilityUnlock(3, "gauntlet_strike", "Gauntlet Strike", "Combo finisher adds cosmic burst (+12% dmg)", "F×3 / J×3"),
        AbilityUnlock(5, "purple_blast", "Purple Energy Blast", "Fires piercing Infinity energy orb (SP1)", "R / L"),
        AbilityUnlock(8, "ground_smash", "Ground Smash", "Heavy smash triggers AoE fissure shockwave", "G / K"),
        AbilityUnlock(10, "teleport", "Teleportation", "Space Stone blink behind enemy (SP2 far)", "T / I"),
        AbilityUnlock(15, "energy_shield", "Energy Shield", "Reinforced dome cuts chip dmg 22% → 10%", "E / R-SHIFT"),
        AbilityUnlock(20, "infinity_mode", "Infinity Power Mode", "Orbiting stones & +12% energy surge <50% HP", "Passive"),
        AbilityUnlock(25, "enhanced_ult", "Enhanced Ultimate", "Wider cosmic shockwave & stone rings", "Q / U"),
        AbilityUnlock(30, "infinity_domination", "Infinity Domination", "Twin cosmic waves, slow pulse & +15% Ult", "Q / U"),
    ],
}


def has_ability(char_id: str, level: int, key_id: str) -> bool:
    for item in ABILITY_UNLOCKS.get(char_id, ()):
        if item.key_id == key_id:
            return level >= item.level
    # Support legacy key lookup if any caller checks old id
    if key_id == "eternal_snap":
        return level >= 30
    return True


def unlocks_between(char_id: str, old_lv: int, new_lv: int) -> list[AbilityUnlock]:
    return [u for u in ABILITY_UNLOCKS.get(char_id, ()) if old_lv < u.level <= new_lv]


# ---------------------------------------------------------------------------
# Cosmetic Customization Catalog
# (Real procedural layered 2D armor rigs, flowing capes, weapon/gauntlet
#  overlays, VFX palettes & victory poses rendered in fighters.py & profile UI)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class CosmeticItem:
    cosmetic_id: str
    char_id: str
    category: str       # thor: armor/cape/hammer/lightning/victory_pose | thanos: armor/gauntlet/stones/cosmic/victory_pose
    name: str
    desc: str
    unlock_type: str    # "default", "level", "achievement", "challenge"
    unlock_req: str     # level int as str, achievement id, or challenge id
    unlock_label: str
    primary: tuple[int, int, int]
    secondary: tuple[int, int, int]


COSMETIC_CATEGORIES: dict[str, list[tuple[str, str]]] = {
    "thor": [
        ("armor", "ARMOR RIG"),
        ("cape", "CAPE DESIGN"),
        ("hammer", "HAMMER STYLE"),
        ("lightning", "LIGHTNING FX"),
        ("victory_pose", "VICTORY POSE"),
    ],
    "thanos": [
        ("armor", "ARMOR RIG"),
        ("gauntlet", "GAUNTLET STYLE"),
        ("stones", "STONE FX"),
        ("cosmic", "COSMIC ENERGY"),
        ("victory_pose", "VICTORY POSE"),
    ],
}

COSMETICS: dict[str, list[CosmeticItem]] = {
    "thor": [
        # Armor rigs (drawn layered pauldrons / chestplate crest / halo trim)
        CosmeticItem("thor_armor_classic", "thor", "armor", "Asgardian Steel", "Standard battle harness", "default", "", "Default", (162, 186, 214), (96, 224, 255)),
        CosmeticItem("thor_armor_silver", "thor", "armor", "Valhalla Pauldrons", "Silver winged shoulder plates & chest trim", "level", "4", "Reach Level 4", (222, 234, 248), (128, 212, 255)),
        CosmeticItem("thor_armor_gold", "thor", "armor", "Royal Gilded Rig", "Gold filigree pauldrons & helm crest", "level", "14", "Reach Level 14", (255, 216, 98), (112, 232, 255)),
        CosmeticItem("thor_armor_rune", "thor", "armor", "King's Rune Plate", "Floating rune sigils & radiant collar", "level", "24", "Reach Level 24", (255, 244, 180), (96, 248, 255)),
        # Cape designs (physics-driven flowing layered cloth silhouette)
        CosmeticItem("thor_cape_crimson", "thor", "cape", "Classic Crimson", "Flowing red Asgardian war cloak", "default", "", "Default", (196, 36, 48), (128, 18, 28)),
        CosmeticItem("thor_cape_royal", "thor", "cape", "Split Royal Mantle", "Twin-tailed sapphire & gold trimmed cloak", "level", "6", "Reach Level 6", (36, 98, 206), (255, 214, 96)),
        CosmeticItem("thor_cape_storm", "thor", "cape", "Tempest Cloak", "Tattered storm-edged lightning-threaded cape", "level", "17", "Reach Level 17", (44, 148, 218), (190, 248, 255)),
        CosmeticItem("thor_cape_allfather", "thor", "cape", "All-Father Banner", "Long imperial crimson cape with gold runes", "level", "27", "Reach Level 27", (158, 22, 42), (255, 224, 96)),
        # Hammer appearances (layered overlay geometry + aura + trails)
        CosmeticItem("thor_hammer_mjolnir", "thor", "hammer", "Classic Mjölnir", "Original Uru hammer with leather grip", "default", "", "Default", (176, 192, 212), (96, 224, 255)),
        CosmeticItem("thor_hammer_rune", "thor", "hammer", "Rune-Etched Uru", "Glowing cyan Nordic runes wrapped on head", "level", "9", "Reach Level 9", (124, 232, 255), (255, 255, 255)),
        CosmeticItem("thor_hammer_stormbreaker", "thor", "hammer", "Stormbreaker Aura", "Axe-edge energy silhouette & bifurcation trail", "level", "19", "Reach Level 19", (82, 220, 255), (255, 238, 152)),
        CosmeticItem("thor_hammer_hammer_master", "thor", "hammer", "Bifrost Forged", "Prismatic rainbow ring forged onto Uru head", "challenge", "weekly_thor_hammer", "Weekly: Hammer Mastery", (142, 246, 255), (255, 192, 96)),
        # Lightning colour variations
        CosmeticItem("thor_light_sky", "thor", "lightning", "Asgard Sky Blue", "Signature blue-white thunderbolts", "default", "", "Default", (96, 224, 255), (242, 252, 255)),
        CosmeticItem("thor_light_gold", "thor", "lightning", "Odinforce Gold", "Radiant golden royal lightning arcs", "level", "12", "Reach Level 12", (255, 212, 72), (255, 252, 210)),
        CosmeticItem("thor_light_cobalt", "thor", "lightning", "Stormfront Cobalt", "High-voltage deep blue & silver bolts", "level", "22", "Reach Level 22", (64, 142, 255), (218, 244, 255)),
        CosmeticItem("thor_light_bifrost", "thor", "lightning", "Bifrost Arc", "Prismatic cyan-violet celestial lightning", "achievement", "god_of_thunder", "Achievement: God of Thunder", (128, 255, 232), (224, 142, 255)),
        # Victory poses (real animated pose states on Victory & Profile screens!)
        CosmeticItem("thor_pose_ready", "thor", "victory_pose", "Thunder Guard", "Grounded hero stance with crackling hammer", "default", "", "Default", (96, 224, 255), (255, 255, 255)),
        CosmeticItem("thor_pose_raise", "thor", "victory_pose", "Skyward Summon", "Holds Mjölnir high calling twin storm bolts", "level", "7", "Reach Level 7", (112, 238, 255), (255, 240, 148)),
        CosmeticItem("thor_pose_levitate", "thor", "victory_pose", "God Ascending", "Levitates inside a roaring lightning vortex", "level", "21", "Reach Level 21", (162, 244, 255), (255, 255, 255)),
    ],
    "thanos": [
        # Armor rigs
        CosmeticItem("thanos_armor_classic", "thanos", "armor", "Titan War Plate", "Standard gold-violet conqueror plate", "default", "", "Default", (214, 174, 72), (196, 72, 255)),
        CosmeticItem("thanos_armor_warlord", "thanos", "armor", "Battle-Scarred Pauldrons", "Heavy spiked shoulder guards & crimson sash", "level", "4", "Reach Level 4", (186, 146, 58), (228, 72, 92)),
        CosmeticItem("thanos_armor_sanctuary", "thanos", "armor", "Sanctuary Sovereign", "Obsidian-rimmed royal collar & gold mantle", "level", "14", "Reach Level 14", (255, 212, 92), (176, 68, 248)),
        CosmeticItem("thanos_armor_eternal", "thanos", "armor", "Eternal Crown Rig", "Floating cosmic halo plates & obsidian crest", "level", "24", "Reach Level 24", (255, 236, 138), (217, 70, 239)),
        # Gauntlet appearances
        CosmeticItem("thanos_gauntlet_gold", "thanos", "gauntlet", "Infinity Gauntlet", "Classic Uru-forged golden left gauntlet", "default", "", "Default", (236, 186, 64), (217, 70, 239)),
        CosmeticItem("thanos_gauntlet_obsidian", "thanos", "gauntlet", "Obsidian Forged", "Darkened metal knuckle plating & purple vents", "level", "6", "Reach Level 6", (72, 48, 96), (226, 98, 255)),
        CosmeticItem("thanos_gauntlet_nano", "thanos", "gauntlet", "Cosmic Conduit", "Geometric energy circuit lattice over gauntlet", "level", "17", "Reach Level 17", (212, 72, 255), (96, 224, 255)),
        CosmeticItem("thanos_gauntlet_eternal", "thanos", "gauntlet", "Eternal Sovereign", "Radiant white-gold trim with prismatic flare", "level", "27", "Reach Level 27", (255, 242, 168), (255, 118, 242)),
        # Infinity Stone FX
        CosmeticItem("thanos_stones_orbit", "thanos", "stones", "Six-Stone Halo", "Classic orbiting 6-stone ring", "default", "", "Default", (217, 70, 239), (253, 224, 71)),
        CosmeticItem("thanos_stones_helix", "thanos", "stones", "Dual Helix Drift", "Intertwined figure-8 cosmic stone orbits", "level", "9", "Reach Level 9", (56, 189, 248), (239, 68, 68)),
        CosmeticItem("thanos_stones_constellation", "thanos", "stones", "Constellation Web", "Linked laser-threads connecting all 6 stones", "level", "19", "Reach Level 19", (253, 224, 71), (217, 70, 239)),
        CosmeticItem("thanos_stones_master", "thanos", "stones", "Singularity Crown", "High-energy pulsing stone corona above shoulders", "challenge", "weekly_thanos_infinity", "Weekly: Infinity Reign", (255, 146, 255), (96, 232, 255)),
        # Cosmic energy variations
        CosmeticItem("thanos_cosmic_violet", "thanos", "cosmic", "Power Stone Violet", "Signature deep purple cosmic aura", "default", "", "Default", (206, 72, 255), (255, 212, 255)),
        CosmeticItem("thanos_cosmic_crimson", "thanos", "cosmic", "Reality Crimson", "Warped ruby-red reality distortion waves", "level", "12", "Reach Level 12", (239, 68, 82), (255, 192, 128)),
        CosmeticItem("thanos_cosmic_astral", "thanos", "cosmic", "Space Azure", "Deep nebula cyan-violet warp rings", "level", "22", "Reach Level 22", (72, 168, 255), (212, 108, 255)),
        CosmeticItem("thanos_cosmic_eclipse", "thanos", "cosmic", "Universal Eclipse", "Gold-rimmed dark singularity corona", "achievement", "infinity_master", "Achievement: Infinity Master", (255, 214, 92), (168, 52, 235)),
        # Victory poses
        CosmeticItem("thanos_pose_stand", "thanos", "victory_pose", "Conqueror Stance", "Imposing stillness with glowing gauntlet", "default", "", "Default", (206, 72, 255), (255, 232, 118)),
        CosmeticItem("thanos_pose_snap", "thanos", "victory_pose", "Inevitable Raise", "Raises Infinity Gauntlet pulsing prismatic rings", "level", "7", "Reach Level 7", (253, 224, 71), (217, 70, 239)),
        CosmeticItem("thanos_pose_throne", "thanos", "victory_pose", "Cosmic Ascension", "Levitates atop rotating Infinity constellation", "level", "21", "Reach Level 21", (228, 128, 255), (255, 242, 152)),
    ],
}

DEFAULT_EQUIPPED: dict[str, dict[str, str]] = {
    "thor": {
        "armor": "thor_armor_classic",
        "cape": "thor_cape_crimson",
        "hammer": "thor_hammer_mjolnir",
        "lightning": "thor_light_sky",
        "victory_pose": "thor_pose_ready",
    },
    "thanos": {
        "armor": "thanos_armor_classic",
        "gauntlet": "thanos_gauntlet_gold",
        "stones": "thanos_stones_orbit",
        "cosmic": "thanos_cosmic_violet",
        "victory_pose": "thanos_pose_stand",
    },
}


def get_cosmetic(char_id: str, cosmetic_id: str) -> CosmeticItem | None:
    for c in COSMETICS.get(char_id, ()):
        if c.cosmetic_id == cosmetic_id:
            return c
    return None


def find_cosmetic_by_id(cosmetic_id: str) -> CosmeticItem | None:
    for cid in ("thor", "thanos"):
        item = get_cosmetic(cid, cosmetic_id)
        if item is not None:
            return item
    return None


# ---------------------------------------------------------------------------
# Unique Progression Reward for EVERY Level (1..30)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class LevelReward:
    level: int
    label: str
    kind: str  # "ability", "cosmetic", "title", "rank", "emblem", "challenge_perk"


def _build_level_rewards(char_id: str) -> dict[int, LevelReward]:
    rewards: dict[int, LevelReward] = {}
    abilities = {a.level: a for a in ABILITY_UNLOCKS[char_id]}
    titles = dict(TITLES[char_id])
    cos_by_lv: dict[int, CosmeticItem] = {}
    for c in COSMETICS[char_id]:
        if c.unlock_type == "level":
            cos_by_lv[int(c.unlock_req)] = c
    ranks = {r.min_level: r for r in RANKS if r.min_level > 1}

    emblems = {
        2: "Bronze Combat Crest Emblem",
        11: "Stormforged Border Glow" if char_id == "thor" else "Titan Sigil Border Glow",
        13: "Asgardian Runic Nameplate" if char_id == "thor" else "Sanctuary Gold Nameplate",
        16: "Animated Profile Aura Ring",
        18: "Veteran Match Banner Trim",
        23: "Champion Crown Emblem",
        26: "Mythic Lightning Frame" if char_id == "thor" else "Mythic Singularity Frame",
        28: "Hall of Legends Portrait Trim",
        29: "Apex Ascendant Title Card",
    }

    for lv in range(1, MAX_LEVEL + 1):
        if lv in abilities:
            ab = abilities[lv]
            suffix = f" + {ranks[lv].name} Rank" if lv in ranks else ""
            if lv in titles and lv > 1:
                suffix += f" + '{titles[lv]}'"
            rewards[lv] = LevelReward(lv, f"{ab.name}{suffix}", "ability")
        elif lv in cos_by_lv:
            c = cos_by_lv[lv]
            rewards[lv] = LevelReward(lv, f"Cosmetic: {c.name}", "cosmetic")
        elif lv in emblems:
            rewards[lv] = LevelReward(lv, emblems[lv], "emblem")
        elif lv in titles:
            rewards[lv] = LevelReward(lv, f"Title: {titles[lv]}", "title")
        elif lv in ranks:
            rewards[lv] = LevelReward(lv, f"Rank: {ranks[lv].name}", "rank")
        else:
            rewards[lv] = LevelReward(lv, f"Mastery Seal Lv {lv}", "emblem")
    return rewards


LEVEL_REWARDS: dict[str, dict[int, LevelReward]] = {
    "thor": _build_level_rewards("thor"),
    "thanos": _build_level_rewards("thanos"),
}


# ---------------------------------------------------------------------------
# XP Curve & Competitive Fair Stat Policy
# ---------------------------------------------------------------------------
def xp_for_next_level(level: int) -> int:
    """Unique XP required to advance from `level` to `level + 1` (Lv 1..29)."""
    if level >= MAX_LEVEL:
        return 0
    return int(round(220 + level * 60 + (level ** 1.62) * 19))


def total_xp_to_reach_level(level: int) -> int:
    lv = max(1, min(MAX_LEVEL, level))
    return sum(xp_for_next_level(i) for i in range(1, lv))


def level_stat_bonus(level: int) -> tuple[float, float, float]:
    """Return balanced scaling: (hp_bonus, dmg_mult, energy_mult).

    In competitive fair mode (default), base HP and base damage are identical
    for Lv 1 and Lv 30 so progression never turns pay/grind-to-win.
    """
    lv = max(1, min(MAX_LEVEL, level))
    if COMPETITIVE_FAIR_MODE:
        return 0.0, 1.0, 1.0
    hp_bonus = (lv - 1) * 3.0
    dmg_mult = 1.0 + (lv - 1) * 0.0025
    energy_mult = 1.0 + (0.06 if lv >= 20 else 0.0)
    return hp_bonus, dmg_mult, energy_mult


# ---------------------------------------------------------------------------
# Achievements (with unique icon keys & live progress tracking!)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Achievement:
    ach_id: str
    name: str
    desc: str
    condition_text: str
    xp_reward: int
    icon: str         # sword, combo, shield, lightning, gauntlet, crown, star, cosmos, block, ult, medal, trophy
    target: int = 1
    scope: str = "any"  # "any", "thor", "thanos"


ACHIEVEMENTS: list[Achievement] = [
    Achievement("first_blood", "First Blood", "Win your first match", "1 Victory", 250, "sword", 1, "any"),
    Achievement("combo_5", "Combo Breaker", "Achieve a 5-hit combo", "5-Hit Combo", 200, "combo", 5, "any"),
    Achievement("combo_master", "Combo Master", "Achieve a 10-hit combo", "10-Hit Combo", 450, "combo", 10, "any"),
    Achievement("untouchable", "Untouchable", "Win a match without taking damage", "0 Damage Taken Win", 600, "shield", 1, "any"),
    Achievement("god_of_thunder", "God of Thunder", "Perform 100 lightning attacks", "100 Lightning Attacks", 500, "lightning", 100, "thor"),
    Achievement("infinity_master", "Infinity Master", "Perform 100 Infinity Gauntlet attacks", "100 Gauntlet Attacks", 500, "gauntlet", 100, "thanos"),
    Achievement("iron_defense", "Iron Defense", "Land 3 Perfect Blocks in one match", "3 Perfect Blocks / Match", 250, "block", 3, "any"),
    Achievement("cosmic_finisher", "Cosmic Finisher", "Win a match using an Ultimate", "Ult + Win", 300, "ult", 1, "any"),
    Achievement("veteran_5", "Seasoned Fighter", "Complete 5 matches", "5 Matches Played", 250, "medal", 5, "any"),
    Achievement("dominator", "Dominator", "Win 10 matches", "10 Victories", 650, "trophy", 10, "any"),
    Achievement("level_10", "Ascended", "Reach Level 10", "Level 10", 500, "star", 10, "any"),
    Achievement("legendary_warrior", "Legendary Warrior", "Reach Level 20", "Level 20", 750, "crown", 20, "any"),
    Achievement("cosmic_champion", "Cosmic Champion", "Reach Level 30", "Level 30", 1200, "cosmos", 30, "any"),
]


# ---------------------------------------------------------------------------
# Daily & Weekly Challenges
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ChallengeDef:
    challenge_id: str
    period: str          # "daily" | "weekly"
    name: str
    desc: str
    target: int
    xp_reward: int
    cosmetic_reward: str | None = None
    char_filter: str | None = None  # None = any character


CHALLENGES: list[ChallengeDef] = [
    # Daily (reset each calendar date)
    ChallengeDef("daily_win_3", "daily", "Triple Triumph", "Win 3 matches today", 3, 400),
    ChallengeDef("daily_hits_20", "daily", "Relentless Assault", "Land 20 successful attacks", 20, 250),
    ChallengeDef("daily_ult_5", "daily", "Full Power", "Execute 5 Ultimate attacks", 5, 350),
    ChallengeDef("daily_combo_5", "daily", "Flow State", "Achieve 3 combos above 5 hits", 3, 300),
    # Weekly (reset each ISO week)
    ChallengeDef("weekly_thor_hammer", "weekly", "Worthy of Mjölnir", "Win a match using only Thor's hammer", 1, 500, "thor_hammer_hammer_master", "thor"),
    ChallengeDef("weekly_thanos_infinity", "weekly", "Infinity Reign", "Win a match using Thanos' Infinity abilities", 1, 500, "thanos_stones_master", "thanos"),
    ChallengeDef("weekly_win_7", "weekly", "Realm Conqueror", "Win 7 matches this week", 7, 800),
    ChallengeDef("weekly_dmg_5000", "weekly", "Colossal Force", "Deal 5,000 total damage this week", 5000, 600),
]


def _today_key() -> str:
    try:
        return datetime.date.today().isoformat()
    except Exception:
        return "static-day"


def _week_key() -> str:
    try:
        iso = datetime.date.today().isocalendar()
        return f"{iso[0]}-W{iso[1]:02d}"
    except Exception:
        return "static-week"


@dataclass
class ChallengeState:
    challenge_id: str
    progress: int = 0
    completed: bool = False
    reward_claimed: bool = False

    def to_dict(self) -> dict:
        return {
            "progress": self.progress,
            "completed": self.completed,
            "reward_claimed": self.reward_claimed,
        }

    @classmethod
    def from_dict(cls, cid: str, data: dict) -> ChallengeState:
        return cls(
            challenge_id=cid,
            progress=max(0, int(data.get("progress", 0))),
            completed=bool(data.get("completed", False)),
            reward_claimed=bool(data.get("reward_claimed", False)),
        )


# ---------------------------------------------------------------------------
# Per-Character Progress Record & Match Reward Report
# ---------------------------------------------------------------------------
@dataclass
class CharacterProgress:
    char_id: str
    level: int = 1
    xp: int = 0
    total_xp: int = 0
    wins: int = 0
    losses: int = 0
    draws: int = 0
    matches: int = 0
    total_damage: float = 0.0
    total_damage_taken: float = 0.0
    total_hits: int = 0
    perfect_blocks: int = 0
    critical_hits: int = 0
    ultimates_used: int = 0
    lightning_attacks: int = 0
    gauntlet_attacks: int = 0
    best_combo: int = 0
    untouchable_wins: int = 0
    max_pb_in_match: int = 0
    ult_wins: int = 0
    achievements: list[str] = field(default_factory=list)
    unlocked_cosmetics: list[str] = field(default_factory=list)
    equipped: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        defaults = DEFAULT_EQUIPPED.get(self.char_id, {})
        for cat, item_id in defaults.items():
            if item_id not in self.unlocked_cosmetics:
                self.unlocked_cosmetics.append(item_id)
            if cat not in self.equipped or not self.equipped[cat]:
                self.equipped[cat] = item_id

    @property
    def rank(self) -> RankInfo:
        return get_rank(self.level)

    @property
    def title(self) -> str:
        return get_title(self.char_id, self.level)

    @property
    def xp_needed(self) -> int:
        return xp_for_next_level(self.level)

    @property
    def xp_ratio(self) -> float:
        need = self.xp_needed
        return 1.0 if need <= 0 else max(0.0, min(1.0, self.xp / need))

    @property
    def win_rate(self) -> float:
        if self.matches <= 0:
            return 0.0
        return (self.wins / self.matches) * 100.0

    def is_cosmetic_unlocked(self, cosmetic_id: str) -> bool:
        item = get_cosmetic(self.char_id, cosmetic_id)
        if item is None:
            return False
        if item.unlock_type == "default":
            return True
        if item.unlock_type == "level":
            return self.level >= int(item.unlock_req)
        if item.unlock_type == "achievement":
            return item.unlock_req in self.achievements
        return cosmetic_id in self.unlocked_cosmetics

    def equip_cosmetic(self, cosmetic_id: str) -> bool:
        item = get_cosmetic(self.char_id, cosmetic_id)
        if item is None or not self.is_cosmetic_unlocked(cosmetic_id):
            return False
        self.equipped[item.category] = item.cosmetic_id
        return True

    def get_equipped_item(self, category: str) -> CosmeticItem | None:
        cid = self.equipped.get(category) or DEFAULT_EQUIPPED.get(self.char_id, {}).get(category, "")
        item = get_cosmetic(self.char_id, cid)
        if item is not None and self.is_cosmetic_unlocked(item.cosmetic_id):
            return item
        fallback = DEFAULT_EQUIPPED.get(self.char_id, {}).get(category, "")
        return get_cosmetic(self.char_id, fallback)

    def achievement_progress(self, ach: Achievement) -> tuple[int, int]:
        if ach.ach_id == "first_blood":
            return min(1, self.wins), 1
        if ach.ach_id == "combo_5":
            return min(5, self.best_combo), 5
        if ach.ach_id == "combo_master":
            return min(10, self.best_combo), 10
        if ach.ach_id == "untouchable":
            return min(1, self.untouchable_wins), 1
        if ach.ach_id == "god_of_thunder":
            return min(100, self.lightning_attacks), 100
        if ach.ach_id == "infinity_master":
            return min(100, self.gauntlet_attacks), 100
        if ach.ach_id == "iron_defense":
            return min(3, self.max_pb_in_match), 3
        if ach.ach_id == "cosmic_finisher":
            return min(1, self.ult_wins), 1
        if ach.ach_id == "veteran_5":
            return min(5, self.matches), 5
        if ach.ach_id == "dominator":
            return min(10, self.wins), 10
        if ach.ach_id == "level_10":
            return min(10, self.level), 10
        if ach.ach_id == "legendary_warrior":
            return min(20, self.level), 20
        if ach.ach_id == "cosmic_champion":
            return min(30, self.level), 30
        return (1 if ach.ach_id in self.achievements else 0), ach.target

    def available_rewards_count(self) -> int:
        unlocked_cos = sum(1 for c in COSMETICS[self.char_id] if c.unlock_type != "default" and self.is_cosmetic_unlocked(c.cosmetic_id))
        return unlocked_cos + len(self.achievements)

    def to_dict(self) -> dict:
        return {
            "level": self.level,
            "xp": self.xp,
            "total_xp": self.total_xp,
            "wins": self.wins,
            "losses": self.losses,
            "draws": self.draws,
            "matches": self.matches,
            "total_damage": round(self.total_damage, 1),
            "total_damage_taken": round(self.total_damage_taken, 1),
            "total_hits": self.total_hits,
            "perfect_blocks": self.perfect_blocks,
            "critical_hits": self.critical_hits,
            "ultimates_used": self.ultimates_used,
            "lightning_attacks": self.lightning_attacks,
            "gauntlet_attacks": self.gauntlet_attacks,
            "best_combo": self.best_combo,
            "untouchable_wins": self.untouchable_wins,
            "max_pb_in_match": self.max_pb_in_match,
            "ult_wins": self.ult_wins,
            "achievements": list(self.achievements),
            "unlocked_cosmetics": list(self.unlocked_cosmetics),
            "equipped": dict(self.equipped),
        }

    @classmethod
    def from_dict(cls, char_id: str, data: dict) -> CharacterProgress:
        # Backward compatibility migration from v1 achievement IDs
        ach_remap = {
            "first_win": "first_blood",
            "combo_10": "combo_master",
            "flawless": "untouchable",
            "level_20": "legendary_warrior",
            "level_30": "cosmic_champion",
        }
        raw_achs = list(data.get("achievements", []))
        migrated_achs: list[str] = []
        for a in raw_achs:
            na = ach_remap.get(a, a)
            if na not in migrated_achs:
                migrated_achs.append(na)

        wins = max(0, int(data.get("wins", 0)))
        losses = max(0, int(data.get("losses", 0)))
        matches = max(0, int(data.get("matches", 0)))
        draws = max(0, int(data.get("draws", max(0, matches - wins - losses))))

        return cls(
            char_id=char_id,
            level=max(1, min(MAX_LEVEL, int(data.get("level", 1)))),
            xp=max(0, int(data.get("xp", 0))),
            total_xp=max(0, int(data.get("total_xp", 0))),
            wins=wins,
            losses=losses,
            draws=draws,
            matches=matches,
            total_damage=float(data.get("total_damage", 0.0)),
            total_damage_taken=float(data.get("total_damage_taken", 0.0)),
            total_hits=max(0, int(data.get("total_hits", 0))),
            perfect_blocks=max(0, int(data.get("perfect_blocks", 0))),
            critical_hits=max(0, int(data.get("critical_hits", 0))),
            ultimates_used=max(0, int(data.get("ultimates_used", 0))),
            lightning_attacks=max(0, int(data.get("lightning_attacks", 0))),
            gauntlet_attacks=max(0, int(data.get("gauntlet_attacks", 0))),
            best_combo=max(0, int(data.get("best_combo", 0))),
            untouchable_wins=max(0, int(data.get("untouchable_wins", 0))),
            max_pb_in_match=max(0, int(data.get("max_pb_in_match", 0))),
            ult_wins=max(0, int(data.get("ult_wins", 0))),
            achievements=migrated_achs,
            unlocked_cosmetics=list(data.get("unlocked_cosmetics", [])),
            equipped=dict(data.get("equipped", {})),
        )


@dataclass
class MatchRewardReport:
    char_id: str
    player_id: int
    match_id: str
    old_level: int
    new_level: int
    old_xp: int
    old_xp_needed: int
    new_xp: int
    new_xp_needed: int
    xp_gained: int
    base_xp: int
    bonus_xp: int
    breakdown: list[tuple[str, int]]
    unlocked_abilities: list[AbilityUnlock]
    new_cosmetics: list[CosmeticItem]
    new_achievements: list[Achievement]
    completed_challenges: list[ChallengeDef]
    new_level_rewards: list[LevelReward]
    new_rank: RankInfo | None
    new_title: str | None
    duplicate_skipped: bool = False
    anti_farm_trimmed: bool = False

    @property
    def leveled_up(self) -> bool:
        return self.new_level > self.old_level


class ProgressionManager:
    """Tracks, calculates, deduplicates, persists & rewards progression for Thor & Thanos."""

    STORAGE_KEY = "thor_vs_thanos_progression_v1"

    def __init__(self, save_path: Path | None = None, auto_load: bool = True) -> None:
        self._save_path = save_path if save_path is not None else SAVE_PATH
        self.profiles: dict[str, CharacterProgress] = {
            "thor": CharacterProgress("thor"),
            "thanos": CharacterProgress("thanos"),
        }
        self.daily_key: str = _today_key()
        self.weekly_key: str = _week_key()
        self.challenges: dict[str, ChallengeState] = {c.challenge_id: ChallengeState(c.challenge_id) for c in CHALLENGES}
        self.awarded_match_ids: list[str] = []
        if auto_load:
            self.load()
        self.ensure_challenge_periods()

    def get(self, char_id: str) -> CharacterProgress:
        return self.profiles[char_id]

    def ensure_challenge_periods(self) -> bool:
        """Reset daily/weekly challenge progress when the date or ISO week changes."""
        changed = False
        tk = _today_key()
        wk = _week_key()
        if self.daily_key != tk:
            self.daily_key = tk
            for c in CHALLENGES:
                if c.period == "daily":
                    self.challenges[c.challenge_id] = ChallengeState(c.challenge_id)
            changed = True
        if self.weekly_key != wk:
            self.weekly_key = wk
            for c in CHALLENGES:
                if c.period == "weekly":
                    self.challenges[c.challenge_id] = ChallengeState(c.challenge_id)
            changed = True
        for c in CHALLENGES:
            if c.challenge_id not in self.challenges:
                self.challenges[c.challenge_id] = ChallengeState(c.challenge_id)
                changed = True
        if changed:
            self.save()
        return changed

    def equip_cosmetic(self, char_id: str, cosmetic_id: str) -> bool:
        ok = self.profiles[char_id].equip_cosmetic(cosmetic_id)
        if ok:
            self.save()
        return ok

    def reset_progression(self, char_id: str | None = None) -> None:
        """Reset one character or all progression data (explicit user confirmation only!)."""
        if char_id in ("thor", "thanos"):
            self.profiles[char_id] = CharacterProgress(char_id)
        else:
            self.profiles = {
                "thor": CharacterProgress("thor"),
                "thanos": CharacterProgress("thanos"),
            }
            self.daily_key = _today_key()
            self.weekly_key = _week_key()
            self.challenges = {c.challenge_id: ChallengeState(c.challenge_id) for c in CHALLENGES}
            self.awarded_match_ids = []
        self.save()

    def load(self) -> None:
        raw: str | None = None
        if sys.platform == "emscripten":
            try:
                import platform as _plat  # noqa: PLC0415
                raw = _plat.window.localStorage.getItem(self.STORAGE_KEY)
            except Exception:
                raw = None
        elif self._save_path.exists():
            try:
                raw = self._save_path.read_text(encoding="utf-8")
            except Exception:
                raw = None
        if not raw:
            return
        try:
            data = json.loads(raw)
            for cid in ("thor", "thanos"):
                if cid in data and isinstance(data[cid], dict):
                    self.profiles[cid] = CharacterProgress.from_dict(cid, data[cid])
            if isinstance(data.get("daily_key"), str):
                self.daily_key = data["daily_key"]
            if isinstance(data.get("weekly_key"), str):
                self.weekly_key = data["weekly_key"]
            ch_raw = data.get("challenges", {})
            if isinstance(ch_raw, dict):
                for c in CHALLENGES:
                    if isinstance(ch_raw.get(c.challenge_id), dict):
                        self.challenges[c.challenge_id] = ChallengeState.from_dict(c.challenge_id, ch_raw[c.challenge_id])
            mids = data.get("awarded_match_ids", [])
            if isinstance(mids, list):
                self.awarded_match_ids = [str(m) for m in mids[-64:]]
        except Exception:
            pass

    def save(self) -> None:
        payload_obj = {
            "schema_version": SCHEMA_VERSION,
            "thor": self.profiles["thor"].to_dict(),
            "thanos": self.profiles["thanos"].to_dict(),
            "daily_key": self.daily_key,
            "weekly_key": self.weekly_key,
            "challenges": {cid: st.to_dict() for cid, st in self.challenges.items()},
            "awarded_match_ids": list(self.awarded_match_ids[-64:]),
        }
        payload = json.dumps(payload_obj, indent=2)
        if sys.platform == "emscripten":
            try:
                import platform as _plat  # noqa: PLC0415
                _plat.window.localStorage.setItem(self.STORAGE_KEY, payload)
            except Exception:
                pass
        else:
            try:
                tmp = self._save_path.with_suffix(".tmp")
                tmp.write_text(payload, encoding="utf-8")
                tmp.replace(self._save_path)
            except Exception:
                pass

    def _add_xp(self, prof: CharacterProgress, amount: int) -> int:
        if amount <= 0 or prof.level >= MAX_LEVEL:
            return 0
        prof.total_xp += amount
        prof.xp += amount
        levels_gained = 0
        while prof.level < MAX_LEVEL:
            need = xp_for_next_level(prof.level)
            if prof.xp >= need:
                prof.xp -= need
                prof.level += 1
                levels_gained += 1
            else:
                break
        if prof.level >= MAX_LEVEL:
            prof.xp = 0
        return levels_gained

    def _sync_level_cosmetics(self, prof: CharacterProgress) -> list[CosmeticItem]:
        newly: list[CosmeticItem] = []
        for c in COSMETICS[prof.char_id]:
            if c.unlock_type == "level" and prof.level >= int(c.unlock_req):
                if c.cosmetic_id not in prof.unlocked_cosmetics:
                    prof.unlocked_cosmetics.append(c.cosmetic_id)
                    newly.append(c)
            elif c.unlock_type == "achievement" and c.unlock_req in prof.achievements:
                if c.cosmetic_id not in prof.unlocked_cosmetics:
                    prof.unlocked_cosmetics.append(c.cosmetic_id)
                    newly.append(c)
        return newly

    def award_match(
        self,
        char_id: str,
        won: bool,
        draw: bool,
        damage_dealt: float,
        hits_landed: int,
        highest_combo: int,
        perfect_blocks: int,
        critical_hits: int,
        ultimates_used: int,
        hp_ratio_left: float,
        opponent_damage_dealt: float = 0.0,
        *,
        player_id: int = 1,
        match_id: str | None = None,
        match_duration: float = 10.0,
        damage_taken: float | None = None,
        lightning_attacks: int = 0,
        gauntlet_attacks: int = 0,
        combos_over_5: int = 0,
        only_hammer_used: bool = False,
        only_infinity_used: bool = False,
    ) -> MatchRewardReport:
        """Compute balanced anti-exploit XP, track achievements & challenges, and persist once."""
        self.ensure_challenge_periods()
        prof = self.profiles[char_id]
        old_level = prof.level
        old_xp = prof.xp
        old_xp_needed = prof.xp_needed
        old_rank = prof.rank.name
        old_title = prof.title

        # Hard deduplication key per (match_id, player_id) so a result can NEVER award XP twice
        dedup_key = f"{match_id}:p{player_id}:{char_id}" if match_id else None
        if dedup_key and dedup_key in self.awarded_match_ids:
            return MatchRewardReport(
                char_id=char_id,
                player_id=player_id,
                match_id=match_id or "",
                old_level=old_level,
                new_level=prof.level,
                old_xp=old_xp,
                old_xp_needed=old_xp_needed,
                new_xp=prof.xp,
                new_xp_needed=prof.xp_needed,
                xp_gained=0,
                base_xp=0,
                bonus_xp=0,
                breakdown=[],
                unlocked_abilities=[],
                new_cosmetics=[],
                new_achievements=[],
                completed_challenges=[],
                new_level_rewards=[],
                new_rank=None,
                new_title=None,
                duplicate_skipped=True,
            )

        if dedup_key:
            self.awarded_match_ids.append(dedup_key)
            if len(self.awarded_match_ids) > 64:
                self.awarded_match_ids = self.awarded_match_ids[-64:]

        # Anti-farming validation: real combat engagement required for full match XP
        taken = opponent_damage_dealt if damage_taken is None else damage_taken
        active_combat = (damage_dealt > 0.0 or taken > 0.0 or hits_landed > 0) and match_duration >= 2.0
        anti_farm_trimmed = not active_combat

        breakdown: list[tuple[str, int]] = []
        base_xp = 0
        if active_combat:
            if won:
                base_xp = 500
                breakdown.append(("Victory Bonus", 500))
            elif draw:
                base_xp = 250
                breakdown.append(("Draw Bonus", 250))
            else:
                base_xp = 150
                breakdown.append(("Match Completion", 150))

        # Capped performance XP prevents exploitative XP farming
        dmg_xp = min(200, int(max(0.0, damage_dealt) * 0.16)) if active_combat else 0
        if dmg_xp > 0:
            breakdown.append(("Combat Damage", dmg_xp))

        combo_xp = min(180, highest_combo * 24 if highest_combo >= 2 else 0) if active_combat else 0
        if combo_xp > 0:
            breakdown.append(("Combo Mastery", combo_xp))

        pb_xp = min(150, perfect_blocks * 45) if active_combat else 0
        if pb_xp > 0:
            breakdown.append(("Perfect Blocks", pb_xp))

        crit_xp = min(120, critical_hits * 22) if active_combat else 0
        if crit_xp > 0:
            breakdown.append(("Critical Hits", crit_xp))

        ult_xp = min(120, ultimates_used * 60) if active_combat else 0
        if ult_xp > 0:
            breakdown.append(("Ultimate Unleashed", ult_xp))

        if active_combat and won:
            if taken <= 0.0 and hp_ratio_left >= 0.999:
                breakdown.append(("Untouchable Win", 200))
            elif hp_ratio_left >= 0.8:
                breakdown.append(("Dominant Victory", 150))
            elif hp_ratio_left >= 0.5:
                breakdown.append(("Strong Finish", 75))

        # Record persistent stats (only count real combat matches toward wins/achievements!)
        prof.matches += 1
        if active_combat:
            if won:
                prof.wins += 1
            elif draw:
                prof.draws += 1
            else:
                prof.losses += 1
            prof.total_damage += max(0.0, damage_dealt)
            prof.total_damage_taken += max(0.0, taken)
            prof.total_hits += max(0, hits_landed)
            prof.perfect_blocks += max(0, perfect_blocks)
            prof.critical_hits += max(0, critical_hits)
            prof.ultimates_used += max(0, ultimates_used)
            prof.lightning_attacks += max(0, lightning_attacks)
            prof.gauntlet_attacks += max(0, gauntlet_attacks)
            prof.best_combo = max(prof.best_combo, max(0, highest_combo))
            prof.max_pb_in_match = max(prof.max_pb_in_match, max(0, perfect_blocks))
            if won and taken <= 0.0 and hp_ratio_left >= 0.999:
                prof.untouchable_wins += 1
            if won and ultimates_used >= 1:
                prof.ult_wins += 1

        perf_total = sum(v for _, v in breakdown)
        self._add_xp(prof, perf_total)

        # Daily / Weekly challenge progress (only from real combat)
        completed_challenges: list[ChallengeDef] = []
        new_cosmetics: list[CosmeticItem] = []

        if active_combat:
            for cdef in CHALLENGES:
                if cdef.char_filter is not None and cdef.char_filter != char_id:
                    continue
                cst = self.challenges[cdef.challenge_id]
                if cst.completed:
                    continue
                delta = 0
                if cdef.challenge_id in ("daily_win_3", "weekly_win_7"):
                    delta = 1 if won else 0
                elif cdef.challenge_id == "daily_hits_20":
                    delta = max(0, hits_landed)
                elif cdef.challenge_id == "daily_ult_5":
                    delta = max(0, ultimates_used)
                elif cdef.challenge_id == "daily_combo_5":
                    delta = max(0, combos_over_5)
                elif cdef.challenge_id == "weekly_dmg_5000":
                    delta = int(max(0.0, damage_dealt))
                elif cdef.challenge_id == "weekly_thor_hammer":
                    delta = 1 if (won and char_id == "thor" and only_hammer_used) else 0
                elif cdef.challenge_id == "weekly_thanos_infinity":
                    delta = 1 if (won and char_id == "thanos" and only_infinity_used) else 0

                if delta > 0:
                    cst.progress = min(cdef.target, cst.progress + delta)
                    if cst.progress >= cdef.target and not cst.reward_claimed:
                        cst.completed = True
                        cst.reward_claimed = True
                        completed_challenges.append(cdef)
                        breakdown.append((f"Challenge: {cdef.name}", cdef.xp_reward))
                        self._add_xp(prof, cdef.xp_reward)
                        if cdef.cosmetic_reward:
                            cos = find_cosmetic_by_id(cdef.cosmetic_reward)
                            if cos is not None:
                                owner_prof = self.profiles[cos.char_id]
                                if cos.cosmetic_id not in owner_prof.unlocked_cosmetics:
                                    owner_prof.unlocked_cosmetics.append(cos.cosmetic_id)
                                    if cos.char_id == char_id:
                                        new_cosmetics.append(cos)

        # Achievements (loop because achievement XP can trigger level-ups -> level achievements!)
        # Only unlock achievements during active real combat matches.
        new_achs: list[Achievement] = []

        def check_achs() -> bool:
            if not active_combat:
                return False
            unlocked_any = False
            for a in ACHIEVEMENTS:
                if a.ach_id in prof.achievements:
                    continue
                if a.scope != "any" and a.scope != char_id:
                    continue
                cur, tgt = prof.achievement_progress(a)
                if cur >= tgt:
                    prof.achievements.append(a.ach_id)
                    new_achs.append(a)
                    breakdown.append((f"Achievement: {a.name}", a.xp_reward))
                    self._add_xp(prof, a.xp_reward)
                    unlocked_any = True
            return unlocked_any

        while check_achs():
            pass

        # Sync level & achievement-linked cosmetics
        new_cosmetics.extend(self._sync_level_cosmetics(prof))

        total_gained = sum(v for _, v in breakdown)
        bonus_xp = max(0, total_gained - base_xp)
        unlocked = unlocks_between(char_id, old_level, prof.level)
        new_lv_rewards = [LEVEL_REWARDS[char_id][lv] for lv in range(old_level + 1, prof.level + 1)]
        new_rank = prof.rank if prof.rank.name != old_rank else None
        new_title = prof.title if prof.title != old_title else None

        self.save()
        return MatchRewardReport(
            char_id=char_id,
            player_id=player_id,
            match_id=match_id or "",
            old_level=old_level,
            new_level=prof.level,
            old_xp=old_xp,
            old_xp_needed=old_xp_needed,
            new_xp=prof.xp,
            new_xp_needed=prof.xp_needed,
            xp_gained=total_gained,
            base_xp=base_xp,
            bonus_xp=bonus_xp,
            breakdown=breakdown,
            unlocked_abilities=unlocked,
            new_cosmetics=new_cosmetics,
            new_achievements=new_achs,
            completed_challenges=completed_challenges,
            new_level_rewards=new_lv_rewards,
            new_rank=new_rank,
            new_title=new_title,
            anti_farm_trimmed=anti_farm_trimmed,
        )
