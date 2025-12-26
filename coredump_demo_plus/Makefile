

CC?=gcc
CFLAGS?=-g -O0 -fno-omit-frame-pointer -fno-stack-protector -Wall -no-pie
SRC_DIR=src
BUILD_DIR=build/bin
TARGETS=$(BUILD_DIR)/demo_stackoverflow $(BUILD_DIR)/demo_doublefree $(BUILD_DIR)/demo_useafterfree $(BUILD_DIR)/demo_bufferoverflow $(BUILD_DIR)/demo_divzero $(BUILD_DIR)/demo_abort $(BUILD_DIR)/demo_smart_test $(BUILD_DIR)/demo_deadlock $(BUILD_DIR)/crash_demo $(BUILD_DIR)/crash_tlv_guard

all: $(BUILD_DIR) $(TARGETS)

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

$(BUILD_DIR)/demo_stackoverflow: $(SRC_DIR)/demo_stackoverflow.c
	$(CC) $(CFLAGS) -o $@ $<

$(BUILD_DIR)/demo_doublefree: $(SRC_DIR)/demo_doublefree.c
	$(CC) $(CFLAGS) -o $@ $<

$(BUILD_DIR)/demo_useafterfree: $(SRC_DIR)/demo_useafterfree.c
	$(CC) $(CFLAGS) -o $@ $<

$(BUILD_DIR)/demo_bufferoverflow: $(SRC_DIR)/demo_bufferoverflow.c
	$(CC) $(CFLAGS) -o $@ $<

$(BUILD_DIR)/demo_divzero: $(SRC_DIR)/demo_divzero.c
	$(CC) $(CFLAGS) -o $@ $<

$(BUILD_DIR)/demo_abort: $(SRC_DIR)/demo_abort.c
	$(CC) $(CFLAGS) -o $@ $<

$(BUILD_DIR)/demo_smart_test: $(SRC_DIR)/demo_smart_test.c
	$(CC) $(CFLAGS) -o $@ $<

$(BUILD_DIR)/demo_deadlock: $(SRC_DIR)/demo_deadlock.c
	$(CC) $(CFLAGS) -pthread -o $@ $<

$(BUILD_DIR)/crash_demo: $(SRC_DIR)/crash_demo.c
	$(CC) $(CFLAGS) -o $@ $<

$(BUILD_DIR)/crash_tlv_guard: $(SRC_DIR)/crash_tlv_guard.c
	$(CC) $(CFLAGS) -pthread -o $@ $<


clean:
	rm -rf build core *.o
