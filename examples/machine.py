# Station 94   /   03   Inside the PC
# These values come from the running guest.
import os, sys
print "STATION 94    /    SYSTEM REPORT"
print
print "Python", sys.version
sys.stdout.flush()
os.system("uname -a")
os.system("free")
os.system("df /")
print
print "Memory and disk figures are in kilobytes."
