import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db.database import init_db
from ui.app import App

if __name__ == "__main__":
    init_db()
    app = App()
    app.mainloop()
