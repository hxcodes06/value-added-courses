"""Count up and down, then print a multiplication table."""

for i in range(1, 11):
    print(i, end=" ")
print()

i = 10

while i >= 1:
    print(i, end=" ")
    i -= 1
print()

n = int(input("Enter a number: "))

for i in range(1, 11):
    print(f"{n} x {i} = {n * i}")
