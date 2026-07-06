import tkinter as tk

import database
from ui import FocusFlowApp


def main():
    database.init_database()
    root = tk.Tk()
    app = FocusFlowApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
