"""Find a square and the larger of two numbers."""


def square(n):
    return n ** 2


def largest(a, b):
    if a > b:
        return a
    else:
        return b


if __name__ == "__main__":
    n = int(input("Enter a number: "))
    print("Square:", square(n))

    a = int(input("Enter first number: "))
    b = int(input("Enter second number: "))
    print("Largest number:", largest(a, b))
