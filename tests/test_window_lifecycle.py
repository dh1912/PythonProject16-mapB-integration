"""Window close bypasses scene routers and transition input suppression."""
from unittest.mock import Mock

import pygame
import pytest

from main import Game


@pytest.mark.parametrize('alpha', [0, 99, 100, 101, 150, 255])
@pytest.mark.parametrize('scene', ['login', 'map', 'inventory_review', 'quit', 'history_atlas'])
def test_quit_always_stops_game(alpha, scene):
    game = Game.__new__(Game)
    game.running = True
    game.scene = scene
    game.transition_alpha = alpha
    game.handle_event(pygame.event.Event(pygame.QUIT))
    assert game.running is False


@pytest.mark.parametrize('alpha', [101, 150, 255])
@pytest.mark.parametrize('code', [pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_LEFT, pygame.K_d])
def test_transition_blocks_gameplay_keys(alpha, code):
    game = Game.__new__(Game)
    game.running = True
    game.scene = 'map'
    game.transition_alpha = alpha
    game.map_scene = Mock()
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=code, unicode=''))
    game.map_scene.handle_event.assert_not_called()
    assert game.running is True