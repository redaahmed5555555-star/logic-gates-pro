"""LOGIC GATES PRO - Digital Logic Simulator.  Run:  python main.py"""
import os
import sys
import traceback


def main():
    try:
        from app.app import LogicGatesApp
        LogicGatesApp().mainloop()
    except Exception:  # noqa: BLE001 - last-resort crash report
        text = traceback.format_exc()
        try:
            log = os.path.join(os.path.expanduser("~"), ".logic_gates_pro", "crash.log")
            os.makedirs(os.path.dirname(log), exist_ok=True)
            with open(log, "w", encoding="utf-8") as f:
                f.write(text)
        except OSError:
            pass
        try:
            import tkinter
            from tkinter import messagebox
            r = tkinter.Tk()
            r.withdraw()
            messagebox.showerror("LOGIC GATES PRO", "The application crashed:\n\n" + text[-900:])
        except Exception:  # noqa: BLE001
            print(text, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()