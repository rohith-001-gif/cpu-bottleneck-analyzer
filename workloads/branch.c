#include <stdio.h>

int main() {
    long long result = 0;

    for (long long i = 0; i < 100000000; i++) {
        if ((i % 2) == 0) {
            result += i;
        } else {
            result -= i;
        }
    }

    printf("%lld\n", result);

    return 0;
}