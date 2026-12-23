"""
Pheobe - Desktop GUI
Run with:  python gui.py
Wraps the existing voice pipeline (app.handle_command) in a Tkinter window.
No extra dependencies: Tkinter ships with Python.
"""

import queue
import re
import sys
import threading
import tkinter as tk

import app
import speech.speech as sp
from automation.browser import get_signed_in_accounts

# ---------- theme ----------
BG, PANEL, CARD = "#0f1626", "#151f35", "#1c2942"
ACCENT, TEXT, MUTED = "#4f8cff", "#e8eefc", "#8a99b8"
GREEN, RED, AMBER = "#3ddc97", "#ff5c6c", "#ffb84d"
FONT = "Segoe UI"


# ---------- stdout -> GUI ----------
class QueueWriter:
    """Captures print() output from the pipeline and forwards it to the GUI."""

    def __init__(self, q):
        self.q, self.buf = q, ""

    def write(self, s):
        self.buf += s
        while "\n" in self.buf:
            line, self.buf = self.buf.split("\n", 1)
            if line.strip():
                self.q.put(("line", line.strip()))

    def flush(self):
        pass

    def isatty(self):
        return False


# ---------- text-to-speech on its own thread ----------
class Speaker(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.q, self.muted = queue.Queue(), False

    def say(self, text):
        self.q.put(text)

    def wait(self):
        self.q.join()

    def run(self):
        try:
            import pythoncom
            pythoncom.CoInitialize()
        except Exception:
            pass
        try:
            import pyttsx3
            engine = pyttsx3.init()
        except Exception:
            engine = None
        while True:
            text = self.q.get()
            try:
                if engine and not self.muted:
                    engine.say(text)
                    engine.runAndWait()
            except Exception:
                pass
            finally:
                self.q.task_done()


# ---------- main window ----------
class PheobeGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Pheobe - Voice Assistant")
        self.geometry("1000x680")
        self.minsize(820, 660)
        self.configure(bg=BG)

        self.events = queue.Queue()
        self.cmd_lock = threading.Lock()
        self.listening = False
        self.handsfree = True      # hands-free listening is ON by default
        self.pulse = 0
        self.status = "Idle"

        sys.stdout = QueueWriter(self.events)
        self.speaker = Speaker()
        self.speaker.start()
        app.speak = self.speaker.say  # route all spoken replies through the GUI

        self._build_sidebar()
        self._build_main()
        self.refresh_accounts()
        self.add_msg("bot", "Hello, I am Pheobe. Tap the mic, type a command, or use a quick action.")
        self.add_msg("note", "Try: \"play shape of you\"  |  \"open my resume\"  |  \"new tab\"  |  \"switch window\"")
        self.after(50, self._poll)
        self.after(500, self._animate)
        self.after(1200, self.listen_once)   # start hands-free listening right away
        self.protocol("WM_DELETE_WINDOW", self.destroy)

    # ----- layout -----
    def _build_sidebar(self):
        side = tk.Frame(self, bg=PANEL, width=270)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        tk.Label(side, text="PHEOBE", bg=PANEL, fg=TEXT,
                 font=(FONT, 20, "bold")).pack(anchor="w", padx=20, pady=(22, 0))
        tk.Label(side, text="NLP Desktop Assistant", bg=PANEL, fg=MUTED,
                 font=(FONT, 9)).pack(anchor="w", padx=20, pady=(0, 16))

        head = tk.Frame(side, bg=PANEL)
        head.pack(fill="x", padx=20)
        tk.Label(head, text="CHROME ACCOUNTS", bg=PANEL, fg=MUTED,
                 font=(FONT, 8, "bold")).pack(side="left")
        self._flat_btn(head, "Refresh", self.refresh_accounts, bg=PANEL, fg=ACCENT,
                       size=8).pack(side="right")

        self.acc_frame = tk.Frame(side, bg=PANEL)
        self.acc_frame.pack(fill="x", padx=14, pady=(6, 14))

        tk.Label(side, text="QUICK ACTIONS", bg=PANEL, fg=MUTED,
                 font=(FONT, 8, "bold")).pack(anchor="w", padx=20)
        grid = tk.Frame(side, bg=PANEL)
        grid.pack(fill="x", padx=14, pady=6)
        # (label, command)  -  commands ending in a space are pre-filled for you to finish
        actions = [("Open Chrome", "open chrome"), ("Open Gmail", "open gmail"),
                   ("Play music", "play "), ("Open file / folder", "open "),
                   ("Screenshot", "take a screenshot"), ("Show accounts", "show my accounts"),
                   ("Volume +5%", "volume up"), ("Volume -5%", "volume down"),
                   ("Brightness +", "increase the brightness"),
                   ("Brightness -", "decrease the brightness"),
                   ("New tab", "new tab"), ("Close tab", "close tab"),
                   ("Next tab", "next tab"), ("Switch window", "switch window")]
        for i, (label, cmd) in enumerate(actions):
            b = self._flat_btn(grid, label, lambda c=cmd: self.quick(c), bg=CARD, fg=TEXT)
            b.grid(row=i // 2, column=i % 2, sticky="ew", padx=4, pady=4, ipady=6)
        grid.columnconfigure((0, 1), weight=1)

        opts = tk.Frame(side, bg=PANEL)
        opts.pack(side="bottom", fill="x", padx=20, pady=18)
        self.mute_var, self.hf_var = tk.BooleanVar(), tk.BooleanVar(value=True)
        for text, var, cmd in [("Mute voice replies", self.mute_var, self._toggle_mute),
                               ("Hands-free listening", self.hf_var, self._toggle_handsfree)]:
            tk.Checkbutton(opts, text=text, variable=var, command=cmd, bg=PANEL, fg=TEXT,
                           selectcolor=CARD, activebackground=PANEL, activeforeground=TEXT,
                           font=(FONT, 9), bd=0, highlightthickness=0).pack(anchor="w", pady=2)

    def _build_main(self):
        main = tk.Frame(self, bg=BG)
        main.pack(side="left", fill="both", expand=True)

        top = tk.Frame(main, bg=BG)
        top.pack(fill="x", padx=24, pady=(20, 6))
        self.dot = tk.Canvas(top, width=14, height=14, bg=BG, highlightthickness=0)
        self.dot.pack(side="left")
        self.dot_id = self.dot.create_oval(2, 2, 12, 12, fill=GREEN, outline="")
        self.status_lbl = tk.Label(top, text="Idle", bg=BG, fg=TEXT, font=(FONT, 11, "bold"))
        self.status_lbl.pack(side="left", padx=8)
        self._flat_btn(top, "Clear", self.clear_chat, bg=BG, fg=MUTED, size=9).pack(side="right")

        self.banner = tk.Label(main, text="Waiting for account choice - say \"option 1\" or click an account.",
                               bg=AMBER, fg="#241a00", font=(FONT, 9, "bold"), pady=5)

        wrap = tk.Frame(main, bg=BG)
        wrap.pack(fill="both", expand=True, padx=24, pady=6)
        self.chat = tk.Text(wrap, bg=BG, fg=TEXT, bd=0, highlightthickness=0, wrap="word",
                            font=(FONT, 11), state="disabled", cursor="arrow", padx=4, pady=4)
        sb = tk.Scrollbar(wrap, command=self.chat.yview)
        self.chat.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.chat.pack(side="left", fill="both", expand=True)
        c = self.chat
        c.tag_configure("bot_lbl", foreground=MUTED, font=(FONT, 8, "bold"), spacing1=8)
        c.tag_configure("bot", background=CARD, foreground=TEXT, lmargin1=8, lmargin2=8,
                        rmargin=140, spacing1=3, spacing3=3)
        c.tag_configure("you_lbl", foreground=MUTED, font=(FONT, 8, "bold"),
                        justify="right", spacing1=8)
        c.tag_configure("you", background=ACCENT, foreground="white", justify="right",
                        lmargin1=140, lmargin2=140, rmargin=8, spacing1=3, spacing3=3)
        c.tag_configure("meta", foreground=MUTED, font=(FONT, 8), justify="right")
        c.tag_configure("note", foreground=MUTED, font=(FONT, 9, "italic"), justify="center")

        bar = tk.Frame(main, bg=BG)
        bar.pack(fill="x", padx=24, pady=(6, 22))
        self.mic = tk.Canvas(bar, width=54, height=54, bg=BG, highlightthickness=0, cursor="hand2")
        self.mic.pack(side="left")
        self.mic_circle = self.mic.create_oval(3, 3, 51, 51, fill=ACCENT, outline="")
        self.mic.create_text(27, 27, text="\U0001F3A4", font=(FONT, 16), fill="white")
        self.mic.bind("<Button-1>", lambda e: self.listen_once())

        self.entry = tk.Entry(bar, bg=CARD, fg=TEXT, insertbackground=TEXT, bd=0,
                              font=(FONT, 12), highlightthickness=1,
                              highlightbackground=CARD, highlightcolor=ACCENT)
        self.entry.pack(side="left", fill="x", expand=True, padx=12, ipady=12)
        self.entry.bind("<Return>", lambda e: self._send())
        self.entry.focus_set()
        self._flat_btn(bar, "Send", self._send, bg=ACCENT, fg="white", size=10).pack(
            side="left", ipady=9, ipadx=10)

    def _flat_btn(self, parent, text, cmd, bg=CARD, fg=TEXT, size=9):
        return tk.Button(parent, text=text, command=cmd, bg=bg, fg=fg, bd=0, relief="flat",
                         activebackground=ACCENT, activeforeground="white", cursor="hand2",
                         font=(FONT, size, "bold"), highlightthickness=0)

    # ----- chat helpers -----
    def add_msg(self, who, text, tag=None):
        c = self.chat
        c.config(state="normal")
        if who == "you":
            c.insert("end", "YOU\n", "you_lbl")
            c.insert("end", f" {text} \n", "you")
        elif who == "bot":
            c.insert("end", "PHEOBE\n", "bot_lbl")
            c.insert("end", f" {text} \n", "bot")
        else:
            c.insert("end", text + "\n", tag or "note")
        c.config(state="disabled")
        c.see("end")

    def clear_chat(self):
        self.chat.config(state="normal")
        self.chat.delete("1.0", "end")
        self.chat.config(state="disabled")

    def set_status(self, state):
        self.status = state
        self.status_lbl.config(text=state)
        colour = {"Idle": GREEN, "Listening": RED, "Thinking": AMBER, "Searching": AMBER}.get(state, GREEN)
        self.dot.itemconfig(self.dot_id, fill=colour)

    # ----- accounts -----
    def refresh_accounts(self):
        for w in self.acc_frame.winfo_children():
            w.destroy()
        try:
            accounts = get_signed_in_accounts()
        except Exception:
            accounts = []
        if not accounts:
            tk.Label(self.acc_frame, text="No signed-in accounts found", bg=PANEL,
                     fg=MUTED, font=(FONT, 9)).pack(anchor="w", padx=6, pady=4)
            return
        for i, acc in enumerate(accounts, start=1):
            label = acc.get("email") or acc.get("name") or f"Profile {i}"
            b = self._flat_btn(self.acc_frame, f"{i}   {label}",
                               lambda n=i: self.pick_account(n), bg=CARD, fg=TEXT)
            b.config(anchor="w", padx=10)
            b.pack(fill="x", padx=4, pady=3, ipady=6)

    def pick_account(self, n):
        self.events.put(("line", f"You: Open account {n}"))
        self._spawn(lambda: app.handle_account_selection(f"option {n}"), refresh=True)

    # ----- command execution -----
    def _send(self):
        text = self.entry.get().strip()
        if text:
            self.entry.delete(0, "end")
            self.submit(text)

    def quick(self, command):
        """Run a quick action. A trailing space means: pre-fill the box so you can finish it."""
        if command.endswith(" "):
            self.entry.delete(0, "end")
            self.entry.insert(0, command)
            self.entry.focus_set()
            self.entry.icursor("end")
        else:
            self.submit(command)

    def submit(self, text):
        self._spawn(lambda: self._process(text))

    def _spawn(self, fn, refresh=False):
        def task():
            with self.cmd_lock:
                self.events.put(("status", "Thinking"))
                try:
                    fn()
                except Exception as exc:
                    print(f"Error: {exc}")
                finally:
                    self.speaker.wait()
                    self.events.put(("status", "Listening" if self.listening else "Idle"))
                    if refresh:
                        self.events.put(("accounts",))
        threading.Thread(target=task, daemon=True).start()

    def _process(self, text):
        if app.handle_command(text):
            self.events.put(("exit",))

    def listen_once(self):
        if self.listening:
            return
        self.listening = True
        threading.Thread(target=self._listen_loop, daemon=True).start()

    def _listen_loop(self):
        try:
            while True:
                self.speaker.wait()  # don't let the mic hear Pheobe speak
                self.events.put(("status", "Listening"))
                text = app.listen()
                if text:
                    with self.cmd_lock:
                        self.events.put(("status", "Thinking"))
                        self._process(text)
                        self.speaker.wait()
                else:
                    why = sp.last_error
                    if why == "network":
                        self.events.put(("note",
                            "Can't reach the speech recognition service (no internet?). "
                            "Voice needs an internet connection - check it, or type your command."))
                        self.events.put(("handsfree_off",))
                        break
                    if why == "mic":
                        self.events.put(("note", "Microphone problem - check it is connected and allowed."))
                        self.events.put(("handsfree_off",))
                        break
                    if why == "unclear":
                        self.events.put(("note", "Didn't catch that."))
                    elif not self.handsfree:
                        self.events.put(("note", "I didn't hear anything."))
                if not self.handsfree:
                    break
        except Exception as exc:
            self.events.put(("note", f"Microphone problem: {exc}"))
        finally:
            self.listening = False
            self.events.put(("status", "Idle"))

    def _toggle_mute(self):
        self.speaker.muted = self.mute_var.get()

    def _toggle_handsfree(self):
        self.handsfree = self.hf_var.get()
        if self.handsfree:
            self.listen_once()

    # ----- event pump -----
    def _poll(self):
        try:
            while True:
                kind, *rest = self.events.get_nowait()
                if kind == "line":
                    self._handle_line(rest[0])
                elif kind == "status":
                    self.set_status(rest[0])
                elif kind == "note":
                    self.add_msg("note", rest[0])
                elif kind == "handsfree_off":
                    self.handsfree = False
                    self.hf_var.set(False)
                elif kind == "accounts":
                    self.refresh_accounts()
                elif kind == "exit":
                    self.after(1500, self.destroy)
        except queue.Empty:
            pass
        if app.waiting_for_account:
            if not self.banner.winfo_ismapped():
                self.banner.pack(fill="x", padx=24, pady=(0, 4), before=self.chat.master)
        elif self.banner.winfo_ismapped():
            self.banner.pack_forget()
        self.after(50, self._poll)

    def _handle_line(self, line):
        if line.startswith("You:"):
            self.add_msg("you", line[4:].strip())
        elif line.startswith(("Phoebe:", "Pheobe:")):
            self.add_msg("bot", line.split(":", 1)[1].strip())
        elif line.startswith("NLP Intent:"):
            m = re.match(r"NLP Intent:\s*(\S+)\s*\|\s*Confidence:\s*([\d.]+)", line)
            if m:
                self.add_msg("meta", f"intent: {m.group(1)}  |  {float(m.group(2)) * 100:.0f}% confidence", "meta")
        elif line.startswith("Searching for"):
            self.set_status("Searching")
            self.add_msg("note", line)
        elif line.startswith(("Listening", "Speech recognition service error",
                              "Could not understand the audio", "Microphone error")):
            pass  # reported once, in plain words, by the listen loop
        else:
            self.add_msg("note", line)

    def _animate(self):
        self.pulse ^= 1
        if self.status == "Listening":
            self.mic.itemconfig(self.mic_circle, fill=RED if self.pulse else "#c93a49")
        else:
            self.mic.itemconfig(self.mic_circle, fill=ACCENT)
        self.after(500, self._animate)


if __name__ == "__main__":
    PheobeGUI().mainloop()
