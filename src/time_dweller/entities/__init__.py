"""Entity sprites for Time Dweller.

Re-exports the gameplay entity classes from their per-concern modules so
callers can import them from one place (``from time_dweller.entities import
Player, Enemy, ...``). The classes hold a :class:`~time_dweller.world.World`
reference and read shared per-frame/round state off it.
"""

from time_dweller.entities.bullet import Bullet
from time_dweller.entities.enemy import Enemy
from time_dweller.entities.particles import (
  DustParticle,
  Explosion,
  PermanentSplatterMark,
  RippleParticle,
)
from time_dweller.entities.player import Player
from time_dweller.entities.powerups import FireRatePowerUp

__all__ = [
  "Bullet",
  "DustParticle",
  "Enemy",
  "Explosion",
  "FireRatePowerUp",
  "PermanentSplatterMark",
  "Player",
  "RippleParticle",
]
