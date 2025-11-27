import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox, simpledialog
import os
import json

class FindReplaceDialog(tk.Toplevel):
    def __init__(self, master, notepad_app):
        super().__init__(master)
        self.notepad_app = notepad_app
        self.transient(master)
        self.title("Find and Replace")
        self.resizable(False, False)
        
        self.search_start_index = '1.0'

        main_x = master.winfo_x()
        main_y = master.winfo_y()
        self.geometry(f"+{main_x + 100}+{main_y + 100}")

        self.create_widgets()
        
        self.protocol("WM_DELETE_WINDOW", self.close_dialog)
        self.text_find.focus_set()

    def create_widgets(self):
        input_frame = tk.Frame(self)
        input_frame.pack(padx=10, pady=10, fill='x')

        tk.Label(input_frame, text="Find:").grid(row=0, column=0, sticky='w', padx=5, pady=2)
        self.text_find = tk.Entry(input_frame, width=30)
        self.text_find.grid(row=0, column=1, sticky='ew', padx=5, pady=2)

        tk.Label(input_frame, text="Replace:").grid(row=1, column=0, sticky='w', padx=5, pady=2)
        self.text_replace = tk.Entry(input_frame, width=30)
        self.text_replace.grid(row=1, column=1, sticky='ew', padx=5, pady=2)

        button_frame = tk.Frame(self)
        button_frame.pack(padx=10, pady=5)

        tk.Button(button_frame, text="Find Next", width=10, command=self.on_find_next).pack(side='left', padx=3)
        tk.Button(button_frame, text="Replace", width=10, command=self.on_replace).pack(side='left', padx=3)
        tk.Button(button_frame, text="Replace All", width=10, command=self.on_replace_all).pack(side='left', padx=3)
        tk.Button(button_frame, text="Close", width=10, command=self.close_dialog).pack(side='left', padx=3)
        
        self.text_find.bind('<Return>', lambda e: self.on_find_next())

    def close_dialog(self):
        self.notepad_app.text_area.tag_remove('found', '1.0', tk.END)
        self.destroy()

    def on_find_next(self):
        target = self.text_find.get()
        if not target:
            return

        text_widget = self.notepad_app.text_area
        
        text_widget.tag_remove('found', '1.0', tk.END)
        
        current_selection = text_widget.tag_ranges(tk.SEL)
        if current_selection:
            self.search_start_index = current_selection[1]
        else:
            self.search_start_index = text_widget.index(tk.INSERT)
        
        start_pos = text_widget.search(target, self.search_start_index, stopindex=tk.END)

        if not start_pos:
            start_pos = text_widget.search(target, '1.0', stopindex=tk.END)
            if not start_pos:
                messagebox.showinfo("Find", f"'{target}' not found.")
                self.search_start_index = '1.0'
                return

        end_pos = f"{start_pos}+{len(target)}c"
        
        text_widget.tag_add('found', start_pos, end_pos)
        text_widget.tag_config('found', background='yellow', foreground='black')
        
        text_widget.tag_add(tk.SEL, start_pos, end_pos)
        text_widget.mark_set(tk.INSERT, end_pos)
        text_widget.see(start_pos)
        
        self.search_start_index = end_pos
        text_widget.focus_set()

    def on_replace(self):
        target = self.text_find.get()
        replacement = self.text_replace.get()
        text_widget = self.notepad_app.text_area
        
        try:
            current_selection_start = text_widget.index(tk.SEL_FIRST)
            current_selection_end = text_widget.index(tk.SEL_LAST)
            selected_text = text_widget.get(current_selection_start, current_selection_end)
            
            if selected_text == target:
                text_widget.delete(current_selection_start, current_selection_end)
                text_widget.insert(current_selection_start, replacement)
                self.notepad_app.is_modified = True
                self.notepad_app.update_title()
                
                self.on_find_next()
            else:
                messagebox.showinfo("Replace", "Current selection does not match search term. Press 'Find Next' first.")
        except tk.TclError:
            messagebox.showinfo("Replace", "No text selected to replace. Press 'Find Next' first.")

    def on_replace_all(self):
        target = self.text_find.get()
        replacement = self.text_replace.get()
        text_widget = self.notepad_app.text_area
        
        if not target:
            return

        content = text_widget.get('1.0', tk.END)
        new_content, count = content.replace(target, replacement, content.count(target)), content.count(target)

        if count > 0:
            text_widget.delete('1.0', tk.END)
            text_widget.insert('1.0', new_content)
            messagebox.showinfo("Replace All", f"Replaced {count} occurrence(s) of '{target}'.")
            self.notepad_app.is_modified = True
            self.notepad_app.update_title()
            text_widget.tag_remove('found', '1.0', tk.END)
        else:
            messagebox.showinfo("Replace All", f"'{target}' not found.")
            
        text_widget.focus_set()

# ----------------------------------------------------------------------
# ----------------------------------------------------------------------

class Notepad:
    def __init__(self, root):
        self.root = root
        self.current_file = None
        self.is_modified = False

        self.config_file = os.path.join(os.path.expanduser("~"), ".notepad_config.json")
        self.recent_files = self.load_recent_files()

        self.root.title("Simple Python Notepad")
        self.root.geometry("800x600")

        self.create_menu_bar()

        self.text_area = scrolledtext.ScrolledText(
            self.root,
            wrap=tk.WORD,
            font=("Consolas", 12),
            undo=True,
            maxundo=-1
        )
        self.text_area.pack(expand=True, fill='both')

        self.create_status_bar()

        self.text_area.bind('<<Modified>>', self.on_text_modified)
        self.text_area.bind('<KeyRelease>', self.update_status_bar)
        self.text_area.bind('<ButtonRelease>', self.update_status_bar)
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.setup_shortcuts()
        self.update_status_bar()

    def create_menu_bar(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        self.file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=self.file_menu)
        self.file_menu.add_command(label="New", command=self.new_file, accelerator="Ctrl+N")
        self.file_menu.add_command(label="Open", command=self.open_file, accelerator="Ctrl+O")
        self.file_menu.add_command(label="Save", command=self.save_file, accelerator="Ctrl+S")
        self.file_menu.add_command(label="Save As", command=self.save_as_file, accelerator="Ctrl+Shift+S")
        self.file_menu.add_separator()

        self.update_recent_files_menu()

        self.file_menu.add_separator()
        self.file_menu.add_command(label="Exit", command=self.on_closing, accelerator="Alt+F4")

        edit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Edit", menu=edit_menu)
        edit_menu.add_command(label="Undo", command=self.undo, accelerator="Ctrl+Z")
        edit_menu.add_command(label="Redo", command=self.redo, accelerator="Ctrl+Y")
        edit_menu.add_separator()
        edit_menu.add_command(label="Cut", command=self.cut, accelerator="Ctrl+X")
        edit_menu.add_command(label="Copy", command=self.copy, accelerator="Ctrl+C")
        edit_menu.add_command(label="Paste", command=self.paste, accelerator="Ctrl+V")
        edit_menu.add_separator()
        edit_menu.add_command(label="Select All", command=self.select_all, accelerator="Ctrl+A")
        edit_menu.add_command(label="Find", command=self.find_text, accelerator="Ctrl+F")
        edit_menu.add_command(label="Replace", command=self.replace_text, accelerator="Ctrl+H")
        edit_menu.add_separator()
        edit_menu.add_command(label="Go to Line", command=self.go_to_line, accelerator="Ctrl+G")

    def create_status_bar(self):
        self.status_bar = tk.Label(
            self.root,
            text="Line: 1 | Column: 1 | Characters: 0",
            anchor=tk.W,
            relief=tk.SUNKEN,
            bd=1
        )
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def setup_shortcuts(self):
        self.root.bind('<Control-n>', lambda e: self.new_file())
        self.root.bind('<Control-o>', lambda e: self.open_file())
        self.root.bind('<Control-s>', lambda e: self.save_file())
        self.root.bind('<Control-Shift-S>', lambda e: self.save_as_file())
        self.root.bind('<Control-f>', lambda e: self.find_text())
        self.root.bind('<Control-h>', lambda e: self.replace_text())
        self.root.bind('<Control-a>', lambda e: self.select_all())
        self.root.bind('<Control-g>', lambda e: self.go_to_line())

    # --- File Operations ---

    def new_file(self):
        if self.check_unsaved_changes():
            self.text_area.delete(1.0, tk.END)
            self.current_file = None
            self.is_modified = False
            self.update_title()
            self.update_status_bar()

    def open_file(self):
        if not self.check_unsaved_changes():
            return

        file_path = filedialog.askopenfilename(
            defaultextension=".txt",
            filetypes=[
                ("Text Files", "*.txt"),
                ("Python Files", "*.py"),
                ("All Files", "*.*")
            ]
        )

        if file_path:
            self.load_file(file_path)

    def save_file(self):
        if self.current_file:
            return self.save_to_file(self.current_file)
        else:
            return self.save_as_file()

    def save_as_file(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[
                ("Text Files", "*.txt"),
                ("Python Files", "*.py"),
                ("All Files", "*.*")
            ]
        )

        if file_path:
            return self.save_to_file(file_path)
        return False

    def save_to_file(self, file_path):
        try:
            content = self.text_area.get(1.0, tk.END)
            with open(file_path, 'w', encoding='utf-8') as file:
                file.write(content)
            self.current_file = file_path
            self.is_modified = False
            self.update_title()
            self.add_to_recent_files(file_path)
            return True
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save file:\n{str(e)}")
            return False

    def load_file(self, file_path):
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
                self.text_area.delete(1.0, tk.END)
                self.text_area.insert(1.0, content)
                self.current_file = file_path
                self.is_modified = False
                self.update_title()
                self.update_status_bar()
                self.add_to_recent_files(file_path)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open file:\n{str(e)}")

    # --- Edit Operations ---

    def undo(self):
        try:
            self.text_area.edit_undo()
        except tk.TclError:
            pass

    def redo(self):
        try:
            self.text_area.edit_redo()
        except tk.TclError:
            pass

    def cut(self):
        try:
            self.text_area.event_generate("<<Cut>>")
        except tk.TclError:
            pass

    def copy(self):
        try:
            self.text_area.event_generate("<<Copy>>")
        except tk.TclError:
            pass

    def paste(self):
        try:
            self.text_area.event_generate("<<Paste>>")
        except tk.TclError:
            pass

    def select_all(self):
        self.text_area.tag_add(tk.SEL, "1.0", tk.END)
        self.text_area.mark_set(tk.INSERT, "1.0")
        self.text_area.see(tk.INSERT)
        return 'break'

    def find_text(self):
        for widget in self.root.winfo_children():
            if isinstance(widget, FindReplaceDialog):
                widget.lift()
                return
        
        FindReplaceDialog(self.root, self)

    def replace_text(self):
        self.find_text()

    def go_to_line(self):
        line_number = simpledialog.askinteger("Go to Line", "Enter line number:")
        if line_number:
            try:
                self.text_area.mark_set(tk.INSERT, f"{line_number}.0")
                self.text_area.see(tk.INSERT)
                self.text_area.focus()
                self.update_status_bar()
            except tk.TclError:
                messagebox.showerror("Error", "Invalid line number")

    # --- Recent Files Management ---

    def load_recent_files(self):
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    return [f for f in config.get('recent_files', []) if os.path.exists(f)]
            return []
        except Exception:
            return []

    def save_recent_files(self):
        try:
            config = {'recent_files': self.recent_files}
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2)
        except Exception:
            pass

    def add_to_recent_files(self, file_path):
        file_path = os.path.abspath(file_path)

        if file_path in self.recent_files:
            self.recent_files.remove(file_path)

        self.recent_files.insert(0, file_path)

        self.recent_files = self.recent_files[:5]

        self.save_recent_files()

        self.update_recent_files_menu()

    def update_recent_files_menu(self):
        try:
            while self.file_menu.index(tk.END) > 5:
                self.file_menu.delete(5)
        except Exception:
            pass

        if self.recent_files:
            for i, file_path in enumerate(self.recent_files, 1):
                filename = os.path.basename(file_path)
                if len(filename) > 40:
                    filename = filename[:37] + "..."

                self.file_menu.insert_command(
                    4 + i,
                    label=f"{i}. {filename}",
                    command=lambda f=file_path: self.open_recent_file(f)
                )

    def open_recent_file(self, file_path):
        if not self.check_unsaved_changes():
            return

        if os.path.exists(file_path):
            self.load_file(file_path)
        else:
            messagebox.showerror("Error", f"File not found:\n{file_path}")
            if file_path in self.recent_files:
                self.recent_files.remove(file_path)
                self.save_recent_files()
                self.update_recent_files_menu()

    # --- Helper Methods ---

    def on_text_modified(self, event=None):
        if self.text_area.edit_modified():
            self.is_modified = True
            self.update_title()
            self.text_area.edit_modified(False)

    def update_title(self):
        filename = os.path.basename(self.current_file) if self.current_file else "Untitled"
        modified_marker = "*" if self.is_modified else ""
        self.root.title(f"{modified_marker}{filename} - Simple Python Notepad")

    def update_status_bar(self, event=None):
        cursor_position = self.text_area.index(tk.INSERT)
        line, column = cursor_position.split('.')

        char_count = len(self.text_area.get(1.0, tk.END)) - 1
        
        content = self.text_area.get(1.0, tk.END).strip()
        word_count = len(content.split()) if content else 0

        self.status_bar.config(
            text=f"Line: {line} | Col: {int(column) + 1} | Chars: {char_count} | Words: {word_count}"
        )

    def check_unsaved_changes(self):
        if self.is_modified:
            response = messagebox.askyesnocancel(
                "Unsaved Changes",
                "Do you want to save changes before continuing?"
            )

            if response is None:
                return False
            elif response:
                return self.save_file()
        return True

    def on_closing(self):
        if self.check_unsaved_changes():
            self.root.destroy()

# --- Main Application Entry Point ---
if __name__ == "__main__":
    root = tk.Tk()
    app = Notepad(root)
    root.mainloop()