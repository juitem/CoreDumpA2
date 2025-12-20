CC=gcc
CFLAGS=-g -O0 -fno-omit-frame-pointer -Wall -Wextra -no-pie
LDFLAGS=
PTHREAD=-pthread

all: crash_demo core_target

crash_demo: crash_demo.c
	$(CC) $(CFLAGS) -o $@ $< $(PTHREAD) $(LDFLAGS)

core_target: core_target.c
	$(CC) $(CFLAGS) -o $@ $< $(LDFLAGS)

clean:
	rm -f crash_demo core_target *.o
	rm -f normal_output.txt demo_mmap.bin
