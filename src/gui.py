
import pygame
import sys
import threading
from .board import Board
from .engine import Engine
import queue

# Constants
SCREEN_WIDTH = 640
SCREEN_HEIGHT = 720
BOARD_WIDTH = 560
BOARD_HEIGHT = 640
MARGIN_X = (SCREEN_WIDTH - BOARD_WIDTH) // 2
MARGIN_Y = (SCREEN_HEIGHT - BOARD_HEIGHT) // 2
CELL_SIZE = BOARD_WIDTH // 8
PIECE_RADIUS = CELL_SIZE // 2 - 5

# Colors
BACKGROUND_COLOR = (240, 230, 210)
LINE_COLOR = (0, 0, 0)
RED_COLOR = (255, 0, 0)
BLACK_COLOR = (0, 0, 0)
SELECTED_COLOR = (0, 255, 0)
LAST_MOVE_COLOR = (0, 0, 255)

class ChessGUI:
    def __init__(self, engine_path=None):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Chinese Chess (Xiangqi) - AI")
        self.clock = pygame.time.Clock()
        
        self.board = Board()
        self.engine = None
        if engine_path:
            self.engine = Engine(engine_path)
            self.engine.start()
        
        self.selected_piece = None # (row, col)
        self.valid_moves = [] # List of (row, col)
        self.move_queue = queue.Queue()
        
        # Font for pieces
        self.font = pygame.font.SysFont("SimHei", 32)
        # Fallback if SimHei not found
        if not self.font:
            self.font = pygame.font.SysFont("Arial", 32)
            
        self.game_mode = "pvp" # pvp or pve
        self.player_side = 'w' # Player plays Red
        self.ai_thinking = False
        self.game_over = False
        
        self.pieces_map = {
            'R': '车', 'N': '马', 'B': '相', 'A': '仕', 'K': '帅', 'C': '炮', 'P': '兵',
            'r': '车', 'n': '马', 'b': '象', 'a': '士', 'k': '将', 'c': '炮', 'p': '卒'
        }

    def draw_board(self):
        self.screen.fill(BACKGROUND_COLOR)
        
        # Draw grid lines
        # Horizontal lines
        for i in range(10):
            start_pos = (MARGIN_X, MARGIN_Y + i * CELL_SIZE)
            end_pos = (MARGIN_X + 8 * CELL_SIZE, MARGIN_Y + i * CELL_SIZE)
            pygame.draw.line(self.screen, LINE_COLOR, start_pos, end_pos, 2)
            
        # Vertical lines (interrupted by river)
        for i in range(9):
            # Top half
            start_pos = (MARGIN_X + i * CELL_SIZE, MARGIN_Y)
            end_pos = (MARGIN_X + i * CELL_SIZE, MARGIN_Y + 4 * CELL_SIZE)
            pygame.draw.line(self.screen, LINE_COLOR, start_pos, end_pos, 2)
            
            # Bottom half
            start_pos = (MARGIN_X + i * CELL_SIZE, MARGIN_Y + 5 * CELL_SIZE)
            end_pos = (MARGIN_X + i * CELL_SIZE, MARGIN_Y + 9 * CELL_SIZE)
            pygame.draw.line(self.screen, LINE_COLOR, start_pos, end_pos, 2)
            
        # River boundaries (vertical lines at ends)
        pygame.draw.line(self.screen, LINE_COLOR, (MARGIN_X, MARGIN_Y + 4 * CELL_SIZE), (MARGIN_X, MARGIN_Y + 5 * CELL_SIZE), 2)
        pygame.draw.line(self.screen, LINE_COLOR, (MARGIN_X + 8 * CELL_SIZE, MARGIN_Y + 4 * CELL_SIZE), (MARGIN_X + 8 * CELL_SIZE, MARGIN_Y + 5 * CELL_SIZE), 2)
        
        # Palace diagonals
        # Top (Black)
        pygame.draw.line(self.screen, LINE_COLOR, (MARGIN_X + 3 * CELL_SIZE, MARGIN_Y), (MARGIN_X + 5 * CELL_SIZE, MARGIN_Y + 2 * CELL_SIZE), 2)
        pygame.draw.line(self.screen, LINE_COLOR, (MARGIN_X + 5 * CELL_SIZE, MARGIN_Y), (MARGIN_X + 3 * CELL_SIZE, MARGIN_Y + 2 * CELL_SIZE), 2)
        # Bottom (Red)
        pygame.draw.line(self.screen, LINE_COLOR, (MARGIN_X + 3 * CELL_SIZE, MARGIN_Y + 7 * CELL_SIZE), (MARGIN_X + 5 * CELL_SIZE, MARGIN_Y + 9 * CELL_SIZE), 2)
        pygame.draw.line(self.screen, LINE_COLOR, (MARGIN_X + 5 * CELL_SIZE, MARGIN_Y + 7 * CELL_SIZE), (MARGIN_X + 3 * CELL_SIZE, MARGIN_Y + 9 * CELL_SIZE), 2)
        
        # River Text
        river_font = pygame.font.SysFont("SimHei", 48)
        text_surface = river_font.render("楚 河           汉 界", True, LINE_COLOR)
        text_rect = text_surface.get_rect(center=(SCREEN_WIDTH // 2, MARGIN_Y + 4.5 * CELL_SIZE))
        self.screen.blit(text_surface, text_rect)

    def draw_pieces(self):
        for r in range(10):
            for c in range(9):
                piece = self.board.board[r][c]
                if piece:
                    x = MARGIN_X + c * CELL_SIZE
                    y = MARGIN_Y + (9 - r) * CELL_SIZE # Internal row 0 is bottom, screen y increases downwards
                    # Wait, my board logic: row 0 is bottom (Red), row 9 is top (Black).
                    # Screen: y=0 is top.
                    # So row 9 should be at y=MARGIN_Y
                    # row 0 should be at y=MARGIN_Y + 9*CELL_SIZE
                    
                    # Correction:
                    # y = MARGIN_Y + (9 - r) * CELL_SIZE
                    
                    # Circle
                    color = RED_COLOR if piece.isupper() else BLACK_COLOR
                    pygame.draw.circle(self.screen, (255, 255, 255), (x, y), PIECE_RADIUS)
                    pygame.draw.circle(self.screen, color, (x, y), PIECE_RADIUS, 2)
                    
                    # Text
                    char = self.pieces_map.get(piece, piece)
                    text = self.font.render(char, True, color)
                    text_rect = text.get_rect(center=(x, y))
                    self.screen.blit(text, text_rect)

                    # Selected highlight
                    if self.selected_piece == (r, c):
                        pygame.draw.circle(self.screen, SELECTED_COLOR, (x, y), PIECE_RADIUS + 2, 3)

    def get_cell_from_mouse(self, pos):
        x, y = pos
        # Calculate col
        # x = MARGIN_X + col * CELL_SIZE -> col = (x - MARGIN_X) / CELL_SIZE
        # Needs to be close to the intersection
        
        col = round((x - MARGIN_X) / CELL_SIZE)
        row_screen = round((y - MARGIN_Y) / CELL_SIZE)
        row = 9 - row_screen
        
        if 0 <= col <= 8 and 0 <= row <= 9:
            return row, col
        return None



    def make_move(self, start, end):
        self.board.move_piece(start, end)
        
        # Check for game over (optional simple check)
        
        if self.game_mode == 'pve' and not self.game_over and self.board.turn == 'b':
            self.ai_thinking = True
            threading.Thread(target=self.run_ai_thread).start()

    def run_ai_thread(self):
        if not self.engine:
            return
            
        fen = self.board.get_fen()
        best_move_uci = self.engine.get_best_move(fen, time_limit=2000)
        if best_move_uci:
            self.move_queue.put(best_move_uci)

    def process_ai_move(self):
        try:
            uci_move = self.move_queue.get_nowait()
            start, end = self.board.uci_to_coords(uci_move)
            self.board.move_piece(start, end)
            self.ai_thinking = False
        except queue.Empty:
            pass

    def run(self):
        running = True
        while running:
            self.clock.tick(60)
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    if self.engine:
                        self.engine.stop()
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if not self.ai_thinking:
                        pos = pygame.mouse.get_pos()
                        cell = self.get_cell_from_mouse(pos)
                        if cell:
                            self.handle_click(cell)
            
            self.process_ai_move()
            
            self.screen.fill(BACKGROUND_COLOR)
            self.draw_board()
            self.draw_pieces()
            pygame.display.flip()

        pygame.quit()
        sys.exit()

    def handle_click(self, cell):
        if self.game_over or self.ai_thinking:
            return
            
        r, c = cell
        
        if self.selected_piece:
            # Try to move
            sr, sc = self.selected_piece
            if (sr, sc) == (r, c):
                self.selected_piece = None # Deselect
            else:
                if self.board.is_valid_move((sr, sc), (r, c)):
                    self.make_move((sr, sc), (r, c))
                    self.selected_piece = None
                else:
                    # If clicked on own piece, select it instead
                    piece = self.board.board[r][c]
                    if piece and ((self.board.turn == 'w' and piece.isupper()) or (self.board.turn == 'b' and piece.islower())):
                        self.selected_piece = (r, c)
        else:
            # Select piece
            piece = self.board.board[r][c]
            if piece and ((self.board.turn == 'w' and piece.isupper()) or (self.board.turn == 'b' and piece.islower())):
                self.selected_piece = (r, c)

