"""The World: shared gameplay state passed to every entity.

Keystone of the refactor. Holds the per-frame and per-round state that entity
``update``/``draw`` methods read -- ``dt``, ``map_data``,
``enemy_speed_factor`` -- which are migrating out of ``dweller.py``'s module
globals one at a time (commits 7-9).

In this commit the module globals remain the source of truth; ``main()``
builds a ``World`` and passes it to every entity constructor, and entities
store the reference as ``self.world`` but do **not** read it yet. The reads
flip in commits 7-9 (each migration writes the global's value into the World,
swaps the entity read to ``self.world.<field>``, then removes the global).
Threading the reference first -- before any read migrates -- keeps each of
those commits small and the suite green throughout.
"""

from dataclasses import dataclass, field

from time_dweller.rendering.map import MapData, generate_map_data


@dataclass
class World:
  """Shared gameplay state: per-frame dt, the biome map, and the enemy speed
  factor. Mirrors dweller.py's module globals during the refactor."""

  dt: float = 0.0
  map_data: MapData = field(default_factory=generate_map_data)
  enemy_speed_factor: float = 1.0
