"""The game loop: clock, dt, event pump, and state dispatch.

:class:`GameLoop` owns the per-frame mechanics -- the clock tick, dt, the event
pump, and ``display.flip()`` -- and dispatches each frame to the current
:class:`time_dweller.state.State`. It holds no game logic itself; that lives on
the state objects.

``tick(events=None)`` processes a single frame. Passing ``events`` injects them
instead of reading :func:`pygame.event.get` -- the seam the headless sim (and,
later, the integration tests) uses to drive the loop frame-by-frame under the
SDL dummy drivers. ``run`` loops ``tick`` until the context's ``running`` flag
clears.

Event-driven state transitions (returned by ``handle_event``) are applied
immediately, before this frame's ``update``/``draw``; the logic-driven
transition (returned by ``update``, i.e. the player dying) is applied after
``draw`` so the death frame still renders the playing scene. Both match the
legacy mid-loop ``game_state`` reassignment that this loop replaced.
"""

from __future__ import annotations

import pygame

from time_dweller.config import FPS
from time_dweller.state import FSMContext, State


class GameLoop:
  """Drive the state FSM one frame at a time until the context stops running."""

  def __init__(self, ctx: FSMContext, screen: pygame.Surface, clock: pygame.time.Clock,
               initial_state: State) -> None:
    self.ctx = ctx
    self.screen = screen
    self.clock = clock
    self.state = initial_state

  def tick(self, events: list[pygame.event.Event] | None = None) -> None:
    """Process one frame: clock/dt, events, update, draw, flip.

    If ``events`` is None, read :func:`pygame.event.get`; otherwise use the
    injected list (the test/sim seam).
    """
    dt = self.clock.tick(FPS) / 1000.0
    if dt == 0:
      dt = 1 / FPS
    self.ctx.world.dt = dt

    current_time_ms = pygame.time.get_ticks()
    mouse_pos = pygame.mouse.get_pos()

    self.state.begin_frame()

    # Event-driven transitions apply immediately (before update/draw).
    frame_events = events if events is not None else pygame.event.get()
    for event in frame_events:
      if event.type == pygame.QUIT:
        self.ctx.running = False
        continue
      nxt = self.state.handle_event(event, mouse_pos, current_time_ms)
      if nxt is not None:
        self.state = nxt
        self.state.on_enter(current_time_ms)

    # Logic-driven transitions (player death) apply AFTER draw.
    pending = self.state.update(dt, current_time_ms, mouse_pos)
    self.state.draw(self.screen, mouse_pos, current_time_ms)
    if pending is not None:
      self.state = pending
      self.state.on_enter(current_time_ms)

    pygame.display.flip()

  def run(self) -> None:
    """Enter the initial state, then tick until the context's running flag clears."""
    self.state.on_enter(pygame.time.get_ticks())
    while self.ctx.running:
      self.tick()
