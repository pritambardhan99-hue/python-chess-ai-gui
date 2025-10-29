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
                ch = p[1].lower() if p[0]=='w' else p[1].upper()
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
                                          last_move=None, en_passant_target=None, castle_rights=None):
                    return True
    return False

def is_check(board, color):
    pos = find_king(board, color)
    if not pos: return False
    r,c = pos
    opp = 'b' if color=='w' else 'w'
    return is_square_attacked(board, r, c, opp)

def get_moves(board, row, col, ignore_check=False, last_move=None,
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
            # Double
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
                if all(board[row][c] is None for c in range(col+1,col+3)):
                    if board[row][col+3]==color+'R':
                        if not is_square_attacked(board,row,col+1,opp) and not is_square_attacked(board,row,col+2,opp):
                            moves.append((row,col+2))
            # Queenside
            if castle_rights[color]['Q']:
                if all(board[row][c] is None for c in range(col-1,col-4,-1)):
                    if board[row][col-4]==color+'R':
                        if not is_square_attacked(board,row,col-1,opp) and not is_square_attacked(board,row,col-2,opp):
                            moves.append((row,col-2))
    # Filter moves that leave king in check
    if not ignore_check:
        legal=[]
        for mr,mc in moves:
            tb=copy.deepcopy(board)
            tb[mr][mc]=tb[row][col]; tb[row][col]=None
            if not is_check(tb,color):
                legal.append((mr,mc))
        return legal
    return moves

# ---------- EVALUATION ----------
def evaluate_board(board):
    score=0
    for r in range(8):
        for c in range(8):
            p=board[r][c]
            if p:
                val=PIECE_VALUES[p[1]]
                score += val if p[0]=='w' else -val
    return score

# ---------- GAME ENGINE ----------
class ChessGame:
    def __init__(self):
        self.reset()
    def reset(self):
        self.board=initial_board()
        self.turn='w'
        self.last_move=None
        self.en_passant_target=None
        self.castle_rights={'w':{'K':True,'Q':True},'b':{'K':True,'Q':True}}
        self.move_history=[]
        self.halfmove_clock=0
        self.position_history=[board_fen(self.board,self.turn,self.castle_rights,self.en_passant_target)]
    def make_move(self, fr,fc,tr,tc,promotion=None):
        piece=self.board[fr][fc]
        if not piece: return False
        snapshot={'board':copy.deepcopy(self.board),'turn':self.turn,'last_move':self.last_move,
                  'en_passant_target':self.en_passant_target,'castle_rights':copy.deepcopy(self.castle_rights),
                  'halfmove_clock':self.halfmove_clock}
        # Perform
        if piece[1]=='K' and abs(tc-fc)==2:
            self.board[tr][tc]=piece; self.board[fr][fc]=None
            if tc>fc:
                self.board[tr][fc+1]=self.board[tr][fc+3]; self.board[tr][fc+3]=None
            else:
                self.board[tr][fc-1]=self.board[tr][fc-4]; self.board[tr][fc-4]=None
            self.castle_rights[self.turn]['K']=self.castle_rights[self.turn]['Q']=False
        else:
            self.board[fr][fc]=None; self.board[tr][tc]=piece
            if piece[1]=='P' and ((piece[0]=='w' and tr==0) or (piece[0]=='b' and tr==7)):
                self.board[tr][tc]=piece[0]+(promotion or 'Q')
        # Update
        self.last_move=(fr,fc,tr,tc)
        self.turn='b' if self.turn=='w' else 'w'
        self.move_history.append({'move':(fr,fc,tr,tc),'snapshot':snapshot})
        self.position_history.append(board_fen(self.board,self.turn,self.castle_rights,self.en_passant_target))
        return True
    def undo(self):
        if not self.move_history: return False
        last=self.move_history.pop()
        snap=last['snapshot']
        self.board=snap['board']; self.turn=snap['turn']; self.last_move=snap['last_move']
        self.en_passant_target=snap['en_passant_target']; self.castle_rights=snap['castle_rights']
        self.halfmove_clock=snap['halfmove_clock']
        return True
    def legal_moves_exist(self,color):
        for r in range(8):
            for c in range(8):
                if self.board[r][c] and self.board[r][c][0]==color:
                    if get_moves(self.board,r,c): return True
        return False
    def game_result(self):
        if is_check(self.board,self.turn) and not self.legal_moves_exist(self.turn):
            return 'checkmate'
        if not is_check(self.board,self.turn) and not self.legal_moves_exist(self.turn):
            return 'stalemate'
        return None

# ---------- MINIMAX AI ----------
def minimax(game, depth, alpha, beta, maximizing):
    res=game.game_result()
    if res=='checkmate':
        return (-9999 if maximizing else 9999),None
    if depth==0:
        return evaluate_board(game.board),None
    color='w' if maximizing else 'b'
    best=None
    if maximizing:
        val=-math.inf
        for r in range(8):
            for c in range(8):
                if game.board[r][c] and game.board[r][c][0]==color:
                    for mr,mc in get_moves(game.board,r,c):
                        snap=copy.deepcopy(game)
                        snap.make_move(r,c,mr,mc)
                        score,_=minimax(snap,depth-1,alpha,beta,False)
                        if score>val: val,best=score,((r,c),(mr,mc))
                        alpha=max(alpha,val)
                        if alpha>=beta: break
        return val,best
    else:
        val=math.inf
        for r in range(8):
            for c in range(8):
                if game.board[r][c] and game.board[r][c][0]==color:
                    for mr,mc in get_moves(game.board,r,c):
                        snap=copy.deepcopy(game)
                        snap.make_move(r,c,mr,mc)
                        score,_=minimax(snap,depth-1,alpha,beta,True)
                        if score<val: val,best=score,((r,c),(mr,mc))
                        beta=min(beta,val)
                        if beta<=alpha: break
        return val,best

# ---------- GUI ----------
class ChessGUI:
    def __init__(self, root):
        self.root=root
        self.root.title("Python Chess — Fixed")
        self.game=ChessGame()
        self.selected=None; self.highlight_moves=[]
        self.squares=[]; self.frame=tk.Frame(root); self.frame.pack(side=tk.LEFT)
        self.info=tk.Frame(root); self.info.pack(side=tk.RIGHT)
        self.status=tk.Label(self.info,font=('Arial',14)); self.status.pack()
        # Timers initialized BEFORE update_status()
        self.time_control_seconds=10*60
        self.clocks={'w':self.time_control_seconds,'b':self.time_control_seconds}
        self.clock_running=False; self.clock_after_id=None
        self.create_board(); self.create_controls()
        self.update_board(); self.update_status()
        self.ask_mode()

    def create_board(self):
        for r in range(8):
            row=[]
            for c in range(8):
                color="#DDB88C" if (r+c)%2==0 else "#A66D4F"
                b=tk.Button(self.frame,text='',font=('Arial',32),width=2,height=1,bg=color,
                            command=lambda r=r,c=c:self.on_click(r,c))
                b.grid(row=r,column=c); row.append(b)
            self.squares.append(row)

    def create_controls(self):
        tk.Button(self.info,text="Undo",command=self.undo).pack(pady=2)
        tk.Button(self.info,text="Hint",command=self.hint).pack(pady=2)

    def ask_mode(self):
        popup=tk.Toplevel(self.root)
        popup.title("Choose Mode")
        tk.Label(popup,text="Select mode:",font=('Arial',12)).pack()
        tk.Button(popup,text="Human vs Human",command=lambda:self.start(popup,False)).pack(pady=4)
        tk.Button(popup,text="Human vs AI",command=lambda:self.start(popup,True)).pack(pady=4)

    def start(self,popup,vs_ai):
        self.vs_ai=vs_ai; popup.destroy()
        if self.vs_ai and self.game.turn=='b':
            self.root.after(400,self.ai_move)

    def update_board(self):
        for r in range(8):
            for c in range(8):
                b=self.squares[r][c]
                b.config(text=PIECE_UNICODE[self.game.board[r][c]])
                col="#DDB88C" if (r+c)%2==0 else "#A66D4F"
                if self.selected==(r,c): col="#FFD700"
                elif (r,c) in self.highlight_moves: col="#90EE90"
                if self.game.last_move:
                    fr,fc,tr,tc=self.game.last_move
                    if (r,c) in ((fr,fc),(tr,tc)): col="#FFFF66"
                b.config(bg=col)

    def update_status(self):
        t=self.game.turn
        msg=f"{'White' if t=='w' else 'Black'}'s move"
        res=self.game.game_result()
        if res=='checkmate':
            msg=f"Checkmate! {'White' if t=='b' else 'Black'} wins"
        elif res=='stalemate':
            msg="Stalemate! Draw."
        self.status.config(text=msg)

    def on_click(self,r,c):
        if self.vs_ai and self.game.turn=='b': return
        if self.selected:
            if (r,c) in self.highlight_moves:
                self.game.make_move(self.selected[0],self.selected[1],r,c)
                self.selected=None; self.highlight_moves=[]
                self.update_board(); self.update_status()
                if self.vs_ai and self.game.turn=='b':
                    self.root.after(300,self.ai_move)
            else:
                self.selected=None; self.highlight_moves=[]; self.update_board()
        else:
            if self.game.board[r][c] and self.game.board[r][c][0]==self.game.turn:
                self.selected=(r,c)
                self.highlight_moves=get_moves(self.game.board,r,c)
                self.update_board()

    def undo(self):
        if self.game.undo(): self.update_board(); self.update_status()

    def hint(self):
        _,move=minimax(self.game,2,-math.inf,math.inf,self.game.turn=='w')
        if move:
            (fr,fc),(tr,tc)=move
            messagebox.showinfo("Hint",f"Try {rc_to_alg(fr,fc)} → {rc_to_alg(tr,tc)}")
        else:
            messagebox.showinfo("Hint","No moves found")

    def ai_move(self):
        _,move=minimax(self.game,2,-math.inf,math.inf,False)
        if move:
            (fr,fc),(tr,tc)=move
            self.game.make_move(fr,fc,tr,tc)
        self.update_board(); self.update_status()

# ---------- MAIN ----------
def main():
    root=tk.Tk()
    ChessGUI(root)
    root.mainloop()

if __name__=="__main__":
    main()
