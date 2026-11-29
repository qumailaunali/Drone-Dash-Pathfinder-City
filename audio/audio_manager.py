"""Plays music and sound effects, respecting the player's audio settings.
Fails silently (game still runs) if no audio device is available."""
import os
import time
import numpy as np
import pygame
import config as C
from audio import synth

COOLDOWN = {"hover": 0.05, "move": 0.08, "blocked": 0.25}


class AudioManager:
    def __init__(self, settings):
        self.settings = settings
        self.sounds = {}
        self._last = {}
        self.ok = pygame.mixer.get_init() is not None
        if not self.ok:
            return
        freq, _, channels = pygame.mixer.get_init()
        for name, mono in synth.make_sfx().items():
            if freq != synth.SR:
                mono = np.interp(np.linspace(0, len(mono) - 1, int(len(mono) * freq / synth.SR)),
                                 np.arange(len(mono)), mono).astype(np.float32)
            arr = synth.to_int16(mono)
            if channels == 2:
                arr = np.ascontiguousarray(np.column_stack([arr, arr]))
            self.sounds[name] = pygame.sndarray.make_sound(arr)
        if not os.path.exists(C.MUSIC_FILE):
            os.makedirs(C.MUSIC_DIR, exist_ok=True)
            synth.write_wav(C.MUSIC_FILE, synth.make_music())
        pygame.mixer.music.load(C.MUSIC_FILE)
        self._music_started = False

    def play(self, name, vol=1.0):
        s = self.settings
        if not self.ok or s["muted"] or not s["sfx_on"] or name not in self.sounds:
            return
        now = time.monotonic()
        if now - self._last.get(name, 0) < COOLDOWN.get(name, 0.0):
            return
        self._last[name] = now
        snd = self.sounds[name]
        snd.set_volume(s["sfx_volume"] * vol)
        snd.play()

    def apply(self):
        """Call after any audio setting changes."""
        if not self.ok:
            return
        s = self.settings
        pygame.mixer.music.set_volume(s["music_volume"] * 0.75)
        want = s["music_on"] and not s["muted"]
        if want and not self._music_started:
            pygame.mixer.music.play(-1)
            self._music_started = True
        elif want:
            pygame.mixer.music.unpause()
        elif self._music_started:
            pygame.mixer.music.pause()
