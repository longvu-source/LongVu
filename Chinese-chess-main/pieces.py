class Piece:
    def __init__(self, color, pos):
        self.color = color  # 'red' hoặc 'black'
        self.pos = pos      # (x,y)

    def valid_moves(self, board):
        raise NotImplementedError

def is_color(piece, color):
    if piece == '.': return False
    if color == 'red':
        return piece.isupper()
    else:
        return piece.islower()

def piece_value(piece):
    values = {'k':1000,'a':20,'b':20,'n':40,'r':90,'c':45,'p':10}
    if piece == '.': return 0
    return values[piece.lower()]

def create_piece(symbol, pos):
    color = 'red' if symbol.isupper() else 'black'
    symbol = symbol.lower()
    if symbol == 'r': return Rook(color,pos)
    if symbol == 'n': return Knight(color,pos)
    if symbol == 'c': return Cannon(color,pos)
    if symbol == 'p': return Pawn(color,pos)
    if symbol == 'k': return King(color,pos)
    if symbol == 'a': return Advisor(color,pos)
    if symbol == 'b': return Bishop(color,pos)

# ----------------------
# Các quân cờ
# ----------------------

class Rook(Piece):
    def valid_moves(self, board):
        moves = []
        x,y = self.pos
        # đi thẳng xuống
        for i in range(x+1,10):
            target = board[i][y]
            if target=='.': moves.append((i,y))
            else:
                if is_color(target,'red')!=(self.color=='red'):
                    moves.append((i,y))
                break
        # đi thẳng lên
        for i in range(x-1,-1,-1):
            target = board[i][y]
            if target=='.': moves.append((i,y))
            else:
                if is_color(target,'red')!=(self.color=='red'):
                    moves.append((i,y))
                break
        # đi sang phải
        for j in range(y+1,9):
            target = board[x][j]
            if target=='.': moves.append((x,j))
            else:
                if is_color(target,'red')!=(self.color=='red'):
                    moves.append((x,j))
                break
        # đi sang trái
        for j in range(y-1,-1,-1):
            target = board[x][j]
            if target=='.': moves.append((x,j))
            else:
                if is_color(target,'red')!=(self.color=='red'):
                    moves.append((x,j))
                break
        return moves

class Knight(Piece):
    def valid_moves(self, board):
        moves = []
        x,y = self.pos
        steps = [(2,1),(2,-1),(-2,1),(-2,-1),(1,2),(1,-2),(-1,2),(-1,-2)]
        for dx,dy in steps:
            nx,ny = x+dx,y+dy
            if 0<=nx<10 and 0<=ny<9:
                # kiểm tra chân ngựa
                if abs(dx)==2 and board[x+dx//2][y] != '.': continue
                if abs(dy)==2 and board[x][y+dy//2] != '.': continue
                target = board[nx][ny]
                if target=='.' or is_color(target,'red')!=(self.color=='red'):
                    moves.append((nx,ny))
        return moves

class Cannon(Piece):
    def valid_moves(self, board):
        moves = []
        x,y = self.pos
        # đi thẳng xuống
        blocked = False
        for i in range(x+1,10):
            target = board[i][y]
            if not blocked:
                if target=='.': moves.append((i,y))
                else: blocked=True
            else:
                if target!='.':
                    if is_color(target,'red')!=(self.color=='red'):
                        moves.append((i,y))
                    break
        # đi thẳng lên
        blocked = False
        for i in range(x-1,-1,-1):
            target = board[i][y]
            if not blocked:
                if target=='.': moves.append((i,y))
                else: blocked=True
            else:
                if target!='.':
                    if is_color(target,'red')!=(self.color=='red'):
                        moves.append((i,y))
                    break
        # đi sang phải
        blocked = False
        for j in range(y+1,9):
            target = board[x][j]
            if not blocked:
                if target=='.': moves.append((x,j))
                else: blocked=True
            else:
                if target!='.':
                    if is_color(target,'red')!=(self.color=='red'):
                        moves.append((x,j))
                    break
        # đi sang trái
        blocked = False
        for j in range(y-1,-1,-1):
            target = board[x][j]
            if not blocked:
                if target=='.': moves.append((x,j))
                else: blocked=True
            else:
                if target!='.':
                    if is_color(target,'red')!=(self.color=='red'):
                        moves.append((x,j))
                    break
        return moves

class Pawn(Piece):
    def valid_moves(self, board):
        moves = []
        x,y = self.pos
        if self.color=='red':
            if x>0:
                target = board[x-1][y]
                if target=='.' or not is_color(target,'red'):
                    moves.append((x-1,y))
            if x<=4: # qua sông
                if y>0:
                    target = board[x][y-1]
                    if target=='.' or not is_color(target,'red'):
                        moves.append((x,y-1))
                if y<8:
                    target = board[x][y+1]
                    if target=='.' or not is_color(target,'red'):
                        moves.append((x,y+1))
        else:
            if x<9:
                target = board[x+1][y]
                if target=='.' or is_color(target,'red'):
                    moves.append((x+1,y))
            if x>=5:
                if y>0:
                    target = board[x][y-1]
                    if target=='.' or is_color(target,'red'):
                        moves.append((x,y-1))
                if y<8:
                    target = board[x][y+1]
                    if target=='.' or is_color(target,'red'):
                        moves.append((x,y+1))
        return moves

class King(Piece):
    def valid_moves(self, board):
        moves = []
        x,y = self.pos
        palace_red = range(7,10)
        palace_black = range(0,3)
        palace_cols = range(3,6)
        steps = [(1,0),(-1,0),(0,1),(0,-1)]
        for dx,dy in steps:
            nx,ny = x+dx,y+dy
            if 0<=nx<10 and 0<=ny<9:
                if self.color=='red' and nx in palace_red and ny in palace_cols:
                    target = board[nx][ny]
                    if target=='.' or not is_color(target,'red'):
                        moves.append((nx,ny))
                if self.color=='black' and nx in palace_black and ny in palace_cols:
                    target = board[nx][ny]
                    if target=='.' or is_color(target,'red'):
                        moves.append((nx,ny))
        return moves

class Advisor(Piece):
    def valid_moves(self, board):
        moves = []
        x,y = self.pos
        palace_red = range(7,10)
        palace_black = range(0,3)
        palace_cols = range(3,6)
        steps = [(1,1),(1,-1),(-1,1),(-1,-1)]
        for dx,dy in steps:
            nx,ny = x+dx,y+dy
            if 0<=nx<10 and 0<=ny<9:
                if self.color=='red' and nx in palace_red and ny in palace_cols:
                    target = board[nx][ny]
                    if target=='.' or not is_color(target,'red'):
                        moves.append((nx,ny))
                if self.color=='black' and nx in palace_black and ny in palace_cols:
                    target = board[nx][ny]
                    if target=='.' or is_color(target,'red'):
                        moves.append((nx,ny))
        return moves

class Bishop(Piece):
    def valid_moves(self, board):
        moves = []
        x,y = self.pos
        steps = [(2,2),(2,-2),(-2,2),(-2,-2)]
        for dx,dy in steps:
            nx,ny = x+dx,y+dy
            if 0<=nx<10 and 0<=ny<9:
                # không được qua sông
                if self.color=='red' and nx<5: continue
                if self.color=='black' and nx>4: continue
                target = board[nx][ny]
                if target == '.' or is_color(target, 'red') != (self.color == 'red'):
                    moves.append((nx, ny))
        return moves