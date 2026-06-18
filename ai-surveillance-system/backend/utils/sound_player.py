"""
Sound Player: plays an alarm sound asynchronously using pygame mixer.
Falls back gracefully (logs warning, no crash) if audio device unavailable
or alarm file missing -- common in headless/server environments.
"""
import os
import sys
import threading

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.config import ALARM_SOUND_PATH

_mixer_ready = False


def _init_mixer():
    global _mixer_ready
    if _mixer_ready:
        return True
    try:
        import pygame
        pygame.mixer.init()
        _mixer_ready = True
        return True
    except Exception as e:
        print(f"[sound_player] Audio init failed (non-fatal): {e}")
        return False


def play_alarm():
    """Plays the alarm sound in a background thread. No-op if unavailable."""
    def _play():
        if not _init_mixer():
            return
        if not os.path.exists(ALARM_SOUND_PATH):
            print(f"[sound_player] Alarm file not found at {ALARM_SOUND_PATH}")
            return
        try:
            import pygame
            sound = pygame.mixer.Sound(ALARM_SOUND_PATH)
            sound.play()
        except Exception as e:
            print(f"[sound_player] Failed to play alarm: {e}")

    threading.Thread(target=_play, daemon=True).start()
