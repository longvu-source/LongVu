import os
import queue
import sys
import threading
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame
from board import init_board
from game import ai_move as engine_ai_move, game_result, get_ai_settings, legal_moves_for_piece, make_move
from history import save_match

CELL_SIZE = 60
ROWS, COLS = 10, 9
WIDTH, HEIGHT = COLS * CELL_SIZE, ROWS * CELL_SIZE
SIDE_PANEL_WIDTH = 320
SCREEN_WIDTH = WIDTH + SIDE_PANEL_WIDTH

# Bảng ánh xạ ký tự sang chữ Hán
PIECE_SYMBOLS = {
    'r': '車', 'n': '馬', 'b': '象', 'a': '士', 'k': '將', 'c': '炮', 'p': '卒',
    'R': '俥', 'N': '傌', 'B': '相', 'A': '仕', 'K': '帥', 'C': '炮', 'P': '兵'
}
PIECE_NAMES = {
    'r': "Xe", 'n': "Mã", 'b': "Tượng", 'a': "Sĩ", 'k': "Tướng", 'c': "Pháo", 'p': "Tốt"
}


def fit_text(font, text, max_width):
    if font.size(text)[0] <= max_width:
        return text

    ellipsis = "..."
    while text and font.size(text + ellipsis)[0] > max_width:
        text = text[:-1]
    return text + ellipsis if text else ""


def format_move(move_number, color, piece, start, target, captured='.'):
    side = "Đỏ" if color == "red" else "Đen"
    piece_name = PIECE_NAMES[piece.lower()]
    source = f"{chr(97 + start[1])}{10 - start[0]}"
    destination = f"{chr(97 + target[1])}{10 - target[0]}"
    separator = " x " if captured != '.' else " → "
    return f"{move_number:02d}  {side}  {piece_name}  {source}{separator}{destination}"

def calculate_ai_move(board, result_queue, difficulty='hard'):
    settings = get_ai_settings(difficulty)
    result_queue.put(engine_ai_move(
        board,
        color='black',
        depth=settings['depth'],
        time_limit=settings['time_limit']
    ))

def get_turn_status(current_color):
    return {
        'red': 'Suy nghĩ' if current_color == 'red' else 'Xong',
        'black': 'Suy nghĩ' if current_color == 'black' else 'Xong',
    }


def show_game_result(screen, result, username, opponent_name):
    winner = username if result == 'red' else opponent_name if result == 'black' else 'Hòa'
    save_match(username, opponent_name, winner)
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((15, 17, 15, 155))
    screen.blit(overlay, (0, 0))

    card = pygame.Rect(46, HEIGHT // 2 - 78, WIDTH - 92, 156)
    pygame.draw.rect(screen, (39, 35, 29), card, border_radius=16)
    pygame.draw.rect(screen, (205, 159, 83), card, 2, border_radius=16)

    title_font = pygame.font.SysFont("Segoe UI", 34, bold=True)
    detail_font = pygame.font.SysFont("Segoe UI", 20)
    result_text = "HÒA CỜ" if result == 'draw' else "CHIẾN THẮNG"
    detail_text = "Hai bên bất phân thắng bại" if result == 'draw' else f"{winner} đã thắng ván cờ"
    title_surface = title_font.render(result_text, True, (239, 205, 139))
    detail_surface = detail_font.render(
        fit_text(detail_font, detail_text, card.width - 40), True, (239, 229, 207)
    )
    screen.blit(title_surface, title_surface.get_rect(center=(card.centerx, card.y + 55)))
    screen.blit(detail_surface, detail_surface.get_rect(center=(card.centerx, card.y + 105)))
    pygame.display.flip()
    pygame.time.wait(3000)


def sidebar_buttons():
    button_x = WIDTH + 28
    button_width = SIDE_PANEL_WIDTH - 56
    return {
        "undo": pygame.Rect(button_x, 470, button_width, 34),
        "restart": pygame.Rect(button_x, 514, button_width, 34),
        "exit": pygame.Rect(button_x, 558, button_width, 34),
    }


def draw_sidebar(screen, mode, username, opponent_name, current_color,
                 ai_thinking, move_log, can_undo):
    panel_x = WIDTH
    panel_width = SIDE_PANEL_WIDTH
    screen.fill((28, 31, 29), (panel_x, 0, panel_width, HEIGHT))
    pygame.draw.line(screen, (104, 76, 45), (panel_x, 0), (panel_x, HEIGHT), 2)

    left = panel_x + 18
    text_color = (239, 229, 207)
    muted_color = (172, 163, 143)
    title_font = pygame.font.SysFont("Segoe UI", 24, bold=True)
    label_font = pygame.font.SysFont("Segoe UI", 14, bold=True)
    body_font = pygame.font.SysFont("Segoe UI", 16)
    small_font = pygame.font.SysFont("Segoe UI", 14)

    title = title_font.render("CỜ TƯỚNG", True, (224, 181, 107))
    screen.blit(title, (left, 18))
    mode_label = "ĐẤU VỚI MÁY" if mode == "ai" else "HAI NGƯỜI CHƠI"
    screen.blit(label_font.render(mode_label, True, muted_color), (left, 49))
    pygame.draw.line(screen, (77, 70, 57), (left, 75), (panel_x + panel_width - 18, 75), 1)

    players = (
        ("ĐỎ", username, "red"),
        ("ĐEN", opponent_name, "black"),
    )
    for index, (side_label, player_name, color) in enumerate(players):
        card_y = 88 + index * 66
        active = current_color == color
        card = pygame.Rect(left, card_y, panel_width - 36, 54)
        pygame.draw.rect(screen, (57, 43, 34) if active else (39, 42, 39), card, border_radius=9)
        pygame.draw.rect(
            screen, (205, 159, 83) if active else (75, 74, 65),
            card, 1, border_radius=9
        )
        disc = (202, 35, 29) if color == "red" else (22, 22, 20)
        pygame.draw.circle(screen, disc, (card.x + 20, card.centery), 8)
        screen.blit(label_font.render(side_label, True, muted_color), (card.x + 36, card.y + 7))
        name_width = card.width - 48
        shown_name = fit_text(body_font, player_name, name_width)
        screen.blit(body_font.render(shown_name, True, text_color), (card.x + 36, card.y + 25))
        if active:
            status = "ĐANG NGHĨ..." if ai_thinking else "ĐẾN LƯỢT"
            status_text = small_font.render(status, True, (224, 181, 107))
            screen.blit(status_text, (card.right - status_text.get_width() - 10, card.y + 8))

    screen.blit(label_font.render("DIỄN BIẾN VÁN", True, (224, 181, 107)), (left, 238))
    pygame.draw.line(screen, (77, 70, 57), (left, 260), (panel_x + panel_width - 18, 260), 1)
    if not move_log:
        empty_text = small_font.render("Các nước đi sẽ hiện ở đây", True, muted_color)
        screen.blit(empty_text, (left, 277))
    else:
        for index, entry in enumerate(move_log[-8:]):
            color = text_color if index % 2 == 0 else muted_color
            shown_entry = fit_text(small_font, entry, panel_width - 36)
            screen.blit(small_font.render(shown_entry, True, color), (left, 271 + index * 22))

    buttons = sidebar_buttons()
    for key, label in (("undo", "HOÀN TÁC NƯỚC ĐI"), ("restart", "VÁN MỚI"), ("exit", "THOÁT VÁN")):
        button = buttons[key]
        enabled = can_undo if key == "undo" else not ai_thinking if key == "restart" else True
        bg = (108, 76, 42) if enabled else (50, 50, 46)
        fg = text_color if enabled else (128, 124, 113)
        pygame.draw.rect(screen, bg, button, border_radius=8)
        pygame.draw.rect(screen, (167, 126, 68), button, 1, border_radius=8)
        button_text = label_font.render(label, True, fg)
        screen.blit(button_text, button_text.get_rect(center=button.center))


def draw_board(screen, board, font_han, selected=None, valid_moves=None):
    if valid_moves is None:
        valid_moves = []
    screen.fill((204, 164, 94))
    board_rect = pygame.Rect(4, 4, WIDTH - 8, HEIGHT - 8)
    pygame.draw.rect(screen, (244, 218, 164), board_rect, border_radius=10)
    pygame.draw.rect(screen, (137, 83, 36), board_rect, 2, border_radius=10)

    # Light wood grain matches the warm paper-and-wood board in the reference.
    for grain in range(12, WIDTH - 12, 22):
        pygame.draw.line(screen, (235, 201, 139), (grain, 10), (grain + 16, HEIGHT - 10), 1)

    # Vẽ đường dọc
    for j in range(COLS):
        start_x = j * CELL_SIZE + CELL_SIZE//2
        pygame.draw.line(screen, (97, 61, 31), (start_x, CELL_SIZE//2), (start_x, 4 * CELL_SIZE + CELL_SIZE//2), 2)
        pygame.draw.line(screen, (97, 61, 31), (start_x, 5 * CELL_SIZE + CELL_SIZE//2), (start_x, HEIGHT - CELL_SIZE//2), 2)

    # Vẽ đường ngang
    for i in range(ROWS):
        start_y = i * CELL_SIZE + CELL_SIZE//2
        pygame.draw.line(screen, (97, 61, 31), (CELL_SIZE//2, start_y), (WIDTH - CELL_SIZE//2, start_y), 2)

    # Vẽ đường chéo trong cung Tướng/Sĩ
    # Cung đen
    pygame.draw.line(screen, (97, 61, 31),
                     (3*CELL_SIZE + CELL_SIZE//2, 0*CELL_SIZE + CELL_SIZE//2),
                     (5*CELL_SIZE + CELL_SIZE//2, 2*CELL_SIZE + CELL_SIZE//2), 1)
    pygame.draw.line(screen, (97, 61, 31),
                     (5*CELL_SIZE + CELL_SIZE//2, 0*CELL_SIZE + CELL_SIZE//2),
                     (3*CELL_SIZE + CELL_SIZE//2, 2*CELL_SIZE + CELL_SIZE//2), 1)
    # Cung đỏ
    pygame.draw.line(screen, (97, 61, 31),
                     (3*CELL_SIZE + CELL_SIZE//2, 7*CELL_SIZE + CELL_SIZE//2),
                     (5*CELL_SIZE + CELL_SIZE//2, 9*CELL_SIZE + CELL_SIZE//2), 1)
    pygame.draw.line(screen, (97, 61, 31),
                     (5*CELL_SIZE + CELL_SIZE//2, 7*CELL_SIZE + CELL_SIZE//2),
                     (3*CELL_SIZE + CELL_SIZE//2, 9*CELL_SIZE + CELL_SIZE//2), 1)

    # Vẽ chữ "楚河 漢界"
    text1 = font_han.render("楚河", True, (38, 28, 18))
    text2 = font_han.render("漢界", True, (38, 28, 18))
    river_y = 4 * CELL_SIZE + CELL_SIZE
    screen.blit(text1, text1.get_rect(center=(CELL_SIZE * 2 + 10, river_y)))
    screen.blit(text2, text2.get_rect(center=(CELL_SIZE * 6 + 10, river_y)))

    # Vẽ quân cờ hình tròn
    for i in range(ROWS):
        for j in range(COLS):
            piece = board[i][j]
            if piece in PIECE_SYMBOLS:
                center_x = j*CELL_SIZE + CELL_SIZE//2
                center_y = i*CELL_SIZE + CELL_SIZE//2

                # Red and black lacquer discs with ivory Han characters.
                if piece.isupper():
                    circle_color = (202, 18, 18)
                    text_color = (255, 244, 218)
                    outline_color = (134, 8, 8)
                else:
                    circle_color = (25, 23, 20)
                    text_color = (247, 237, 211)
                    outline_color = (5, 5, 4)
                radius = CELL_SIZE//2 - 3
                pygame.draw.circle(screen, (99, 58, 28), (center_x + 2, center_y + 3), radius)
                pygame.draw.circle(screen, circle_color, (center_x, center_y), radius)
                pygame.draw.circle(screen, (245, 218, 164), (center_x, center_y), radius - 4, 2)
                pygame.draw.circle(screen, outline_color, (center_x, center_y), radius - 6, 1)

                # Vẽ chữ Hán căn giữa
                text = font_han.render(PIECE_SYMBOLS[piece], True, text_color)
                text_rect = text.get_rect(center=(center_x, center_y))
                screen.blit(text, text_rect)
                # Highlight quân được chọn
                if selected == (i, j):
                    pygame.draw.circle(screen, (40, 139, 68), (center_x, center_y), radius + 3, 3)

    # Mark every legal destination after drawing the pieces so captures are visible too.
    for move_row, move_col in valid_moves:
        center_x = move_col * CELL_SIZE + CELL_SIZE//2
        center_y = move_row * CELL_SIZE + CELL_SIZE//2
        if board[move_row][move_col] == '.':
            pygame.draw.circle(screen, (56, 123, 57), (center_x, center_y), 6)
        else:
            pygame.draw.circle(screen, (201, 70, 35), (center_x, center_y), CELL_SIZE//2 - 1, 3)
            pygame.draw.circle(screen, (255, 213, 112), (center_x, center_y), CELL_SIZE//2 - 5, 1)


def main(mode="ai", username="Người chơi", difficulty="hard"):
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, HEIGHT))
    pygame.display.set_caption(f"CỜ TƯỚNG // {mode.upper()}")

    # Khởi tạo font sau khi pygame.init()
    try:
        font_han = pygame.font.Font("C:\\Windows\\Fonts\\simhei.ttf", 40)
    except:
        font_han = pygame.font.Font("C:\\Windows\\Fonts\\msyh.ttc", 40)

    board = init_board()
    running = True
    selected = None
    valid_moves = []
    history = []  # lưu trạng thái trước mỗi lượt hoàn chỉnh
    move_log = []
    current_color = 'red'
    opponent_name = f"AI - {get_ai_settings(difficulty)['label']}" if mode == "ai" else "Người chơi 2"
    ai_result_queue = queue.Queue()
    ai_thinking = False
    clock = pygame.time.Clock()

    while running:
        if mode == "ai" and ai_thinking:
            try:
                ai_mv = ai_result_queue.get_nowait()
            except queue.Empty:
                ai_mv = None
            else:
                ai_thinking = False
                pygame.display.set_caption("CỜ TƯỚNG // AI SẴN SÀNG")
                if ai_mv:
                    captured_piece = board[ai_mv[1][0]][ai_mv[1][1]]
                    make_move(board, ai_mv)
                    piece = board[ai_mv[1][0]][ai_mv[1][1]]
                    move_log.append(format_move(
                        len(move_log) + 1, "black", piece, ai_mv[0], ai_mv[1], captured_piece
                    ))
                    current_color = 'red'
                    result = game_result(board, 'red')
                    if result:
                        show_game_result(screen, result, username, opponent_name)
                        running = False
                        continue

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                undo_requested = event.key == pygame.K_u or (
                    event.key == pygame.K_z and event.mod & pygame.KMOD_CTRL
                )
                if undo_requested and not ai_thinking:
                    if history:
                        board, current_color, previous_log_length = history.pop()
                        del move_log[previous_log_length:]
                        selected = None
                        valid_moves = []
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if ai_thinking:
                    continue
                x, y = event.pos
                if x >= WIDTH:
                    for action, button in sidebar_buttons().items():
                        if not button.collidepoint(event.pos):
                            continue
                        if action == "undo" and history:
                            board, current_color, previous_log_length = history.pop()
                            del move_log[previous_log_length:]
                            selected = None
                            valid_moves = []
                        elif action == "restart":
                            board = init_board()
                            history.clear()
                            move_log.clear()
                            current_color = 'red'
                            selected = None
                            valid_moves = []
                        elif action == "exit":
                            running = False
                    continue
                if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
                    continue
                row, col = y // CELL_SIZE, x // CELL_SIZE
                if selected is None:
                    can_select = board[row][col] != '.' and (
                        board[row][col].isupper() if mode == "ai" else
                        (board[row][col].isupper() if current_color == 'red' else board[row][col].islower())
                    )
                    if can_select:
                        selected = (row, col)
                        piece = board[row][col]
                        valid_moves = legal_moves_for_piece(board, selected)
                else:
                    if (row, col) in valid_moves:
                        # Người chơi đi
                        history.append(([r[:] for r in board], current_color, len(move_log)))
                        move = (selected, (row, col))
                        moving_piece = board[selected[0]][selected[1]]
                        captured_piece = make_move(board, move)
                        move_log.append(format_move(
                            len(move_log) + 1, current_color, moving_piece,
                            selected, (row, col), captured_piece
                        ))

                        next_color = 'black' if mode == "ai" else ('black' if current_color == 'red' else 'red')
                        result = game_result(board, next_color)
                        if result:
                            show_game_result(screen, result, username, opponent_name)
                            running = False
                            continue

                        if mode == "ai":
                            snapshot = [row[:] for row in board]
                            ai_thinking = True
                            current_color = 'black'
                            pygame.display.set_caption("CỜ TƯỚNG // AI ĐANG SUY NGHĨ...")
                            threading.Thread(
                                target=calculate_ai_move,
                                args=(snapshot, ai_result_queue, difficulty),
                                daemon=True
                            ).start()
                        else:
                            current_color = 'black' if current_color == 'red' else 'red'

                    selected = None
                    valid_moves = []

        draw_board(screen, board, font_han, selected, valid_moves)
        draw_sidebar(
            screen, mode, username, opponent_name, current_color,
            ai_thinking, move_log, bool(history) and not ai_thinking
        )
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    selected_mode = sys.argv[1] if len(sys.argv) > 1 else "ai"
    selected_user = sys.argv[2] if len(sys.argv) > 2 else "Người chơi"
    selected_difficulty = sys.argv[3] if len(sys.argv) > 3 else "hard"
    main(
        selected_mode if selected_mode in ("ai", "pvp") else "ai",
        selected_user,
        selected_difficulty if selected_difficulty in ("easy", "medium", "hard") else "hard"
    )
