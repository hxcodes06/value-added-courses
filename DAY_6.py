"""Summarize marks and remove duplicate student IDs."""

d = {"a": 1, "b": 2}
print(d.keys())

marks = {
    "Arun": 85,
    "Bala": 90,
    "Charan": 75,
    "Divya": 95
}

print("Student names:")
for name in marks.keys():
    print(name)

print("\nStudent marks:")
for mark in marks.values():
    print(mark)

print("\nTotal students:", len(marks))

topper = max(marks, key=marks.get)
print("Highest scorer:", topper)
print("Highest mark:", marks[topper])

average = sum(marks.values()) / len(marks)
print("Average mark:", average)

student_ids = {101, 102, 103, 101, 104, 102, 105}

print(student_ids)

print(len(student_ids))

student_ids.add(106)
print(student_ids)

student_ids.remove(101)
print(student_ids)

print(103 in student_ids)
