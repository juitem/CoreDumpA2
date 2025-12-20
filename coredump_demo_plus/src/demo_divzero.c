#include <stdio.h>
#include <signal.h>
#include <unistd.h>

int main() {
    printf("Causing Divide by Zero...\n");
    int a = 42;
    volatile int b = 0; // volatile to prevent optimization
    int c = a / b;
    // AArch64 might not trap on div0, so we check and raise manually for demo
    if (b == 0) raise(SIGFPE); // SIGFPE
    printf("Result: %d\n", c);
    return 0;
}
