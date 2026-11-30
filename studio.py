"""Desktop interface for OpenVideo Studio. Requires Python's Tkinter module."""
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

import openvideo


class Studio(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('OpenVideo Studio — 0.2.0')
        self.geometry('680x460')
        self.minsize(530, 440)
        self.events = queue.Queue()
        self.mode = tk.StringVar(value='Portrait video')
        self.source = tk.StringVar()
        self.destination = tk.StringVar()
        self.subtitle = tk.StringVar()
        self.start = tk.StringVar(value='0')
        self.duration = tk.StringVar(value='10')
        self.overwrite = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value='Ready')
        frame = ttk.Frame(self, padding=20)
        frame.pack(fill='both', expand=True)
        frame.columnconfigure(1, weight=1)
        ttk.Label(frame, text='OpenVideo Studio', font=('TkDefaultFont', 19, 'bold')).grid(row=0, column=0, columnspan=3, sticky='w')
        ttk.Label(frame, text='Local video editing · No cloud upload').grid(row=1, column=0, columnspan=3, sticky='w', pady=(0, 18))
        ttk.Label(frame, text='Operation').grid(row=2, column=0, sticky='w')
        selector = ttk.Combobox(frame, textvariable=self.mode, values=('Portrait video', 'Trim video', 'Burn subtitles', 'Batch portrait'), state='readonly')
        selector.grid(row=2, column=1, columnspan=2, sticky='ew', pady=5)
        self.path_row(frame, 3, 'Input', self.source, self.choose_source)
        self.path_row(frame, 4, 'Output', self.destination, self.choose_destination)
        self.path_row(frame, 5, 'SRT subtitles', self.subtitle, self.choose_subtitle)
        ttk.Label(frame, text='Start (seconds)').grid(row=6, column=0, sticky='w')
        ttk.Entry(frame, textvariable=self.start).grid(row=6, column=1, sticky='ew', pady=5)
        ttk.Label(frame, text='Duration (seconds)').grid(row=7, column=0, sticky='w')
        ttk.Entry(frame, textvariable=self.duration).grid(row=7, column=1, sticky='ew', pady=5)
        ttk.Checkbutton(frame, text='Replace existing output', variable=self.overwrite).grid(row=8, column=1, sticky='w', pady=5)
        self.run_button = ttk.Button(frame, text='Process video', command=self.run)
        self.run_button.grid(row=9, column=0, columnspan=3, sticky='ew', pady=(12, 8))
        self.progress = ttk.Progressbar(frame, mode='indeterminate')
        self.progress.grid(row=10, column=0, columnspan=3, sticky='ew')
        ttk.Label(frame, textvariable=self.status, wraplength=490).grid(row=11, column=0, columnspan=3, sticky='w', pady=8)
        self.running = False
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.after(100, self.poll)

    def path_row(self, parent, row, label, variable, callback):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky='w')
        ttk.Entry(parent, textvariable=variable).grid(row=row, column=1, sticky='ew', padx=6, pady=5)
        ttk.Button(parent, text='Browse', command=callback).grid(row=row, column=2)

    def choose_source(self):
        path = filedialog.askdirectory() if self.mode.get() == 'Batch portrait' else filedialog.askopenfilename(filetypes=[('Video', '*.mp4 *.mov *.mkv *.webm *.avi *.m4v'), ('All files', '*')])
        if path:
            self.source.set(path)
            p = Path(path)
            self.destination.set(str(p / 'exports' if self.mode.get() == 'Batch portrait' else p.with_name(p.stem + '.edited.mp4')))

    def choose_destination(self):
        path = filedialog.askdirectory() if self.mode.get() == 'Batch portrait' else filedialog.asksaveasfilename(defaultextension='.mp4', filetypes=[('MP4 video', '*.mp4')])
        if path:
            self.destination.set(path)

    def choose_subtitle(self):
        path = filedialog.askopenfilename(filetypes=[('SRT subtitles', '*.srt')])
        if path:
            self.subtitle.set(path)

    def run(self):
        mode = self.mode.get()
        source, dest, srt = self.source.get().strip(), self.destination.get().strip(), self.subtitle.get().strip()
        overwrite = self.overwrite.get()
        if not source or not dest or (mode == 'Burn subtitles' and not srt):
            messagebox.showerror('Missing input', 'Select all required files or folders.')
            return
        try:
            if mode == 'Trim video':
                start, duration = openvideo.seconds(self.start.get()), openvideo.positive_seconds(self.duration.get())
        except Exception as exc:
            messagebox.showerror('Invalid time', str(exc))
            return
        def worker():
            try:
                if mode == 'Portrait video':
                    openvideo.reels(source, dest, overwrite=overwrite)
                elif mode == 'Trim video':
                    openvideo.trim(source, dest, start, duration, overwrite=overwrite)
                elif mode == 'Burn subtitles':
                    openvideo.subtitles(source, dest, srt, overwrite=overwrite)
                else:
                    failures = openvideo.batch_reels(source, dest, overwrite=overwrite)
                    if failures:
                        raise RuntimeError(f'{len(failures)} failed; successful exports are retained. First failure: {failures[0][1]}')
                self.events.put((True, f'Export finished: {dest}'))
            except Exception as exc:
                self.events.put((False, str(exc)))
        self.running = True
        self.run_button.configure(state='disabled')
        self.status.set('Processing…')
        self.progress.start(12)
        threading.Thread(target=worker, daemon=True).start()

    def poll(self):
        try:
            ok, message = self.events.get_nowait()
            self.running = False
            self.progress.stop()
            self.run_button.configure(state='normal')
            self.status.set(message)
            if not ok:
                messagebox.showerror('Export error', message)
        except queue.Empty:
            pass
        self.after(100, self.poll)

    def close(self):
        if self.running:
            messagebox.showinfo('Export running', 'Please let the current export finish before closing.')
        else:
            self.destroy()


if __name__ == '__main__':
    Studio().mainloop()
