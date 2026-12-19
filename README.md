# value-added-courses

Open this folder in VS Code with Python 3.10 or later. Select **Terminal → New Terminal**.

## Canteen Copilot

Run the offline demo with the 24 sample orders included in the script. It needs no extra packages or API keys.

```sh
python Canteen_Copilot.py
```

Enter each example separately. Type `0` to exit.

| Input | Expected result |
| --- | --- |
| `1` | Friday net sales of ₹180 from F01 and F02 |
| `Friday gross sales` | ₹240 including the ₹60 refunded order |
| `2` | Wednesday had the highest net sales at ₹420 |
| `6` | Profit needs cost data, which the sample doesn't include |

Python matches questions to handbook rules and SQLite calculates the answers. To inspect a query, run `python Canteen_Copilot.py --sql "Friday net sales"`. The optional `--ai` flag enables explanations when Ollama is running with `qwen3:1.7b` installed. The [dashboard](CanteenCopilot/README.md) is a separate way to explore the same sample.

## Python exercises

Run `python Value_added_course.py` to choose a program. You can also open any script and click **Run Python File**.

Only `Day2.py` and `Matrices_as_model.py` need extra packages. Install them once from this folder with `python -m pip install -r requirements.txt`. Close the chart window after viewing the Day 2 plot to return to the menu.

On Windows, if the Python launcher is installed, you can use `py` in place of `python`.
