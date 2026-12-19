"""Read student marks from a matrix."""

import numpy as np

marks = np.array([
    [90, 90, 80],
    [80, 60, 70],
    [70, 80, 60]
])

students = ["Arun", "Priya", "Sree"]
subjects = ["Python", "C", "Java"]

print("Marks Matrix:")
print(marks)

print("\nArun's marks:", marks[0])

print("Priya's total marks:", np.sum(marks[1]))

print("\nAverage marks of each student:")
for i in range(3):
    print(students[i], ":", np.mean(marks[i]))

print("\nHighest marks:", np.max(marks))
