#include <stdio.h>

#define SIZE 1000000

int main() {
    static int array[SIZE];
    long long sum = 0;

    for (int i = 0; i < SIZE; i++) {
        array[i] = i;
    }

    for (int i = 0; i < 100; i++) {
        for (int j = 0; j < SIZE; j++) {
            sum += array[j];
        }
    }

    printf("%lld\n", sum);

    return 0;
}