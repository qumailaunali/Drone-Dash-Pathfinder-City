"""Base class for game screens (menu, game, settings, tutorial)."""


class Scene:
    def __init__(self, game):
        self.game = game

    def on_enter(self, **kwargs):
        pass

    def handle_event(self, e):
        pass

    def update(self, dt):
        pass

    def draw(self, surf):
        pass
