"""Shared editable folder selector with root-scoped recent folders."""
from tkinter import ttk

from tb2.directory_validation import validate_directory
from tb2.settings import load_folder_choices, remember_last_folder


class FolderCombobox(ttk.Combobox):
    def __init__(self, parent, *, textvariable):
        super().__init__(parent, textvariable=textvariable, postcommand=self.refresh)
        self.refresh()
        self.bind("<<ComboboxSelected>>", self._selected)

    def refresh(self):
        self.configure(values=load_folder_choices())

    def remember(self, folder):
        remember_last_folder(folder)
        self.refresh()

    def _selected(self, _event):
        folder = self.get()
        if validate_directory(self.winfo_toplevel(), folder, "last_folder"):
            self.remember(folder)
