# LOGIC GATES PRO – Digital Logic Simulator

An interactive educational desktop application for learning, simulating and testing digital logic gates.
Built with **Python** and **Tkinter** (object-oriented, no heavy dependencies).

## Features

- **Gate Explorer** – AND, OR, NOT, NAND, NOR, XOR, XNOR with clickable inputs and instant output
- **Circuit Simulator** – place gates, connect them with wires, move / delete / undo, animated signal flow
- **Truth Tables** – colour-coded, export to CSV, print, copy to clipboard
- **Learning Center** – 14 lessons: gates, binary logic, Boolean algebra, De Morgan, adders, CPUs
- **Challenge Mode** – random questions (Easy / Medium / Hard), score, accuracy, saved high score
- **Expression Lab** – parse Boolean expressions, truth table, algebraic simplification and Quine–McCluskey minimization, build the expression as a circuit
- **Projects** – save / open circuits (`.lgp`), export circuits as PNG or SVG

## Requirements

- Python 3.9 or newer (Tkinter is included with the Windows installer)
- Pillow (optional, only for PNG export; SVG export works without it)

## Run

```
pip install -r requirements.txt
python main.py
```

## Build a Windows executable

```
python -m pip install pyinstaller pillow
python -m PyInstaller --noconfirm --clean --onefile --windowed --name LogicGatesPro main.py
```

The program is created in `dist/LogicGatesPro.exe`.

## Project structure

```
main.py              entry point
requirements.txt
app/
  app.py             main window and navigation
  theme.py           colours and fonts
  gates.py           gate definitions and drawing geometry
  expression.py      parser, evaluator, simplification, Quine-McCluskey
  circuit.py         circuit model, example circuits
  export.py          PNG / SVG / CSV export and printing
  storage.py         statistics and project files
  widgets.py         custom widgets
  data/              lessons and question generator
  pages/             dashboard, gates, simulator, truth tables, learning, challenge, calculator, about
```

## Simulator shortcuts

- Drag from an output pin to an input pin to create a wire
- Click an input switch to toggle it, double-click to rename
- Drag empty space to pan, right-click for the context menu
- `Delete` delete selection, `Ctrl+Z` undo, `Ctrl+S` save, `Ctrl+O` open

## Author

- Name: **Reda Ahmed Mohamed**
- Student ID: **26030059**
- Course / University: **Innovation / Introduction to Computers**
