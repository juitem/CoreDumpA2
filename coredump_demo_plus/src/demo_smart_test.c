#include <stdio.h>
#include <stdlib.h>

void trigger_null_pointer() {
    int *ptr = NULL;
    printf("Triggering Null Pointer Dereference...\n");
    *ptr = 42; // Crash here
}

int main() {
    trigger_null_pointer();
    return 0;
}
