#include <stdio.h>
#include <stdlib.h>

int main() {
    printf("Causing Use After Free...\n");
    // Allocate large chunk to encourage mmap/munmap behavior from glibc
    size_t size = 1024 * 1024 * 10; // 10MB
    int *ptr = (int *)malloc(size);
    if (!ptr) return 1;
    *ptr = 42;
    free(ptr);
    
    // Use after free (write)
    // Corrupting metadata might cause crash on next malloc/free
    *ptr = 0xDEADBEEF;
    *(ptr + 1) = 0xCAFEBABE;
    
    // Trigger allocator to see corruption
    malloc(1024);
    
    printf("Value: %d\n", *ptr);
    return 0;
}
