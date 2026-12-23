# Station 94. Tcl 7.3 and Tk 3.6 on an 800 x 600 display.
cd $env(HOME)/Taller
set azul #001ba6
set mar #001473
set agua #65ffff
set sol #ffff72
set gris #c8cbd0
set tinta #001135
set nombre hello.py
set copia ""
set nuevo 0
set marcha 0
set sucio 0
set medio 9x15bold
set grande 10x20
set codigo 12x24
set estado "Change the greeting and press F5."
wm title . "Station 94   /   Python Workshop"
wm iconname . Workshop
wm geometry . 770x538+10+10
. configure -bg $mar
proc boton {w txt cmd} {
    global gris tinta medio
    button $w -text $txt -command $cmd -bg $gris -fg $tinta -font $medio -activebackground #e7efff -activeforeground $tinta -padx 7 -pady 5 -bd 2
    pack $w -side left -padx 2 -pady 3
}
proc lanzar {app} {
    cerrar
    exec taller $app &
}
proc aviso {txt} {
    global estado marcha
    set estado $txt
    incr marcha
    animar $marcha 0
}
proc animar {id paso} {
    global marcha mar agua sol
    if {$id != $marcha} {return}
    set n 0
    foreach color [list $agua $sol #ff8a63] {
        if {$paso == $n} {set color white}
        .pie.l$n configure -bg $color
        incr n
    }
    if {$paso < 3} {after 125 [list animar $id [expr $paso+1]]}
}
proc fuente {} {return [.c get 1.0 end]}
proc situar {} {
    global nombre copia nuevo sucio
    set pos [split [.c index insert] .]
    .pie.pos configure -text [format "Ln %d   Col %d" [lindex $pos 0] [expr [lindex $pos 1]+1]]
    set sucio [expr $nuevo || [string compare [fuente] $copia] != 0]
    if {$sucio} {set marca " *"} else {set marca ""}
    .doc.nombre configure -text " $nombre$marca "
}
proc color {i} {
    set iz [.c index "$i linestart"]
    set de [.c index "$i lineend"]
    .c tag remove orden $iz $de
    .c tag remove cadena $iz $de
    .c tag remove nota $iz $de
    set linea [.c get $iz $de]
    if {[regexp {^[ 	]*#} $linea]} {
        .c tag add nota $iz $de
    } else {
        if {[regexp {^([ 	]*)(print|def|if|else|from|import|for|while|return|class|try|except)([^a-zA-Z0-9_]|$)} $linea todo espacios clave]} {
            set a [string length $espacios]
            set b [expr $a+[string length $clave]]
            .c tag add orden "$iz + $a chars" "$iz + $b chars"
        }
        if {[regexp -indices {["'][^"']*["']} $linea rango]} {
            set a [lindex $rango 0]
            set b [expr [lindex $rango 1]+1]
            .c tag add cadena "$iz + $a chars" "$iz + $b chars"
        }
    }
}
proc actualizar {} {
    color insert
    color "insert - 1 line"
    situar
}
proc mover {pos} {
    .c mark set insert $pos
    .c tag remove sel 1.0 end
    .c yview -pickplace insert
    situar
}
# Tk 3.6 predates the built-in undo stack. Keep small buffers in memory.
set undoStack {}
set redoStack {}
set lesson 0
proc remember {} {
    global undoStack redoStack
    set redoStack {}
    set text [fuente]
    if {[string length $text] > 16000} {set undoStack {}; return}
    set snapshot [list $text [.c index insert]]
    set undoStack [linsert [lrange $undoStack 0 10] 0 $snapshot]
}
proc repaint {} {
    set lines [lindex [split [.c index end] .] 0]
    for {set j 1} {$j <= $lines && $j <= 250} {incr j} {color $j.0}
    situar
}
proc recall {back} {
    global undoStack redoStack
    if {[winfo exists .op]} {return}
    if {$back} {
        if {![llength $undoStack]} {aviso "Nothing left to undo."; return}
        set step [lindex $undoStack 0]
        set undoStack [lrange $undoStack 1 end]
        set redoStack [linsert $redoStack 0 [list [fuente] [.c index insert]]]
        aviso "Undone. Ctrl+Y redoes the edit."
    } else {
        if {![llength $redoStack]} {aviso "Nothing left to redo."; return}
        set step [lindex $redoStack 0]
        set redoStack [lrange $redoStack 1 end]
        set undoStack [linsert $undoStack 0 [list [fuente] [.c index insert]]]
        aviso "Redone."
    }
    .c delete 1.0 end
    .c insert 1.0 [lindex $step 0]
    mover [lindex $step 1]
    repaint
    focus .c
}
proc newline {} {
    set line [.c get "insert linestart" insert]
    set indent ""
    regexp {^[ ]*} $line indent
    if {[regexp {:[ ]*$} $line] && ![regexp {^[ ]*#} $line]} {
        append indent "    "
    }
    escribir "\n$indent"
}
proc duplicate {} {
    global nombre copia nuevo lesson
    if {[winfo exists .op]} {return 0}
    set stem [string range [file rootname $nombre] 0 20]
    set i 1
    while {[file exists [format "./%s_%d.py" $stem $i]]} {incr i}
    set nombre [format "%s_%d.py" $stem $i]
    set nuevo 1
    set lesson 0
    situar
    focus .c
    return 1
}
proc saveCopy {} {
    global nombre
    if {[duplicate] && [guardar]} {aviso "Your copy: $nombre   /   Edit it and press F5."}
}
proc escribir {txt} {
    if {[string length $txt] == 0} {return}
    remember
    catch {.c delete sel.first sel.last}
    .c insert insert $txt
    .c yview -pickplace insert
    actualizar
}
proc borrar {antes} {
    remember
    if {[catch {.c delete sel.first sel.last}]} {
        if {$antes} {
            if {[.c compare insert > 1.0]} {.c delete insert-1c insert}
        } else {.c delete insert}
    }
    .c yview -pickplace insert
    actualizar
}
proc cerrar {} {
    if {[winfo exists .op]} {destroy .op}
    focus .c
}
proc cargar {f {sample 0}} {
    global nombre copia nuevo lesson undoStack redoStack
    cerrar
    set nuevo 0
    set s ""
    if {[file exists $f]} {
        if {[catch {set h [open ./$f r]; set s [read $h]; close $h}]} {
            aviso "Cannot read this file."
            return
        }
        if {[string compare [string index $s [expr [string length $s]-1]] "\n"] == 0} {
            set s [string range $s 0 [expr [string length $s]-2]]
        }
    } else {set nuevo 1}
    set lesson $sample
    if {[lsearch -exact {hello.py journal.py machine.py cube.py orbit.py} $f] >= 0} {set lesson 1}
    set undoStack {}
    set redoStack {}
    set nombre $f
    .c delete 1.0 end
    .c insert 1.0 $s
    set copia [fuente]
    set tope [lindex [split [.c index end] .] 0]
    for {set j 1} {$j <= $tope && $j < 250} {incr j} {color $j.0}
    mover "1.0 lineend"
    if {$lesson} {
        aviso "F5 runs. Edits save as a new copy. F3 copies now."
    } else {aviso "F2 saves. F5 saves and runs."}
}
proc guardar {} {
    global nombre copia nuevo lesson
    set s [fuente]
    if {$lesson && [string compare $s $copia] != 0} {
        if {![duplicate]} {return 0}
    }
    if {!$nuevo && [file exists $nombre] && [string compare $s $copia] == 0} {
        aviso "Saved in Taller / $nombre"
        return 1
    }
    if {$nuevo && [file exists $nombre]} {aviso "That file exists. Pick a new name."; return 0}
    if {!$nuevo && [file exists $nombre]} {
        if {[catch {set h [open ./$nombre r]; set visto [read $h]; close $h}]} {
            aviso "Cannot check this file."
            return 0
        }
        if {[string compare $visto $copia] && [string compare $visto "$copia\n"]} {
            aviso "File changed elsewhere. Reopen to reload."
            return 0
        }
    }
    set tmp .azul[pid].tmp
    if {[catch {
        set h [open $tmp w]
        puts $h $s
        close $h
        exec mv -f $tmp ./$nombre
    }]} {aviso "Save failed. Check free disk space."; return 0}
    set copia $s
    set nuevo 0
    situar
    aviso "Saved in Taller / $nombre"
    return 1
}
proc ejecutar {} {
    global nombre
    cerrar
    if {![guardar]} {return}
    aviso "Press F5 to run again."
    set geometry 65x12+65+214
    if {[string compare $nombre machine.py] == 0} {set geometry 73x16+20+130}
    exec xterm -title "Output   /   $nombre" -geometry $geometry -fn 10x20 -sb -sl 500 -bg #031131 -fg white -cr #ffff72 -e /usr/local/bin/probar $nombre &
}
proc seguir {} {
    global sucio
    situar
    if {!$sucio} {return 1}
    set v [tk_dialog .d "Workshop" "Save your changes?" "" 0 Save Cancel Discard]
    focus .c
    if {$v == 0} {return [guardar]}
    return [expr $v == 2]
}
proc apagar {} {
    if {[seguir]} {
        aviso "Shutting down..."
        exec taller Shutdown
        exit
    }
}
set turno 0
proc deslizar {id paso} {
    global turno
    if {$turno != $id || ![winfo exists .op]} {return}
    set y [lindex {0.468 0.484 0.497 0.505 0.51} $paso]
    place .op -relx 0.5 -rely $y -anchor center
    if {$paso < 4} {after 28 [list deslizar $id [expr $paso+1]]}
}
proc cuadro {titulo} {
    global gris mar grande
    cerrar
    frame .op -bg $gris -relief raised -bd 4
    global turno
    incr turno
    deslizar $turno 0
    label .op.t -bg $mar -fg white -font $grande -text $titulo -padx 32 -pady 5
    pack .op.t -fill x -padx 5 -pady 5
    raise .op
    focus .op
    bind .op <Escape> cerrar
}
proc fila {id etiqueta cmd} {
    global gris tinta grande
    button .op.$id -text $etiqueta -font $grande -bg $gris -fg $tinta -padx 14 -pady 2 -command $cmd
    pack .op.$id -fill x -padx 8 -pady 2
}
proc crear {} {
    set nom [string trim [.op.e get]]
    if {![regexp {\.py$} $nom]} {append nom .py}
    if {![regexp {^[a-zA-Z0-9_][a-zA-Z0-9_-]*\.py$} $nom] || [string length $nom] > 32} {
        .op.t configure -text "Use a short name, e.g. hello2"
    } elseif {[file exists $nom]} {
        .op.t configure -text "Already exists. Pick another name."
    } else {cargar $nom}
}
proc nuevoArchivo {} {
    if {![seguir]} {return}
    cuadro "New Python file"
    entry .op.e -font 10x20 -width 31 -relief sunken -bd 2
    pack .op.e -padx 12 -pady 8
    fila ok "Create" crear
    fila no "Cancel" cerrar
    focus .op.e
    bind .op.e <Return> crear
    bind .op.e <Escape> cerrar
}
proc abrir {{inicio 0}} {
    if {$inicio == 0 && ![seguir]} {return}
    cuadro "Open a program"
    set i 0
    foreach f [lsort [glob -nocomplain *.py]] {
        if {[regexp {^[a-zA-Z0-9_][a-zA-Z0-9_.-]*\.py$} $f]} {
            incr i
            if {$i <= $inicio} {continue}
            if {$i > $inicio+8} {fila mas "Next >>" [list abrir [expr $inicio+8]]; break}
            fila a$i $f [list cargar $f]
        }
    }
    if {$inicio > 0} {fila ant "<< Previous" [list abrir [expr $inicio-8]]}
    fila no "Cancel" cerrar
}
proc herramientas {} {
    cuadro "Tools"
    foreach app {Terminal Files Programs Journal Xedit Guide} {
        set title $app
        if {[string compare $app Programs]==0} {set title "My programs"}
        fila b$app $title [list lanzar $app]
    }
    fila close Back cerrar
}
proc demos {} {
    if {![seguir]} {return}
    cuadro "Example programs"
    fila a "01    Hello and division" {cargar hello.py 1}
    fila b "02    Write a journal   " {cargar journal.py 1}
    fila c "03    Inspect your PC   " {cargar machine.py 1}
    fila d "04    Wireframe cube    " {cargar cube.py 1}
    fila e "05    Orbit lab         " {cargar orbit.py 1}
    fila close Back cerrar
}
proc ayuda {} {
    cuadro "Quick start"
    message .op.m -width 535 -font 10x20 -fg #001135 -bg #c8cbd0 -text {F5 runs a program. Close its graphics window
and press Enter to return to this editor.

Examples save your edits as a separate copy.
F3 makes a copy now. F2 saves without running.
Ctrl+Z undoes an edit. Ctrl+Y redoes it.
Enter keeps the indentation after a colon.

Ctrl+A selects all. Ctrl+C copies, Ctrl+X cuts
and Ctrl+V pastes inside this editor.
For Windows text, use Paste code below.

Tools opens the terminal, files and guide.
Save before you choose Power off.}
    pack .op.m -padx 15 -pady 6
    fila close "Back to code" cerrar
}
set clip ""
proc copySelection {cut} {
    global clip
    if {[catch {set text [.c get sel.first sel.last]}]} {
        aviso "Select text first."
        return
    }
    set clip $text
    if {$cut} {
        remember
        .c delete sel.first sel.last
        actualizar
        aviso "Cut to editor. Press Ctrl+V to paste."
    } else {aviso "Copied in editor. Press Ctrl+V to paste."}
}
proc insertBlock {s} {
    escribir $s
    set stop [lindex [split [.c index end] .] 0]
    for {set j 1} {$j <= $stop && $j <= 250} {incr j} {color $j.0}
    situar
}
proc localPaste {} {
    global clip
    if {[string length $clip]} {
        insertBlock $clip
        aviso "Pasted. F2 saves changes."
    } else {aviso "Copy first, or use Paste code for Windows text."}
}
# Keyboard transfer. The guest never has access to the Windows clipboard.
# A visible receiving box owns the key events until validation or Escape.
proc receiveStart {} {
    global packet
    set packet ""
    cuadro "Receiving code"
    label .op.wait -text "  Keep this window open. Esc cancels.  " -bg #c8cbd0 -font 10x20
    pack .op.wait -padx 8 -pady 12
    frame .op.signal -height 10 -bg #ff00ff
    pack .op.signal -fill x -padx 6 -pady 6
    bind .op <Any-KeyPress> {receiveChar %A}
    bind .op <F10> receiveEnd
    bind .op <Escape> {cerrar; aviso "Transfer cancelled."}
}
proc receiveChar {ch} {
    global packet
    if {[string length $packet] > 16400} {return}
    if {[regexp {^[0-9a-f]$} $ch]} {append packet $ch}
}
proc receiveEnd {} {
    global packet
    cerrar
    set n [string length $packet]
    if {$n < 10 || $n%2 || [scan [string range $packet 0 7] "%4x%4x" size expected] != 2 || 2*$size+8 != $n} {
        aviso "Incomplete paste. No text inserted. Please retry."
        return
    }
    set text ""
    set sum 0
    for {set i 8} {$i < $n} {incr i 2} {
        scan [string range $packet $i [expr $i+1]] %x code
        if {$code != 10 && ($code < 32 || $code > 126)} {aviso "Invalid text. Paste cancelled."; return}
        append text [format %c $code]
        set sum [expr ($sum * 31 + $code) % 65521]
    }
    set packet ""
    if {$sum != $expected} {aviso "Text mismatch. Nothing pasted. Try again."; return}
    insertBlock $text
    aviso "Inserted $size characters. Review before F5."
}
frame .barra -bg $gris -bd 2 -relief raised
pack .barra -fill x
boton .barra.n New nuevoArchivo
boton .barra.a Open abrir
boton .barra.d Examples demos
.barra.d configure -bg #b1ddff
boton .barra.g "Save F2" guardar
boton .barra.e "Run F5" ejecutar
.barra.e configure -bg #9af2d0
proc letra {} {
    global tam
    set tam [expr 1-$tam]
    if {$tam} {
        if {[catch {.c configure -font {-misc-fixed-medium-r-semicondensed--26-240-75-75-c-*-iso8859-1}}]} {.c configure -font 12x24}
        aviso "Large type"
    } else {
        .c configure -font 10x20
        aviso "Medium type"
    }
    focus .c
}
boton .barra.l "Font" letra
boton .barra.t "Tools" herramientas
boton .barra.h "Help" ayuda
boton .barra.s "Power off" apagar
.barra.s configure -bg #ffd4ad
pack .barra.s -side right -padx 5
frame .pie -bg $agua
pack .pie -side bottom -fill x
foreach i {0 1 2} {
    frame .pie.l$i -width 8 -height 15 -bg $sol
    pack .pie.l$i -side left -padx 2
}
label .pie.msg -font $medio -fg $tinta -bg $agua -textvariable estado -pady 5
pack .pie.msg -side left -padx 5
label .pie.pos -font $medio -fg $tinta -bg $agua
pack .pie.pos -side right -padx 9
frame .doc -bg $mar
pack .doc -fill x -padx 7 -pady 4
label .doc.nombre -font $grande -fg $sol -bg $mar
pack .doc.nombre -side left
label .doc.v -font $medio -fg $agua -bg $mar -text " PYTHON 1.0.3 "
pack .doc.v -side right
foreach spec {{copy {Copy as new  F3} saveCopy} {undo {Undo} {recall 1}} {redo {Redo} {recall 0}}} {
    set id [lindex $spec 0]
    button .doc.$id -text [lindex $spec 1] -command [lindex $spec 2] -font $medio -fg white -bg #123998 -activebackground #3374b8 -activeforeground white -relief raised -bd 1 -padx 6 -pady 1
    pack .doc.$id -side left -padx 3
}
foreach i {1 2} {
    frame .doc.l$i -height 1 -bg $agua
    pack .doc.l$i -fill x -pady 2 -expand 1
}
scrollbar .v -command {.c yview} -width 15 -bg $gris
pack .v -side right -fill y -padx 4 -pady 4
text .c -width 60 -height 16 -bg $azul -fg white -font $codigo -wrap char -insertbackground $sol -insertwidth 3 -padx 12 -pady 10 -bd 2 -relief sunken -yscrollcommand {.v set} -selectbackground $agua -selectforeground $tinta
pack .c -side left -fill both -expand 1 -padx 4 -pady 4
.c tag configure orden -foreground $agua
.c tag configure cadena -foreground $sol
.c tag configure nota -foreground #9af2d0
bind .c <Left> {mover "insert - 1 char"}
bind .c <Right> {mover "insert + 1 char"}
bind .c <Up> {mover "insert - 1 line"}
bind .c <Down> {mover "insert + 1 line"}
bind .c <Home> {mover "insert linestart"}
bind .c <End> {mover "insert lineend"}
# XFree86 reports Delete for both Backspace (22) and Delete (107).
bind .c <BackSpace> {borrar 1}
bind .c <Delete> {borrar [expr {%k == 22}]}
bind .c <Return> newline
bind .c <Control-z> {recall 1}
bind .c <Control-y> {recall 0}
bind .c <F3> saveCopy
bind .c <Tab> {escribir "    "}
bind .c <Control-c> {copySelection 0}
bind .c <Control-x> {copySelection 1}
bind .c <Control-v> localPaste
bind .c <F9> receiveStart
bind .c <F1> ayuda
bind .c <F2> guardar
bind .c <F5> ejecutar
bind .c <Escape> cerrar
bind .c <Control-s> guardar
bind .c <Control-a> {.c tag add sel 1.0 end}
bind .c <ButtonRelease-1> situar
bind .c <Any-KeyPress> {escribir %A}
wm protocol . WM_DELETE_WINDOW {if {[seguir]} {exit}}
set tam 0
letra
cargar hello.py 1
aviso "Press F5 to try Python. Open Examples for the 3D cube."
focus .c
