#include <stdio.h>

int main() {
    volatile long long a = 1;
    volatile long long b = 2;
    volatile long long result = 0;

    for (long long i = 0; i < 100000000; i++) {
        result = a * b + i;
        a = a + 1;
        b = b + 2;
    }

    printf("%lld\n", result);

    return 0;
}