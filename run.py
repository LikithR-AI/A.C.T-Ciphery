"""
run.py — Launcher for A.C.T Forensics.
Run:  python run.py
Then open: http://127.0.0.1:5000
"""
from app import app

if __name__ == "__main__":
    import webbrowser
    from threading import Timer

    def open_browser():
        webbrowser.open_new("http://127.0.0.1:5000")

    Timer(1.5, open_browser).start()
    print("=" * 60)
    print("A.C.T Forensics starting at http://127.0.0.1:5000")
    print("=" * 60)
    app.run(debug=False, use_reloader=False)
