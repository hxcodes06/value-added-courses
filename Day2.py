"""Explore arrays and plot student marks."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

vec = np.arange(1, 11)
print(vec)

marks = np.array([45, 60, 75, 90])
print(np.mean(marks))

a = np.array([2, 4, 6])
b = np.array([1, 3, 5])
print(a + b)

x = np.array([1, 2, 3])
y = np.array([4, 5, 6])
print(np.dot(x, y))

data = {
    'Name': ['Harini', 'Priya', 'Anu', 'Kavya', 'Divya',
             'Sneha', 'Riya', 'Meena', 'Pooja', 'Nisha'],
    'Marks': [95, 85, 90, 78, 88, 92, 75, 89, 96, 82]
}

df = pd.DataFrame(data)

print(df)

plt.bar(df['Name'], df['Marks'], color='skyblue')
plt.title("Student Marks")
plt.xlabel("Student Names")
plt.ylabel("Marks")
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()
