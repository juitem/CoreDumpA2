#include <stdio.h>
#include <stdlib.h>

int main() {
    printf("Causing Abort...\n");
    abort(); // SIGABRT
    return 0;
}
