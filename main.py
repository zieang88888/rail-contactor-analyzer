import sys
import tkinter as tk

from cangku import DATA, Ku
from jiemian import Jiemian


def main():
    auto = "--auto-screenshot" in sys.argv
    if auto:
        try:
            from jietu import caiji
        except ModuleNotFoundError as error:
            if error.name != "PIL":
                raise
            raise SystemExit("截图需要 Pillow，请先运行 python -m pip install Pillow") from error
    root = tk.Tk()
    ku = Ku(":memory:" if auto else DATA / "试验.db")
    app = Jiemian(root, ku)
    if auto:
        caiji(app)
    else:
        root.mainloop()


if __name__ == "__main__":
    main()
