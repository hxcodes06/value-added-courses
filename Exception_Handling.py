"""Handle division by zero and invalid integers."""

try:
    a = int(input("Enter numerator: "))
    b = int(input("Enter denominator: "))
    print("Result:", a / b)

except ValueError:
    print("Enter integers for the numerator and denominator.")
except ZeroDivisionError:
    print("Cannot divide by zero.")

try:
    s = input("Enter a string: ")
    n = int(s)
    print("Converted integer:", n)

except ValueError:
    print("Invalid input. Enter a valid integer.")
