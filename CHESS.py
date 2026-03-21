import tkinter as tk
from tkinter import simpledialog, messagebox, filedialog
import random, time, json, copy, threading, math
from collections import Counter

# ---------- PIECE DEFINITIONS ----------
PIECE_UNICODE = {
    'bR': '♜', 'bN': '♞', 'bB': '♝', 'bQ': '♛', 'bK': '♚', 'bP': '♟',
    'wR': '♖', 'wN': '♘', 'wB': '♗', 'wQ': '♕', 'wK': '♔', 'wP': '♙',
    None: ''
}

FILES = 'abcdefgh'
RANKS = '87654321'
PIECE_VALUES = {'P':100, 'N':320, 'B':330, 'R':500, 'Q':900, 'K':20000}

# ---------- INITIAL BOARD ----------
def initial_board():
    return [
        ['bR','bN','bB','bQ','bK','bB','bN','bR'],
        ['bP']*8,
        [None]*8,
        [None]*8,
        [None]*8,
        [None]*8,
        ['wP']*8,
        ['wR','wN','wB','wQ','wK','wB','wN','wR']
    ]

# ---------- UTILITIES ----------
def is_valid_pos(r,c): return 0 <= r < 8 and 0 <= c < 8
def rc_to_alg(r,c): return FILES[c] + RANKS[r]
def board_fen(board, turn, castle_rights, en_passant_target):
    rows = []
    for r in range(8):
        row, empty = "", 0
        for c in range(8):
            p = board[r][c]
            if not p: empty += 1
            else:
                if empty: row += str(empty); empty = 0
                ch = p[1].lower() if p[0]=='b' else p[1].upper()
                row += ch
        if empty: row += str(empty)
        rows.append(row)
    ep = rc_to_alg(*en_passant_target) if en_passant_target else "-"
    cr = "".join([("K" if castle_rights["w"]["K"] else ""),
                  ("Q" if castle_rights["w"]["Q"] else ""),
                  ("k" if castle_rights["b"]["K"] else ""),
                  ("q" if castle_rights["b"]["Q"] else "")]) or "-"
    return "/".join(rows) + " " + turn + " " + cr + " " + ep

# ---------- MOVE GENERATION ----------
def find_king(board, color):
    for r in range(8):
        for c in range(8):
            if board[r][c] == color+'K':
                return r,c
    return None

def is_square_attacked(board, row, col, attacker_color):
    for r in range(8):
        for c in range(8):
            p = board[r][c]
            if p and p[0] == attacker_color:
                if (row,col) in get_moves(board, r, c, ignore_check=True,
                                          en_passant_target=None, castle_rights=None):
                    return True
    return False

def is_check(board, color):
    pos = find_king(board, color)
    if not pos: return False
    r,c = pos
    opp = 'b' if color=='w' else 'w'
    return is_square_attacked(board, r, c, opp)

def get_moves(board, row, col, ignore_check=False,
              en_passant_target=None, castle_rights=None):
    piece = board[row][col]
    if not piece: return []
    color, kind = piece[0], piece[1]
    opp = 'b' if color=='w' else 'w'
    moves, directions = [], []

    # Pawn moves
    if kind == 'P':
        dr = -1 if color=='w' else 1
        # Forward
        if is_valid_pos(row+dr, col) and board[row+dr][col] is None:
            moves.append((row+dr, col))
            # Double push from starting rank
            if (color=='w' and row==6) or (color=='b' and row==1):
                if board[row+2*dr][col] is None:
                    moves.append((row+2*dr, col))
        # Captures
        for dc in (-1,1):
            nr, nc = row+dr, col+dc
            if is_valid_pos(nr,nc) and board[nr][nc] and board[nr][nc][0]==opp:
                moves.append((nr,nc))
        # En passant
        if en_passant_target:
            er, ec = en_passant_target
            if er == row+dr and abs(ec-col)==1:
                moves.append((er,ec))

    # Knight
    elif kind == 'N':
        for dr,dc in [(2,1),(1,2),(-1,2),(-2,1),(-2,-1),(-1,-2),(1,-2),(2,-1)]:
            nr,nc = row+dr,col+dc
            if is_valid_pos(nr,nc) and (not board[nr][nc] or board[nr][nc][0]!=color):
                moves.append((nr,nc))

    # Bishop / Rook / Queen
    elif kind in ('B','R','Q'):
        if kind in ('B','Q'): directions += [(1,1),(1,-1),(-1,1),(-1,-1)]
        if kind in ('R','Q'): directions += [(1,0),(-1,0),(0,1),(0,-1)]
        for dr,dc in directions:
            nr,nc=row+dr,col+dc
            while is_valid_pos(nr,nc):
                if board[nr][nc] is None:
                    moves.append((nr,nc))
                elif board[nr][nc][0]==opp:
                    moves.append((nr,nc)); break
                else: break
                nr+=dr; nc+=dc

    # King
    elif kind == 'K':
        for dr in (-1,0,1):
            for dc in (-1,0,1):
                if dr==dc==0: continue
                nr,nc=row+dr,col+dc
                if is_valid_pos(nr,nc) and (not board[nr][nc] or board[nr][nc][0]!=color):
                    moves.append((nr,nc))
        # Castling
        if castle_rights and not is_check(board,color):
            # Kingside
            if castle_rights[color]['K']:
                if all(board[row][c] is None for c in range(col+1, col+3)):
                    if board[row][col+3] == color+'R':
                        if (not is_square_attacked(board,row,col+1,opp) and
                                not is_square_attacked(board,row,col+2,opp)):
                            moves.append((row, col+2))
            # Queenside
            if castle_rights[color]['Q']:
                if all(board[row][c] is None for c in range(col-3, col)):
                    if board[row][col-4] == color+'R':
                        if (not is_square_attacked(board,row,col-1,opp) and
                                not is_square_attacked(board,row,col-2,opp)):
                            moves.append((row, col-2))

    # Filter moves that leave king in check
    if not ignore_check:
        legal = []
        for mr,mc in moves:
            tb = copy.deepcopy(board)
            # Handle en passant capture on the copy
            if piece[1]=='P' and en_passant_target and (mr,mc)==en_passant_target:
                ep_r = mr + (1 if color=='w' else -1)
                tb[ep_r][mc] = None
            tb[mr][mc] = tb[row][col]
            tb[row][col] = None
            if not is_check(tb, color):
                legal.append((mr,mc))
        return legal
    return moves

# ---------- EVALUATION ----------
def evaluate_board(board):
    score = 0
    for r in range(8):
        for c in range(8):
            p = board[r][c]
            if p:
                val = PIECE_VALUES[p[1]]
                score += val if p[0]=='w' else -val
    return score

# ---------- GAME ENGINE ----------
class ChessGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.board = initial_board()
        self.turn = 'w'
        self.last_move = None
        self.en_passant_target = None
        self.castle_rights = {'w':{'K':True,'Q':True}, 'b':{'K':True,'Q':True}}
        self.move_history = []
        self.halfmove_clock = 0
        self.position_history = [board_fen(self.board, self.turn,
                                           self.castle_rights, self.en_passant_target)]

    def make_move(self, fr, fc, tr, tc, promotion=None):
        piece = self.board[fr][fc]
        if not piece: return False

        snapshot = {
            'board': copy.deepcopy(self.board),
            'turn': self.turn,
            'last_move': self.last_move,
            'en_passant_target': self.en_passant_target,
            'castle_rights': copy.deepcopy(self.castle_rights),
            'halfmove_clock': self.halfmove_clock
        }

        captured = self.board[tr][tc]
        color = piece[0]
        kind = piece[1]

        # Reset halfmove clock on pawn move or capture
        if kind == 'P' or captured:
            self.halfmove_clock = 0
        else:
            self.halfmove_clock += 1

        # --- Castling ---
        if kind == 'K' and abs(tc - fc) == 2:
            self.board[tr][tc] = piece
            self.board[fr][fc] = None
            if tc > fc:  # Kingside
                self.board[tr][fc+1] = self.board[tr][fc+3]
                self.board[tr][fc+3] = None
            else:        # Queenside
                self.board[tr][fc-1] = self.board[tr][fc-4]
                self.board[tr][fc-4] = None
            self.castle_rights[color]['K'] = False
            self.castle_rights[color]['Q'] = False

        # --- En passant capture ---
        elif kind == 'P' and self.en_passant_target and (tr, tc) == self.en_passant_target:
            self.board[tr][tc] = piece
            self.board[fr][fc] = None
            ep_captured_r = tr + (1 if color == 'w' else -1)
            self.board[ep_captured_r][tc] = None  # Remove captured pawn

        # --- Normal move + promotion ---
        else:
            self.board[fr][fc] = None
            self.board[tr][tc] = piece
            # Pawn promotion
            if kind == 'P' and (tr == 0 or tr == 7):
                self.board[tr][tc] = color + (promotion or 'Q')

        # --- Update en passant target ---
        if kind == 'P' and abs(tr - fr) == 2:
            # Set en passant square (the square the pawn passed through)
            self.en_passant_target = ((fr + tr) // 2, fc)
        else:
            self.en_passant_target = None

        # --- Update castling rights on rook moves/captures ---
        # If a rook moves from its starting square, revoke that side's right
        rook_starts = {
            'w': {(7, 7): 'K', (7, 0): 'Q'},
            'b': {(0, 7): 'K', (0, 0): 'Q'}
        }
        for clr, squares in rook_starts.items():
            if (fr, fc) in squares and piece == clr + 'R':
                self.castle_rights[clr][squares[(fr, fc)]] = False
            # If a rook is captured on its starting square
            if (tr, tc) in squares:
                self.castle_rights[clr][squares[(tr, tc)]] = False

        # If king moves, revoke both castling rights
        if kind == 'K':
            self.castle_rights[color]['K'] = False
            self.castle_rights[color]['Q'] = False

        self.last_move = (fr, fc, tr, tc)
        self.turn = 'b' if self.turn == 'w' else 'w'
        self.move_history.append({'move': (fr, fc, tr, tc), 'snapshot': snapshot})
        self.position_history.append(
            board_fen(self.board, self.turn, self.castle_rights, self.en_passant_target)
        )
        return True

    def undo(self):
        if not self.move_history: return False
        last = self.move_history.pop()
        snap = last['snapshot']
        self.board = snap['board']
        self.turn = snap['turn']
        self.last_move = snap['last_move']
        self.en_passant_target = snap['en_passant_target']
        self.castle_rights = snap['castle_rights']
        self.halfmove_clock = snap['halfmove_clock']
        if self.position_history:
            self.position_history.pop()
        return True

    def legal_moves_exist(self, color):
        for r in range(8):
            for c in range(8):
                if self.board[r][c] and self.board[r][c][0] == color:
                    if get_moves(self.board, r, c,
                                 en_passant_target=self.en_passant_target,
                                 castle_rights=self.castle_rights):
                        return True
        return False

    def game_result(self):
        if is_check(self.board, self.turn) and not self.legal_moves_exist(self.turn):
            return 'checkmate'
        if not is_check(self.board, self.turn) and not self.legal_moves_exist(self.turn):
            return 'stalemate'
        return None

# ---------- MINIMAX AI ----------
def minimax(game, depth, alpha, beta, maximizing):
    res = game.game_result()
    if res == 'checkmate':
        return (-9999 if maximizing else 9999), None
    if depth == 0:
        return evaluate_board(game.board), None

    color = 'w' if maximizing else 'b'
    best = None

    if maximizing:
        val = -math.inf
        for r in range(8):
            for c in range(8):
                if game.board[r][c] and game.board[r][c][0] == color:
                    for mr, mc in get_moves(game.board, r, c,
                                            en_passant_target=game.en_passant_target,
                                            castle_rights=game.castle_rights):
                        snap = copy.deepcopy(game)
                        snap.make_move(r, c, mr, mc)
                        score, _ = minimax(snap, depth-1, alpha, beta, False)
                        if score > val: val, best = score, ((r,c),(mr,mc))
                        alpha = max(alpha, val)
                        if alpha >= beta: break
        return val, best
    else:
        val = math.inf
        for r in range(8):
            for c in range(8):
                if game.board[r][c] and game.board[r][c][0] == color:
                    for mr, mc in get_moves(game.board, r, c,
                                            en_passant_target=game.en_passant_target,
                                            castle_rights=game.castle_rights):
                        snap = copy.deepcopy(game)
                        snap.make_move(r, c, mr, mc)
                        score, _ = minimax(snap, depth-1, alpha, beta, True)
                        if score < val: val, best = score, ((r,c),(mr,mc))
                        beta = min(beta, val)
                        if beta <= alpha: break
        return val, best

# ---------- PROMOTION DIALOG ----------
def ask_promotion(root, color):
    """Shows a dialog to pick promotion piece. Returns 'Q','R','B', or 'N'."""
    result = {'piece': 'Q'}
    dialog = tk.Toplevel(root)
    dialog.title("Pawn Promotion")
    dialog.grab_set()
    dialog.resizable(False, False)

    tk.Label(dialog, text="Choose promotion piece:", font=('Arial', 13)).pack(pady=8)

    btn_frame = tk.Frame(dialog)
    btn_frame.pack(pady=6)

    choices = [('Queen ♕' if color=='w' else 'Queen ♛', 'Q'),
               ('Rook ♖'  if color=='w' else 'Rook ♜',  'R'),
               ('Bishop ♗' if color=='w' else 'Bishop ♝', 'B'),
               ('Knight ♘' if color=='w' else 'Knight ♞', 'N')]

    def pick(p):
        result['piece'] = p
        dialog.destroy()

    for label, p in choices:
        tk.Button(btn_frame, text=label, font=('Arial', 14), width=10,
                  command=lambda p=p: pick(p)).pack(side=tk.LEFT, padx=4)

    root.wait_window(dialog)
    return result['piece']

# ---------- GUI ----------
class ChessGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Python Chess — Fixed")
        self.game = ChessGame()
        self.selected = None
        self.highlight_moves = []
        self.squares = []
        self.vs_ai = False

        # Layout frames
        self.frame = tk.Frame(root)
        self.frame.pack(side=tk.LEFT)
        self.info = tk.Frame(root, padx=12)
        self.info.pack(side=tk.RIGHT, fill=tk.Y)

        # Clock display
        self.clock_labels = {}
        self._build_info_panel()

        # Chess clocks — 10 minutes each
        self.time_control_seconds = 10 * 60
        self.clocks = {'w': self.time_control_seconds, 'b': self.time_control_seconds}
        self.clock_running = False
        self.clock_after_id = None

        self.create_board()
        self.update_board()
        self.update_status()
        self.update_clock_display()
        self.ask_mode()

    def _build_info_panel(self):
        # Black clock at top
        tk.Label(self.info, text="Black", font=('Arial', 11, 'bold')).pack(pady=(12,0))
        self.clock_labels['b'] = tk.Label(self.info, text="10:00",
                                           font=('Courier', 22, 'bold'),
                                           bg='#222', fg='white', width=6, relief=tk.SUNKEN)
        self.clock_labels['b'].pack(pady=4)

        self.status = tk.Label(self.info, font=('Arial', 13), wraplength=160, justify=tk.CENTER)
        self.status.pack(pady=16)

        tk.Button(self.info, text="Undo", width=10, command=self.undo).pack(pady=3)
        tk.Button(self.info, text="Hint", width=10, command=self.hint).pack(pady=3)
        tk.Button(self.info, text="New Game", width=10, command=self.new_game).pack(pady=3)

        # White clock at bottom
        tk.Label(self.info, text="White", font=('Arial', 11, 'bold')).pack(pady=(16,0))
        self.clock_labels['w'] = tk.Label(self.info, text="10:00",
                                           font=('Courier', 22, 'bold'),
                                           bg='#f0f0f0', fg='black', width=6, relief=tk.SUNKEN)
        self.clock_labels['w'].pack(pady=4)

    def create_board(self):
        for r in range(8):
            row = []
            for c in range(8):
                color = "#DDB88C" if (r+c)%2==0 else "#A66D4F"
                b = tk.Button(self.frame, text='', font=('Arial', 32), width=2, height=1,
                               bg=color, command=lambda r=r,c=c: self.on_click(r,c))
                b.grid(row=r, column=c)
                row.append(b)
            self.squares.append(row)

    def ask_mode(self):
        popup = tk.Toplevel(self.root)
        popup.title("Choose Mode")
        popup.grab_set()
        tk.Label(popup, text="Select game mode:", font=('Arial', 12)).pack(pady=10)
        tk.Button(popup, text="Human vs Human", width=16,
                  command=lambda: self.start(popup, False)).pack(pady=4)
        tk.Button(popup, text="Human vs AI (you=White)", width=16,
                  command=lambda: self.start(popup, True)).pack(pady=4)

    def start(self, popup, vs_ai):
        self.vs_ai = vs_ai
        popup.destroy()
        self.start_clock()
        if self.vs_ai and self.game.turn == 'b':
            self.root.after(400, self.ai_move)

    def new_game(self):
        self.stop_clock()
        self.game.reset()
        self.clocks = {'w': self.time_control_seconds, 'b': self.time_control_seconds}
        self.selected = None
        self.highlight_moves = []
        self.update_board()
        self.update_status()
        self.update_clock_display()
        self.ask_mode()

    # ---- Clock logic ----
    def start_clock(self):
        self.clock_running = True
        self._tick()

    def stop_clock(self):
        self.clock_running = False
        if self.clock_after_id:
            self.root.after_cancel(self.clock_after_id)
            self.clock_after_id = None

    def _tick(self):
        if not self.clock_running:
            return
        # Decrement active player's clock by 1 second
        t = self.game.turn
        if self.game.game_result() is None:
            self.clocks[t] = max(0, self.clocks[t] - 1)
            self.update_clock_display()
            if self.clocks[t] == 0:
                self.stop_clock()
                winner = 'Black' if t == 'w' else 'White'
                self.status.config(text=f"⏰ Time out!\n{winner} wins!")
                return
        self.clock_after_id = self.root.after(1000, self._tick)

    def update_clock_display(self):
        for color in ('w', 'b'):
            secs = self.clocks[color]
            m, s = divmod(int(secs), 60)
            text = f"{m:02d}:{s:02d}"
            label = self.clock_labels[color]
            # Highlight active player's clock
            is_active = (color == self.game.turn) and self.clock_running
            if color == 'w':
                label.config(text=text,
                             bg='#ffffaa' if is_active else '#f0f0f0',
                             fg='red' if secs < 30 else 'black')
            else:
                label.config(text=text,
                             bg='#445566' if is_active else '#222',
                             fg='red' if secs < 30 else 'white')

    # ---- Board UI ----
    def update_board(self):
        for r in range(8):
            for c in range(8):
                b = self.squares[r][c]
                b.config(text=PIECE_UNICODE[self.game.board[r][c]])
                col = "#DDB88C" if (r+c)%2==0 else "#A66D4F"
                if self.selected == (r,c):
                    col = "#FFD700"
                elif (r,c) in self.highlight_moves:
                    col = "#90EE90"
                if self.game.last_move:
                    fr,fc,tr,tc = self.game.last_move
                    if (r,c) in ((fr,fc),(tr,tc)):
                        col = "#FFFF66"
                b.config(bg=col)

    def update_status(self):
        t = self.game.turn
        res = self.game.game_result()
        if res == 'checkmate':
            winner = 'White' if t == 'b' else 'Black'
            self.status.config(text=f"♟ Checkmate!\n{winner} wins!")
            self.stop_clock()
        elif res == 'stalemate':
            self.status.config(text="Stalemate!\nDraw.")
            self.stop_clock()
        elif is_check(self.game.board, t):
            self.status.config(text=f"{'White' if t=='w' else 'Black'}'s move\n⚠ Check!")
        else:
            self.status.config(text=f"{'White' if t=='w' else 'Black'}'s move")

    def on_click(self, r, c):
        # Ignore clicks if game over or (vs AI and it's AI's turn)
        if self.game.game_result():
            return
        if self.vs_ai and self.game.turn == 'b':
            return

        if self.selected:
            if (r,c) in self.highlight_moves:
                self._do_move(self.selected[0], self.selected[1], r, c)
                self.selected = None
                self.highlight_moves = []
            else:
                self.selected = None
                self.highlight_moves = []
                self.update_board()
                # Allow re-selecting another piece of same color
                if self.game.board[r][c] and self.game.board[r][c][0] == self.game.turn:
                    self.selected = (r,c)
                    self.highlight_moves = get_moves(
                        self.game.board, r, c,
                        en_passant_target=self.game.en_passant_target,
                        castle_rights=self.game.castle_rights)
                    self.update_board()
        else:
            if self.game.board[r][c] and self.game.board[r][c][0] == self.game.turn:
                self.selected = (r,c)
                self.highlight_moves = get_moves(
                    self.game.board, r, c,
                    en_passant_target=self.game.en_passant_target,
                    castle_rights=self.game.castle_rights)
                self.update_board()

    def _do_move(self, fr, fc, tr, tc):
        piece = self.game.board[fr][fc]
        promotion = None
        # Check if pawn is promoting
        if piece and piece[1] == 'P' and (tr == 0 or tr == 7):
            promotion = ask_promotion(self.root, piece[0])

        self.game.make_move(fr, fc, tr, tc, promotion=promotion)
        self.update_board()
        self.update_status()
        self.update_clock_display()

        if self.vs_ai and self.game.turn == 'b' and not self.game.game_result():
            self.root.after(300, self.ai_move)

    def undo(self):
        if self.game.undo():
            # If vs AI, undo twice (AI's move + human's move)
            if self.vs_ai and self.game.turn == 'b':
                self.game.undo()
            self.selected = None
            self.highlight_moves = []
            self.update_board()
            self.update_status()
            self.update_clock_display()

    def hint(self):
        _, move = minimax(self.game, 2, -math.inf, math.inf, self.game.turn=='w')
        if move:
            (fr,fc),(tr,tc) = move
            messagebox.showinfo("Hint", f"Try {rc_to_alg(fr,fc)} → {rc_to_alg(tr,tc)}")
        else:
            messagebox.showinfo("Hint", "No moves found")

    def ai_move(self):
        if self.game.game_result() or self.game.turn != 'b':
            return
        _, move = minimax(self.game, 2, -math.inf, math.inf, False)
        if move:
            (fr,fc),(tr,tc) = move
            self.game.make_move(fr, fc, tr, tc)
        self.update_board()
        self.update_status()
        self.update_clock_display()

# ---------- MAIN ----------
def main():
    root = tk.Tk()
    ChessGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
