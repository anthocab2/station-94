# Station 94   /   04   Wireframe cube
import os, sys
if "tkinter" not in sys.builtin_module_names:
    os.execv("/usr/local/bin/tkpython",
             ["tkpython"] + sys.argv)

from Tkinter import *
from math import sin, cos

v = Tk()
v.title("Wireframe Cube")
v.geometry("+155+62")
c = Canvas(v, {"width":470, "height":366, "bg":"#020a17"})
Pack.config(c)
# Try a different step, color or tilt.
step = 0.04
tilt = 0.45
paused = 0
shade = 0
colors = ["#39ff90", "#ffcc55", "#4aebff", "#ff799d"]

def pause():
    global paused
    paused = 1 - paused
    if paused:
        toggle["text"] = "Resume"
    else:
        toggle["text"] = "Pause"

def reverse():
    global step
    step = -step

def change_color():
    global shade
    shade = (shade + 1) % len(colors)

def control(label, action):
    b = Button(v, {"text":label, "command":action,
        "font":"10x20", "width":10})
    Pack.config(b, {"side":"left", "expand":1, "fill":"x"})
    return b

toggle = control("Pause", pause)
control("Reverse", reverse)
control("Color", change_color)
control("Close", v.quit)

vertices = [
    (-1,-1,-1), (1,-1,-1), (1,1,-1), (-1,1,-1),
    (-1,-1, 1), (1,-1, 1), (1,1, 1), (-1,1, 1)
]
edges = [
    (0,1), (1,2), (2,3), (3,0),
    (4,5), (5,6), (6,7), (7,4),
    (0,4), (1,5), (2,6), (3,7)
]

# Rotate a point in one plane, in radians.
def rotate(x, z, a):
    u = x*cos(a) - z*sin(a)
    w = x*sin(a) + z*cos(a)
    return u, w

def draw(a):
    screen = []
    for x, y, z in vertices:
        x, z = rotate(x, z, a)
        y, z = rotate(y, z, tilt)
        # Distant vertices look smaller.
        k = 405.0 / (5 + z)
        px = 235 + int(x*k)
        py = 183 - int(y*k)
        screen.append((px, py))

    c.delete("all")
    pen = {"fill":colors[shade], "width":2}
    for i, j in edges:
        c.create_line(screen[i], screen[j], pen)
    if not paused:
        a = a + step
    v.after(40, draw, a)

draw(0.6)
v.mainloop()
