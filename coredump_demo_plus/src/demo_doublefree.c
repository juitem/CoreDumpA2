#include <stdio.h>
#include <stdlib.h>

int main() {
    printf("Causing Double Free...\n");
    void *ptr = malloc(128);
    free(ptr);
    free(ptr); // Double free
    return 0;
}
