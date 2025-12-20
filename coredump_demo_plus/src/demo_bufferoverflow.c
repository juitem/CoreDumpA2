#include <stdio.h>
#include <string.h>

void vulnerable_function(char *str) {
    char buffer[16];
    // Unsafe copy causing overflow
    strcpy(buffer, str); 
}

int main() {
    printf("Causing Buffer Overflow...\n");
    char *long_string = "This string is definitely longer than sixteen characters and will overflow the buffer!";
    vulnerable_function(long_string);
    return 0;
}
