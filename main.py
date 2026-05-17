import pygame
import sys
import os
import time

os.chdir(os.path.dirname(os.path.abspath(__file__)))

from constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT, RENDER_W, RENDER_H, ZOOM,
    FPS, GAME_TITLE, STATE_MENU, STATE_SETTINGS, STATE_GAME,
)
from sprites import init_sprites, init_player_sprites
from menu import MainMenu
from settings_screen import SettingsScreen
from game import GameSession
from player import Player
from world import generate_world
from save_manager import load_game, world_exists
from world_creation import WorldCreationScreen

STATE_CREATE_WORLD = "create_world"


def main():
    pygame.init()
    pygame.display.set_caption(GAME_TITLE)

    screen      = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    render_surf = pygame.Surface((RENDER_W, RENDER_H))   # game world drawn here
    clock       = pygame.time.Clock()

    init_sprites()
    init_player_sprites()

    state    = STATE_MENU
    menu     = MainMenu(SCREEN_WIDTH, SCREEN_HEIGHT)
    settings = SettingsScreen()
    session: GameSession | None = None
    world_creation_screen: WorldCreationScreen | None = None

    # ── world helpers ─────────────────────────────────────────────────────────

    def start_game(world_name: str):
        nonlocal session
        result = load_game(world_name) if world_exists(world_name) else None
        if result:
            player, world, playtime = result
            session = GameSession(player, world, playtime)
        else:
            world  = generate_world()
            world.name = world_name
            player = Player(float(world.width//2), float(world.height//2))
            session = GameSession(player, world, 0.0)

    def new_game(name: str = None, mode: str = "survival",
                 keep_items: bool = True, seed: int = None):
        nonlocal session
        if name is None:
            name = f"Swiat_{int(time.time()) % 100000}"
        world  = generate_world(seed=seed, game_mode=mode, keep_items=keep_items)
        world.name = name
        player = Player(float(world.width//2), float(world.height//2))
        session = GameSession(player, world, 0.0)

    # ── main loop ─────────────────────────────────────────────────────────────

    running = True
    while running:
        dt  = min(clock.tick(FPS) / 1000.0, 0.05)
        fps = clock.get_fps()

        # ── events ────────────────────────────────────────────────────────────
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                # Save game if in game state before quitting
                if state == STATE_GAME and session:
                    from save_manager import save_game
                    save_game(session.player, session.world, session.playtime)
                running = False

            if state == STATE_MENU:
                menu.handle_event(event)
                action = menu.action
                if action == MainMenu.ACTION_QUIT:
                    running = False
                elif action == MainMenu.ACTION_SETTINGS:
                    settings.reset()
                    state = STATE_SETTINGS
                    menu.reset()
                elif action == MainMenu.ACTION_LOAD:
                    start_game(menu.selected_world)
                    menu.reset()
                    state = STATE_GAME
                elif action == MainMenu.ACTION_NEW_WORLD:
                    # Go to world creation screen instead of creating directly
                    world_creation_screen = WorldCreationScreen(SCREEN_WIDTH, SCREEN_HEIGHT)
                    menu.reset()
                    state = STATE_CREATE_WORLD

            elif state == STATE_CREATE_WORLD and world_creation_screen:
                world_creation_screen.handle_event(event)
                if world_creation_screen.done:
                    result = world_creation_screen.result
                    if result:
                        name, mode, keep_items, seed = result
                        new_game(name=name, mode=mode, keep_items=keep_items, seed=seed)
                        state = STATE_GAME
                    else:
                        state = STATE_MENU
                    world_creation_screen = None

            elif state == STATE_SETTINGS:
                settings.handle_event(event)
                if settings.done:
                    settings.reset()
                    state = STATE_MENU

            elif state == STATE_GAME and session:
                cmd = session.handle_event(event)
                if cmd == STATE_MENU:
                    session = None
                    state   = STATE_MENU
                elif cmd == "quit":
                    if session:
                        from save_manager import save_game
                        save_game(session.player, session.world, session.playtime)
                    running = False

        # ── update ────────────────────────────────────────────────────────────
        if state == STATE_MENU:
            menu.update(dt)
        elif state == STATE_CREATE_WORLD and world_creation_screen:
            world_creation_screen.update(dt)
        elif state == STATE_GAME and session:
            keys = pygame.key.get_pressed()
            session.update(dt, keys)

        # ── draw ──────────────────────────────────────────────────────────────
        screen.fill((0, 0, 0))

        if state == STATE_MENU:
            menu.draw(screen)

        elif state == STATE_CREATE_WORLD and world_creation_screen:
            # Draw menu background behind creation screen
            menu.draw(screen)
            world_creation_screen.draw(screen)

        elif state == STATE_SETTINGS:
            settings.draw(screen)

        elif state == STATE_GAME and session:
            # 1. Render game world to small surface
            render_surf.fill((0, 0, 0))
            session.draw_world(render_surf)
            # 2. Scale ×ZOOM to screen (crisp pixel art)
            pygame.transform.scale(render_surf, (SCREEN_WIDTH, SCREEN_HEIGHT), screen)
            # 3. Draw UI on top at full resolution
            session.draw_ui(screen, fps)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
