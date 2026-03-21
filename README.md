# ♟️ Python Chess AI GUI

A fully interactive chess game built with **Python & Tkinter**, featuring a smart AI opponent powered by **Minimax with Alpha-Beta Pruning**.

> Designed for fun gameplay, academic learning, and portfolio showcases — no external libraries required.

---

## 🚀 Features

| Feature | Details |
|---|---|
| ✅ Full Chess Rules | Castling, En Passant, Pawn Promotion, Check & Checkmate |
| ✅ AI Opponent | Minimax algorithm with Alpha-Beta pruning |
| ✅ Chess Clocks | 10-minute countdown per player with visual alerts |
| ✅ Two Game Modes | Human vs Human / Human vs AI |
| ✅ Undo & Hint | Learn strategy interactively |
| ✅ Move Highlighting | Legal moves and last move highlighted visually |
| ✅ Promotion Dialog | Choose Queen, Rook, Bishop, or Knight on promotion |
| ✅ Lightweight | Built entirely in Tkinter — zero external dependencies |
| ✅ Cross-Platform | Works on Windows, macOS, and Linux |

---

## 🧠 Technologies Used

| Component | Description |
|---|---|
| **Language** | Python 3.x |
| **GUI Framework** | Tkinter (standard library) |
| **AI Algorithm** | Minimax with Alpha-Beta Pruning |
| **Paradigm** | Object-Oriented & Event-Driven Programming |
| **Logic** | Move generation, check detection, state tracking |

---

## 📂 Project Structure

```
python-chess-ai-gui/
│
├── CHESS.py        # Main source — game logic, AI engine, and GUI
└── README.md       # Project documentation
```

---

## ▶️ Getting Started

**Requirements:** Python 3.x (Tkinter is included by default)


## 🎮 How to Play

1. Launch the game — a dialog will prompt you to choose a mode
2. **Click a piece** to see its legal moves highlighted in green
3. **Click a destination** to make the move
4. Use the **Undo** button to take back a move
5. Use the **Hint** button to get an AI-suggested move
6. Pawns reaching the back rank trigger a **promotion dialog**
7. Each player has **10 minutes** on the clock — time out = loss

---

## 🎯 Game Modes

### 🧍 Human vs Human
Play locally with a friend. Both sides are controlled by mouse clicks.

### 🤖 Human vs AI
You play White; the AI plays Black using Minimax search with Alpha-Beta pruning to select the strongest available move.

---

## 🧩 How the AI Works

The AI uses the **Minimax algorithm** — it simulates all possible moves several turns ahead and picks the move that minimises the opponent's best outcome.

**Alpha-Beta pruning** cuts off branches that can't influence the final decision, making the search significantly faster without sacrificing move quality.

**Board evaluation** is based on material count using standard piece values:

| Piece | Value |
|---|---|
| Pawn | 100 |
| Knight | 320 |
| Bishop | 330 |
| Rook | 500 |
| Queen | 900 |
| King | 20,000 |

---

## 💡 Learning Outcomes

This project is an excellent hands-on demonstration of:

- **AI Search Algorithms** — Minimax, Alpha-Beta pruning
- **Game Theory** — zero-sum games, evaluation functions
- **Python GUI Development** — Tkinter events, widget layout, dialogs
- **Object-Oriented Programming** — clean separation of game logic and UI
- **Problem Solving** — state management, legal move generation, edge cases

---

## 👨‍💻 Author

**Pritam Bardhan**

---

## 🪪 License

This project is licensed under the **MIT License** — free to use, modify, and distribute with proper credit.

```
MIT License © 2025 Pritam Bardhan
```

---

## ⭐ Support & Contribution

If you find this project useful, please **star the repository** on GitHub!  
Contributions, suggestions, and forks are always welcome.
