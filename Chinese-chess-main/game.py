from time import perf_counter
from pieces import is_color, create_piece, piece_value

SEARCH_INF = 10**9
WIN_SCORE = 100000
AI_LEVELS = {
    'easy': {'depth': 1, 'time_limit': 0.15, 'label': 'Dễ'},
    'medium': {'depth': 3, 'time_limit': 0.8, 'label': 'Trung bình'},
    'hard': {'depth': 5, 'time_limit': 2.0, 'label': 'Khó'},
}

class SearchTimeout(Exception):
    pass

def get_ai_settings(level):
    return AI_LEVELS.get(level, AI_LEVELS['hard'])

def make_move(board, move):
    (x1, y1), (x2, y2) = move
    captured = board[x2][y2]
    board[x2][y2] = board[x1][y1]
    board[x1][y1] = '.'
    return captured

def undo_move(board, move, captured):
    (x1, y1), (x2, y2) = move
    board[x1][y1] = board[x2][y2]
    board[x2][y2] = captured

def generate_pseudo_moves(board, color):
    moves = []
    for i in range(10):
        for j in range(9):
            piece = board[i][j]
            if piece != '.' and is_color(piece, color):
                obj = create_piece(piece, (i, j))
                for move in obj.valid_moves(board):
                    moves.append(((i, j), move))
    return moves

def _king_position(board, color):
    king = 'K' if color == 'red' else 'k'
    for row_index, row in enumerate(board):
        for col_index, piece in enumerate(row):
            if piece == king:
                return row_index, col_index
    return None

def _kings_face_each_other(board):
    red_king = _king_position(board, 'red')
    black_king = _king_position(board, 'black')
    if not red_king or not black_king or red_king[1] != black_king[1]:
        return False

    start = min(red_king[0], black_king[0]) + 1
    end = max(red_king[0], black_king[0])
    return all(board[row][red_king[1]] == '.' for row in range(start, end))

def _piece_attacks(board, piece, start, target):
    start_row, start_col = start
    target_row, target_col = target
    row_delta = target_row - start_row
    col_delta = target_col - start_col
    piece_type = piece.lower()

    if piece_type == 'p':
        forward = -1 if piece.isupper() else 1
        crossed_river = start_row <= 4 if piece.isupper() else start_row >= 5
        return row_delta == forward and (col_delta == 0 or (crossed_river and abs(col_delta) == 1))

    if piece_type == 'n':
        if (abs(row_delta), abs(col_delta)) not in ((2, 1), (1, 2)):
            return False
        leg = (start_row + row_delta // 2, start_col) if abs(row_delta) == 2 else (start_row, start_col + col_delta // 2)
        return board[leg[0]][leg[1]] == '.'

    if piece_type == 'b':
        if abs(row_delta) != 2 or abs(col_delta) != 2:
            return False
        if piece.isupper() and target_row < 5 or piece.islower() and target_row > 4:
            return False
        eye = (start_row + row_delta // 2, start_col + col_delta // 2)
        return board[eye[0]][eye[1]] == '.'

    if piece_type == 'a':
        return abs(row_delta) == 1 and abs(col_delta) == 1 and 3 <= target_col <= 5 and (target_row >= 7 if piece.isupper() else target_row <= 2)

    if piece_type == 'k':
        return abs(row_delta) + abs(col_delta) == 1 and 3 <= target_col <= 5 and (target_row >= 7 if piece.isupper() else target_row <= 2)

    if piece_type in ('r', 'c'):
        if row_delta != 0 and col_delta != 0:
            return False
        step_row = 0 if row_delta == 0 else (1 if row_delta > 0 else -1)
        step_col = 0 if col_delta == 0 else (1 if col_delta > 0 else -1)
        row, col = start_row + step_row, start_col + step_col
        blockers = 0
        while (row, col) != target:
            if board[row][col] != '.':
                blockers += 1
            row += step_row
            col += step_col
        return blockers == (1 if piece_type == 'c' else 0)

    return False

def is_in_check(board, color):
    king_position = _king_position(board, color)
    if king_position is None:
        return True
    if _kings_face_each_other(board):
        return True

    enemy_color = opposite(color)
    for row_index, row in enumerate(board):
        for col_index, piece in enumerate(row):
            if not is_color(piece, enemy_color):
                continue
            if _piece_attacks(board, piece, (row_index, col_index), king_position):
                return True
    return False

def legal_moves_for_piece(board, position):
    row, col = position
    piece = board[row][col]
    if piece == '.':
        return []

    color = 'red' if piece.isupper() else 'black'
    legal_moves = []
    piece_object = create_piece(piece, position)
    for target in piece_object.valid_moves(board):
        move = (position, target)
        captured = make_move(board, move)
        if not is_in_check(board, color):
            legal_moves.append(target)
        undo_move(board, move, captured)
    return legal_moves

def generate_all_moves(board, color):
    moves = []
    for i in range(10):
        for j in range(9):
            if is_color(board[i][j], color):
                for target in legal_moves_for_piece(board, (i, j)):
                    moves.append(((i, j), target))
    return moves

def is_checkmate(board, color):
    return is_in_check(board, color) and not generate_all_moves(board, color)

def is_stalemate(board, color):
    return not is_in_check(board, color) and not generate_all_moves(board, color)

def game_result(board, side_to_move):
    if _king_position(board, 'red') is None:
        return 'black'
    if _king_position(board, 'black') is None:
        return 'red'
    if is_checkmate(board, side_to_move):
        return opposite(side_to_move)
    if is_stalemate(board, side_to_move):
        return 'draw'
    return None

def opposite(color):
    return 'red' if color == 'black' else 'black'

def evaluate_board(board, color):
    score = 0
    for row_index, row in enumerate(board):
        for col_index, piece in enumerate(row):
            if piece == '.':
                continue

            value = piece_value(piece)
            is_friendly = is_color(piece, color)
            direction = 1 if is_friendly else -1
            score += direction * value

            # Reward active pieces, central control and advanced soldiers.
            center_distance = abs(4 - col_index)
            if piece.lower() in ('n', 'c', 'r'):
                score += direction * max(0, 4 - center_distance)
            if piece.lower() == 'p':
                progress = row_index if piece.isupper() else 9 - row_index
                score += direction * (progress * 2)

    return score

# Chọn nước đi tốt nhất (ưu tiên ăn quân giá trị cao)
def best_move(board, color):
    moves = generate_all_moves(board, color)
    if not moves:
        return None
    moves.sort(key=lambda m: piece_value(board[m[1][0]][m[1][1]]), reverse=True)
    return moves[0]

def _move_priority(board, move):
    start, target = move
    captured = board[target[0]][target[1]]
    moving_piece = board[start[0]][start[1]]
    capture_score = piece_value(captured) * 100 if captured != '.' else 0
    attacker_score = piece_value(moving_piece)
    center_score = max(0, 4 - abs(4 - target[1]))
    return capture_score - attacker_score + center_score

def minimax(board, color, depth, max_depth, ai_color='black', alpha=-SEARCH_INF, beta=SEARCH_INF, cache=None, deadline=None):
    if deadline is not None and perf_counter() >= deadline:
        raise SearchTimeout
    if cache is None:
        cache = {}

    state_key = (tuple(tuple(row) for row in board), color, max_depth - depth, ai_color)
    if state_key in cache:
        return cache[state_key]

    ai_king_alive = any('k' in row for row in board) if ai_color == 'black' else any('K' in row for row in board)
    enemy_color = opposite(ai_color)
    enemy_king_alive = any('k' in row for row in board) if enemy_color == 'black' else any('K' in row for row in board)
    if not ai_king_alive:
        return -WIN_SCORE + depth
    if not enemy_king_alive:
        return WIN_SCORE - depth

    moves = generate_all_moves(board, color)
    if not moves:
        if is_in_check(board, color):
            return -WIN_SCORE + depth if color == ai_color else WIN_SCORE - depth
        return 0
    if depth >= max_depth:
        score = evaluate_board(board, ai_color)
        cache[state_key] = score
        return score

    moves.sort(key=lambda move: _move_priority(board, move), reverse=True)
    maximizing = color == ai_color
    next_color = opposite(color)
    if maximizing:
        best_score = -SEARCH_INF
        for move in moves:
            if deadline is not None and perf_counter() >= deadline:
                raise SearchTimeout
            captured = make_move(board, move)
            try:
                score = minimax(board, next_color, depth + 1, max_depth, ai_color, alpha, beta, cache, deadline)
            finally:
                undo_move(board, move, captured)
            best_score = max(best_score, score)
            alpha = max(alpha, best_score)
            if beta <= alpha:
                break
    else:
        best_score = SEARCH_INF
        for move in moves:
            if deadline is not None and perf_counter() >= deadline:
                raise SearchTimeout
            captured = make_move(board, move)
            try:
                score = minimax(board, next_color, depth + 1, max_depth, ai_color, alpha, beta, cache, deadline)
            finally:
                undo_move(board, move, captured)
            best_score = min(best_score, score)
            beta = min(beta, best_score)
            if beta <= alpha:
                break

    cache[state_key] = best_score
    return best_score

def ai_move(board, color='black', depth=5, time_limit=2.0):
    moves = generate_all_moves(board, color)
    if not moves:
        return None
    moves.sort(key=lambda move: _move_priority(board, move), reverse=True)
    best_mv = moves[0]
    deadline = perf_counter() + time_limit if time_limit else None

    # Keep the result from the last fully completed depth.
    for current_depth in range(1, depth + 1):
        completed_move = None
        completed_score = -SEARCH_INF
        cache = {}
        try:
            for move in moves:
                if deadline is not None and perf_counter() >= deadline:
                    raise SearchTimeout
                captured = make_move(board, move)
                try:
                    score = minimax(
                        board, opposite(color), 1, current_depth, color,
                        -SEARCH_INF, SEARCH_INF, cache, deadline
                    )
                finally:
                    undo_move(board, move, captured)
                if score > completed_score:
                    completed_score = score
                    completed_move = move
            if completed_move is not None:
                best_mv = completed_move
            if completed_score >= WIN_SCORE - current_depth:
                break
        except SearchTimeout:
            break
    return best_mv

# Hàm điều khiển theo chế độ chơi
def play_turn(board, mode, current_color, selected_move=None):
    """
    mode = 'ai'  -> Người vs AI (AI điều khiển quân đen)
    mode = 'pvp' -> Người vs Người (cả hai bên do người chơi điều khiển)
    current_color = 'red' hoặc 'black'
    selected_move = nước đi người chơi chọn (nếu có)
    """
    if mode == 'ai':
        if current_color == 'red':
            # Người chơi đi
            if selected_move:
                captured = make_move(board, selected_move)
                return captured
        else:
            # AI đi
            ai_mv = ai_move(board, color='black')
            if ai_mv:
                captured = make_move(board, ai_mv)
                return captured
    elif mode == 'pvp':
        # Người vs Người: cả hai bên đều dùng selected_move
        if selected_move:
            captured = make_move(board, selected_move)
            return captured
    return None
