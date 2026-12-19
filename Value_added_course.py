"""Select a Python exercise or start Canteen Copilot in the terminal."""

from pathlib import Path
import runpy

PROGRAMS = (
    ("Canteen_Copilot.py", "Ask about canteen orders"),
    ("Task_1.py", "Print a student profile"),
    ("Task_2.py", "Use a custom separator"),
    ("Task_3.py", "Print a sequence and a formatted marksheet"),
    ("Task_5.py", "Print a marksheet and a star pattern"),
    ("Conditionals.py", "Check sign, parity and voting eligibility"),
    ("Looping.py", "Count up and down, then print a multiplication table"),
    ("Functions.py", "Find a square and the larger of two numbers"),
    ("Exception_Handling.py", "Handle division by zero and invalid integers"),
    ("DAY_6.py", "Summarize marks and remove duplicate student IDs"),
    ("Day2.py", "Explore arrays and plot student marks"),
    ("Matrices_as_model.py", "Read student marks from a matrix"),
    ("Machine_Learning.py", "Measure prediction errors with mean squared error"),
)


def main():
    directory = Path(__file__).resolve().parent
    while True:
        print("\nValue-added courses")
        for number, (filename, topic) in enumerate(PROGRAMS, 1):
            print(f"{number:2}. {filename} - {topic}")
        try:
            choice = input("Choose a number or enter 0 to quit: ").strip()
            if choice == "0":
                return
            if choice not in {str(n) for n in range(1, len(PROGRAMS) + 1)}:
                print("Please choose a number from the menu.")
                continue
            filename, _ = PROGRAMS[int(choice) - 1]
            runpy.run_path(str(directory / filename), run_name="__main__")
        except ModuleNotFoundError as error:
            print(f"Missing {error.name}. Run python -m pip install -r requirements.txt")
        except ValueError as error:
            print(f"Check your input and try again. {error}")
        except (KeyboardInterrupt, EOFError):
            return


if __name__ == "__main__":
    main()
