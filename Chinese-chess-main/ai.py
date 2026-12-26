from game import ai_move as search_ai_move, get_ai_settings

def ai_move(board, level='hard'):
    settings = get_ai_settings(level)
    return search_ai_move(
        board,
        color='black',
        depth=settings['depth'],
        time_limit=settings['time_limit']
    )

