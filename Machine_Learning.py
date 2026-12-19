"""Measure prediction errors with mean squared error."""

y = [80, 90, 70, 60]

y_pred = [75, 85, 72, 55]

error = []

for i in range(len(y)):
    e = y[i] - y_pred[i]
    error.append(e)

print("Actual Marks:", y)
print("Predicted Marks:", y_pred)
print("Errors:", error)

squared_error = []

for e in error:
    squared_error.append(e ** 2)

print("Squared Errors:", squared_error)

total_squared_error = sum(squared_error)
print("Total Squared Error:", total_squared_error)


mse = total_squared_error / len(y)
print("Mean Squared Error:", mse)
