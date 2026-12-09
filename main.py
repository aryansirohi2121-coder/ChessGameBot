import pygame
import random
import chess
import sys
from bot import get_best_move

# Config
WIDTH, HEIGHT = 640, 640
DIMENSION = 8
SQ_SIZE = WIDTH // DIMENSION
FPS = 30

LIGHT_COLOR = (238, 238, 210)
DARK_COLOR = (118, 150, 86)
HIGHLIGHT_COLOR = (186, 202, 68)


def load_images():
    """Maps chess pieces to Pygame surface objects."""
    pieces = ['wP', 'wR', 'wN', 'wB', 'wQ', 'wK', 'bP', 'bR', 'bN', 'bB', 'bQ', 'bK']
    images = {}
    for p in pieces:
        # Load your downloaded piece of images here:
        try:
            img = pygame.image.load(f"assets/{p}.png")
            images[p] = pygame.transform.scale(img, (SQ_SIZE, SQ_SIZE))
        except FileNotFoundError:
            # Fallback placeholder font if assets aren't downloaded yet
            surf = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
            font = pygame.font.SysFont('Arial', 32, bold=True)
            text = font.render(p, True, (0, 0, 0) if p[0] == 'b' else (255, 255, 255))
            surf.blit(text, (SQ_SIZE // 4, SQ_SIZE // 4))
            images[p] = surf
    return images


def load_sounds():
    """Loads sound assets for the game."""
    sounds = {}
    try:
        pygame.mixer.init()
    except pygame.error:
        print("Warning: No audio device found. Running without sound.")
        return sounds

    sound_files = ["move", "capture", "check", "game_over"]
    for s in sound_files:
        try:
            sounds[s] = pygame.mixer.Sound(f"assets/sounds/{s}.wav")
        except FileNotFoundError:
            try:
                sounds[s] = pygame.mixer.Sound(f"assets/sounds/{s}.ogg")
            except FileNotFoundError:
                print(f"Warning: Sound file not found: assets/sounds/{s}.(wav|ogg)")
    return sounds


def push_and_play_sound(board, move, sounds):
    """Pushes the move to the board and plays the appropriate sound."""
    is_capture = board.is_capture(move)
    board.push(move)
    
    if not sounds:
        return

    if board.is_game_over():
        if "game_over" in sounds:
            sounds["game_over"].play()
    elif board.is_check():
        if "check" in sounds:
            sounds["check"].play()
    elif is_capture:
        if "capture" in sounds:
            sounds["capture"].play()
    else:
        if "move" in sounds:
            sounds["move"].play()


def draw_board(screen, board, selected_sq):
    for r in range(DIMENSION):
        for c in range(DIMENSION):
            sq = chess.square(c, 7 - r)
            color = LIGHT_COLOR if (r + c) % 2 == 0 else DARK_COLOR
            if sq == selected_sq:
                color = HIGHLIGHT_COLOR
            pygame.draw.rect(screen, color, pygame.Rect(c * SQ_SIZE, r * SQ_SIZE, SQ_SIZE, SQ_SIZE))


def draw_pieces(screen, board, images):
    for sq in chess.SQUARES:
        piece = board.piece_at(sq)
        if piece:
            col = chess.square_file(sq)
            row = 7 - chess.square_rank(sq)
            key = ('w' if piece.color == chess.WHITE else 'b') + piece.symbol().upper()
            screen.blit(images[key], (col * SQ_SIZE, row * SQ_SIZE))


def draw_valid_moves(screen, board, selected_sq):
    """Draws legal move hints (dots for empty squares, rings for captures)."""
    if selected_sq is None:
        return

    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    valid_moves = [m for m in board.legal_moves if m.from_square == selected_sq]
    seen_squares = set()

    for move in valid_moves:
        dest_sq = move.to_square
        if dest_sq in seen_squares:
            continue
        seen_squares.add(dest_sq)

        col = chess.square_file(dest_sq)
        row = 7 - chess.square_rank(dest_sq)
        center_x = col * SQ_SIZE + SQ_SIZE // 2
        center_y = row * SQ_SIZE + SQ_SIZE // 2

        is_capture = board.piece_at(dest_sq) is not None or board.is_en_passant(move)

        if is_capture:
            ring_radius = SQ_SIZE // 2 - 4
            pygame.draw.circle(overlay, (34, 34, 34, 90), (center_x, center_y), ring_radius, width=6)
        else:
            dot_radius = SQ_SIZE // 6
            pygame.draw.circle(overlay, (34, 34, 34, 80), (center_x, center_y), dot_radius)

    screen.blit(overlay, (0, 0))


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Python Chess - [1] Solo PvP | [2] Play vs Bot")
    clock = pygame.time.Clock()

    board = chess.Board()
    images = load_images()
    sounds = load_sounds()

    vs_bot = False  # Toggle with key '2'
    bot_color = chess.BLACK
    selected_sq = None

    running = True
    bot_thinking_started_at = None
    bot_thinking_delay = 0
    while running:
        is_bot_turn = vs_bot and (board.turn == bot_color) and not board.is_game_over()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_1:
                    vs_bot = False
                    pygame.display.set_caption("Mode: 2-Player Pass & Play")
                elif event.key == pygame.K_2:
                    vs_bot = True
                    pygame.display.set_caption("Mode: Playing vs Bot (Black)")
                elif event.key == pygame.K_r:
                    board.reset()
                    selected_sq = None

            elif event.type == pygame.MOUSEBUTTONDOWN and not is_bot_turn and not board.is_game_over():
                x, y = pygame.mouse.get_pos()
                col, row = x // SQ_SIZE, y // SQ_SIZE
                clicked_sq = chess.square(col, 7 - row)

                if selected_sq is None:
                    # Select only pieces belonging to the current side
                    piece = board.piece_at(clicked_sq)
                    if piece and piece.color == board.turn:
                        selected_sq = clicked_sq
                else:
                    # Attempt move or promotion
                    move = chess.Move(selected_sq, clicked_sq)
                    # Auto-promote to Queen for simplicity
                    if chess.Move(selected_sq, clicked_sq, promotion=chess.QUEEN) in board.legal_moves:
                        move = chess.Move(selected_sq, clicked_sq, promotion=chess.QUEEN)

                    if move in board.legal_moves:
                        board.push(move)
                        selected_sq = None
                    else:
                        # If clicking another piece of the current turn, switch selection
                        clicked_piece = board.piece_at(clicked_sq)
                        if clicked_piece and clicked_piece.color == board.turn:
                            selected_sq = clicked_sq
                        else:
                            selected_sq = None

        # Bot Move Execution
        if is_bot_turn:
            current_time = pygame.time.get_ticks()

            # Start a new thinking period when the bot's turn begins
            if bot_thinking_started_at is None:
                bot_thinking_started_at = current_time
                bot_thinking_delay = random.randint(500, 1500)

            # Make the move once the non-blocking delay has elapsed
            elif current_time - bot_thinking_started_at >= bot_thinking_delay:
                bot_move = get_best_move(board, depth=3)

                if bot_move:
                    push_and_play_sound(board, bot_move, sounds)

                bot_thinking_started_at = None
        else:
            bot_thinking_started_at = None

        draw_board(screen, board, selected_sq)
        draw_pieces(screen, board, images)
        draw_valid_moves(screen, board, selected_sq)
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()