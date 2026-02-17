
class Board:
    def __init__(self):
        self.board = [[None for _ in range(9)] for _ in range(10)]
        self.turn = 'w'  # 'w' for Red, 'b' for Black
        self.full_move_number = 1
        self.half_move_clock = 0
        self.reset_board()

    def reset_board(self):
        # Standard starting position
        # Red is at the bottom (rows 0-4), Black is at the top (rows 5-9)
        # However, FEN usually describes from Rank 9 down to Rank 0.
        # Let's use internal representation: board[row][col]
        # row 0 is bottom, row 9 is top.
        
        fen = "rnbakabnr/9/1c5c1/p1p1p1p1p/9/9/P1P1P1P1P/1C5C1/9/RNBAKABNR w - - 0 1"
        self.parse_fen(fen)

    def parse_fen(self, fen):
        parts = fen.split()
        position = parts[0]
        turn = parts[1]
        
        rows = position.split('/')
        self.board = [[None for _ in range(9)] for _ in range(10)]
        
        for r_idx, row_str in enumerate(rows):
            # FEN starts from rank 9 (top) down to rank 0 (bottom)
            row = 9 - r_idx
            col = 0
            for char in row_str:
                if char.isdigit():
                    col += int(char)
                else:
                    self.board[row][col] = char
                    col += 1
        
        self.turn = turn
        # Additional FEN parts can be parsed if needed (castling rights, en passant don't exist in Xiangqi)

    def get_fen(self):
        fen_rows = []
        for r in range(9, -1, -1):
            empty_count = 0
            row_str = ""
            for c in range(9):
                piece = self.board[r][c]
                if piece is None:
                    empty_count += 1
                else:
                    if empty_count > 0:
                        row_str += str(empty_count)
                        empty_count = 0
                    row_str += piece
            if empty_count > 0:
                row_str += str(empty_count)
            fen_rows.append(row_str)
            
        return "/".join(fen_rows) + f" {self.turn} - - 0 1"

    def move_piece(self, start_pos, end_pos):
        # start_pos and end_pos are tuples (row, col)
        sr, sc = start_pos
        er, ec = end_pos
        
        piece = self.board[sr][sc]
        self.board[er][ec] = piece
        self.board[sr][sc] = None
        
        self.turn = 'b' if self.turn == 'w' else 'w'

    def is_valid_move(self, start_pos, end_pos):
        sr, sc = start_pos
        er, ec = end_pos
        
        # 1. Bounds check
        if not (0 <= sr < 10 and 0 <= sc < 9 and 0 <= er < 10 and 0 <= ec < 9):
            return False
            
        piece = self.board[sr][sc]
        if piece is None:
            return False
            
        # 2. Turn check
        if (self.turn == 'w' and piece.islower()) or (self.turn == 'b' and piece.isupper()):
            return False
            
        target = self.board[er][ec]
        
        # 3. Capture own piece check
        if target is not None:
            if (piece.isupper() and target.isupper()) or (piece.islower() and target.islower()):
                return False

        piece_type = piece.upper()
        dr = er - sr
        dc = ec - sc
        abs_dr = abs(dr)
        abs_dc = abs(dc)
        
        # Helper: check path is clear (for R and C)
        def count_obstacles(r1, c1, r2, c2):
            count = 0
            if r1 == r2:
                step = 1 if c2 > c1 else -1
                for c in range(c1 + step, c2, step):
                    if self.board[r1][c] is not None:
                        count += 1
            elif c1 == c2:
                step = 1 if r2 > r1 else -1
                for r in range(r1 + step, r2, step):
                    if self.board[r][c1] is not None:
                        count += 1
            return count

        # 4. Piece specific rules
        if piece_type == 'K': # King / General
            # Must be in palace
            # Red Palace: rows 0-2, cols 3-5
            # Black Palace: rows 7-9, cols 3-5
            in_palace = False
            if piece.isupper(): # Red
                if 0 <= er <= 2 and 3 <= ec <= 5:
                    in_palace = True
            else: # Black
                if 7 <= er <= 9 and 3 <= ec <= 5:
                    in_palace = True
            
            if not in_palace:
                return False
                
            # 1 step orthogonal
            return (abs_dr + abs_dc) == 1

        elif piece_type == 'A': # Advisor
            # Palace check
            in_palace = False
            if piece.isupper():
                if 0 <= er <= 2 and 3 <= ec <= 5:
                    in_palace = True
            else:
                if 7 <= er <= 9 and 3 <= ec <= 5:
                    in_palace = True
            if not in_palace:
                return False
            
            # 1 step diagonal
            return abs_dr == 1 and abs_dc == 1

        elif piece_type == 'B': # Elephant / Bishop
            # Cannot cross river
            # Red: 0-4, Black: 5-9
            if piece.isupper():
                if er > 4: return False
            else:
                if er < 5: return False
                
            # 2 steps diagonal
            if not (abs_dr == 2 and abs_dc == 2):
                return False
                
            # Blocking eye
            eye_r = (sr + er) // 2
            eye_c = (sc + ec) // 2
            if self.board[eye_r][eye_c] is not None:
                return False
            return True

        elif piece_type == 'N': # Horse / Knight
            # L-shape: 2+1
            if not ((abs_dr == 2 and abs_dc == 1) or (abs_dr == 1 and abs_dc == 2)):
                return False
            
            # Blocking leg
            if abs_dr == 2:
                leg_r = sr + (1 if dr > 0 else -1)
                leg_c = sc
            else:
                leg_r = sr
                leg_c = sc + (1 if dc > 0 else -1)
                
            if self.board[leg_r][leg_c] is not None:
                return False
            return True

        elif piece_type == 'R': # Rook
            if not (dr == 0 or dc == 0):
                return False
            if count_obstacles(sr, sc, er, ec) > 0:
                return False
            return True

        elif piece_type == 'C': # Cannon
            if not (dr == 0 or dc == 0):
                return False
            obstacles = count_obstacles(sr, sc, er, ec)
            if target is None:
                # Move: need 0 obstacles
                if obstacles > 0: return False
            else:
                # Capture: need exactly 1 obstacle (the screen)
                if obstacles != 1: return False
            return True

        elif piece_type == 'P': # Pawn
            # Move forward 1 step
            # After river, can move sideways 1 step
            
            if piece.isupper(): # Red (moves up, row increases)
                if dr < 0: return False # Cannot move backward
                if dr > 1: return False # Max 1 step forward
                if dr == 1 and abs_dc > 0: return False # Cannot move diagonal
                
                if sr <= 4: # Not crossed river
                    if dr == 0: return False # Cannot move sideways
                else: # Crossed river
                    if abs_dc > 1: return False # Max 1 step sideways
                    if dr == 0 and abs_dc == 0: return False
                    if dr == 1 and abs_dc == 1: return False # No diagonal
                    
            else: # Black (moves down, row decreases)
                if dr > 0: return False
                if dr < -1: return False
                if dr == -1 and abs_dc > 0: return False
                
                if sr >= 5: # Not crossed river
                    if dr == 0: return False
                else: # Crossed river
                    if abs_dc > 1: return False
                    if dr == 0 and abs_dc == 0: return False
                    if dr == -1 and abs_dc == 1: return False

            return True

        return False

    def get_piece_at(self, row, col):
        if 0 <= row < 10 and 0 <= col < 9:
            return self.board[row][col]
        return None

    def uci_to_coords(self, uci_move):
        # uci_move: e.g., "h2e2"
        # Files: a-i (0-8)
        # Ranks: 0-9
        
        files = 'abcdefghi'
        
        sc = files.index(uci_move[0])
        sr = int(uci_move[1])
        ec = files.index(uci_move[2])
        er = int(uci_move[3])
        
        return (sr, sc), (er, ec)

    def coords_to_uci(self, start_pos, end_pos):
        files = 'abcdefghi'
        sr, sc = start_pos
        er, ec = end_pos
        return f"{files[sc]}{sr}{files[ec]}{er}"
