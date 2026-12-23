# Station 94   /   05   Orbit lab
# Change the radius or the angular speed.
import os, sys
if "tkinter" not in sys.builtin_module_names:
    os.execv("/usr/local/bin/tkpython",
             ["tkpython"] + sys.argv)
from Tkinter import *
from math import cos, sin

v = Tk()
v.title("Orbit Lab")
v.geometry("+155+58")
c = Canvas(v, {"width":470, "height":370,
               "bg":"#030921"})
Pack.config(c)
paused = 0

def pause():
    global paused
    paused = 1 - paused
    if paused:
        toggle["text"] = "Resume"
    else:
        toggle["text"] = "Pause"

toggle = Button(v, {"text":"Pause", "font":"10x20",
                    "command":pause, "width":14})
Pack.config(toggle, {"side":"left"})
quit_button = Button(v, {"text":"Close",
    "command":v.quit, "width":14, "font":"10x20"})
Pack.config(quit_button, {"side":"right"})

def disk(x, y, r, color):
    c.create_oval(x-r, y-r, x+r, y+r,
        {"fill":color, "outline":color})

def draw(angle):
    if not paused:
        c.delete("all")
        for i in range(42):
            disk((i*83)%470, (i*i*41)%370, 1, "#687ba4")
        c.create_oval(85,35,385,335,{"outline":"#335599"})
        disk(235,185,30,"orange")
        disk(231,181,24,"yellow")
        x = 235 + int(150*cos(angle))
        y = 185 + int(150*sin(angle))
        disk(x,y,12,"cyan")
        disk(x+int(24*cos(angle*7)),
             y+int(24*sin(angle*7)),4,"white")
        angle = angle + 0.023
    v.after(50, draw, angle)

draw(0.0)
v.mainloop()
