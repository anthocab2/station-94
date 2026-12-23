.code16
.global _start
_start:
 ljmp $0,$begin
begin:
 cli
 xor %ax,%ax
 mov %ax,%ss
 mov $0x7c00,%sp
 mov %ax,%ds
 sti
 mov $msg,%si
print:
 lodsb
 test %al,%al
 jz load
 mov $0xe,%ah
 mov $7,%bx
 int $0x10
 jmp print
load:
 call read
 movw $0x1000,segment
 movw $1,count
again:
 call read
 addw $32,segment
 cmpw $0x8000,segment
 jb again
 mov $0x9000,%ax
 mov %ax,%ss
 mov $0x3ff4,%sp
 mov %ax,%es
 mov %ax,%ds
 ljmp $0x9020,$0
read:
 mov $pkt,%si
 mov $0x80,%dl
 mov $0x42,%ah
 int $0x13
 jc error
 mov count,%ax
 add %ax,sector
 ret
error:
 int $0x18
msg: .asciz "Station 94 - Linux 1.0.9\r\n"
.align 4
pkt: .byte 16,0
count: .word 5
.word 0
segment: .word 0x9000
sector: .quad 1
