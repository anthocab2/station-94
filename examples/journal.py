# Station 94   /   02   Disk journal
# Run this twice, or come back after a cold boot.
note = raw_input("Write a note (Enter to read): ")
if note:
    f = open("station-notes.txt", "a")
    f.write(note + "\n")
    f.close()

print
print "YOUR NOTES"
print "----------"
try:
    f = open("station-notes.txt", "r")
    print f.read()
    f.close()
except IOError:
    print "No notes yet. Press F5 to try again."
