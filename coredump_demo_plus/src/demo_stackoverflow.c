#include <stdio.h>
#include <stdlib.h>

void recursive_crash(int counter) {
    char buffer[1024]; // Consume stack
    // Prevent optimization
    sprintf(buffer, "Frame %d", counter);
    
    // Infinite recursion
    recursive_crash(counter + 1);
}

int main() {
    printf("Causing Stack Overflow...\n");
    recursive_crash(0);
    return 0;
}
