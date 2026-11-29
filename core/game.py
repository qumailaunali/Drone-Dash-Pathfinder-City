"""Game loop + scene manager. Owns window, clock, settings and audio."""
import pygame
import config as C
from config import PAL
from core.settings import Settings
from gui import font
from gui.effects import Transition, SkyBackground, crt_overlay


class Game:
    def __init__(self):
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        flags = pygame.SCALED | pygame.RESIZABLE
        try:
            self.screen = pygame.display.set_mode((C.SCREEN_W, C.SCREEN_H), flags, vsync=1)
        except pygame.error:
            self.screen = pygame.display.set_mode((C.SCREEN_W, C.SCREEN_H), flags)
        pygame.display.set_caption(C.TITLE)
        self.clock = pygame.time.Clock()
        self.time = 0.0
        self.settings = Settings()
        self._loading()
        from audio.audio_manager import AudioManager
        self.audio = AudioManager(self.settings)
        from gui.sprites import drone
        pygame.display.set_icon(drone(C.DRONE_SKINS[0][1], 1))
        self.background = SkyBackground()
        self.crt = crt_overlay()
        from gui.main_menu import MainMenu
        from gui.game_screen import GameScene
        from gui.settings_screen import SettingsScene
        from gui.tutorial_screen import TutorialScene
        from gui.classroom import ClassroomScene
        self.scenes = {"menu": MainMenu(self), "game": GameScene(self),
                       "settings": SettingsScene(self), "tutorial": TutorialScene(self),
                       "classroom": ClassroomScene(self)}
        self.scene = self.scenes["menu"]
        self.scene.on_enter()
        self.transition = None
        self.running = True
        self.audio.apply()

    def _loading(self):
        self.screen.fill(PAL.NAVY)
        font.draw(self.screen, "LOADING...", (C.SCREEN_W // 2, C.SCREEN_H // 2), 4, PAL.YELLOW, "center")
        pygame.display.flip()

    def change_scene(self, name, **kwargs):
        if self.transition:
            return
        self.audio.play("swoosh")

        def switch():
            self.scene = self.scenes[name]
            self.scene.on_enter(**kwargs)
        self.transition = Transition(switch)

    def quit(self):
        self.running = False

    def run(self):
        while self.running:
            dt = min(self.clock.tick(C.FPS) / 1000.0, C.MAX_DT)
            self.time += dt
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    self.running = False
                elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                elif not self.transition:
                    self.scene.handle_event(e)
            self.background.update(dt)
            self.scene.update(dt)
            self.scene.draw(self.screen)
            if self.transition:
                self.transition.update(dt)
                self.transition.draw(self.screen)
                if self.transition.done:
                    self.transition = None
            if self.settings["crt"]:
                self.screen.blit(self.crt, (0, 0))
            pygame.display.flip()
        self.settings.save()
        pygame.quit()
