"""Tema desktop compartilhado; mantém símbolos e paletas de cada especialista."""
from tkinter import ttk
FUNDO="#0A1428"
PAINEL="#162740"
BORDA="#31445F"
TEXTO="#E4EDF8"
SECUNDARIO="#A8BBD2"
def instalar(root,cor):
    style=ttk.Style(root);style.theme_use("clam")
    root.configure(bg=FUNDO)
    root.option_add("*Toplevel.background",FUNDO)
    root.option_add("*Listbox.background",PAINEL)
    root.option_add("*Listbox.foreground",TEXTO)
    root.option_add("*Listbox.selectBackground","#31516E")
    root.option_add("*Listbox.selectForeground","#FFFFFF")
    root.option_add("*Text.background",PAINEL)
    root.option_add("*Text.foreground",TEXTO)
    root.option_add("*Text.insertBackground",TEXTO)
    root.option_add("*Text.highlightThickness",1)
    root.option_add("*Text.highlightBackground",BORDA)
    root.option_add("*Text.highlightColor",cor)
    root.option_add("*Text.borderWidth",0)
    style.configure(".",background=FUNDO,foreground=TEXTO,font=("Segoe UI",10))
    style.configure("TFrame",background=FUNDO)
    style.configure("TLabel",background=FUNDO,foreground=TEXTO)
    style.configure("Muted.TLabel",foreground=SECUNDARIO)
    style.configure("Section.TLabel",foreground=cor,font=("Segoe UI",11,"bold"))
    style.configure("TButton",background=PAINEL,foreground=TEXTO,bordercolor=BORDA,padding=(9,6),relief="flat")
    style.map("TButton",background=[("disabled",FUNDO),("pressed","#324B68"),("active","#243D58")],foreground=[("disabled",SECUNDARIO),("active","#FFFFFF")],bordercolor=[("focus",cor)])
    style.configure("Accent.TButton",background=cor,foreground="#071321",bordercolor=cor,padding=(9,6))
    style.map("Accent.TButton",background=[("disabled",PAINEL),("pressed","#9CB4D0"),("active","#C8D9EA")],foreground=[("disabled",SECUNDARIO),("active","#071321")])
    style.configure("TCheckbutton",background=FUNDO,foreground=TEXTO,padding=4)
    style.map("TCheckbutton",background=[("active",PAINEL)],foreground=[("active",TEXTO)])
    style.configure("TEntry",fieldbackground=PAINEL,foreground=TEXTO,insertcolor=TEXTO,bordercolor=BORDA,padding=4)
    style.configure("TCombobox",fieldbackground=PAINEL,foreground=TEXTO,arrowcolor=cor,background=PAINEL,padding=4)
    style.map("TCombobox",fieldbackground=[("readonly",PAINEL)],foreground=[("readonly",TEXTO)])
    style.configure("TScale",background=FUNDO,troughcolor=PAINEL,sliderlength=20)
    style.configure("TLabelframe",background=FUNDO,bordercolor=BORDA)
    style.configure("TLabelframe.Label",background=FUNDO,foreground=cor)
    style.configure("Treeview",background=PAINEL,fieldbackground=PAINEL,foreground=TEXTO,rowheight=27,bordercolor=BORDA)
    style.configure("Treeview.Heading",background="#253B55",foreground=TEXTO,padding=5)
    style.map("Treeview",background=[("selected","#31516E")],foreground=[("selected","#FFFFFF")])
    return style
