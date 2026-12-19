# Canteen Copilot

Ask a question about canteen orders and inspect the sales total, daily chart, matching rows and SQL query. The demo includes 24 fictional orders and nine calculation rules.

## Run in VS Code

1. Open the **CanteenCopilot** folder in desktop VS Code. Use [Python 3.10 or later](https://www.python.org/downloads/) and the [Microsoft Python extension](https://marketplace.visualstudio.com/items?itemName=ms-python.python).
2. Open `main.py` and click **▶ Run Python File**. You can also press **F5** with the Python Debugger extension installed.
3. The dashboard opens in your browser. Keep the terminal running. Press **Ctrl+C** there to stop the server.

You can also run `python main.py` in the terminal. The standard demo works offline with no pip installs, API keys or notebook setup.

## Demo questions

| Ask | Expected answer |
|---|---|
| What were Friday’s net sales? | ₹180 from two paid orders |
| Friday gross sales | ₹240 including a ₹60 refund |
| Which day had the highest sales? | Wednesday with ₹420 |
| Most popular item | Lunch combo with seven paid orders |

Select **View calculation** to inspect the rule and SQL. Use **Import CSV** to try another week in the format shown in [orders.csv](orders.csv). Each row holds one order with a final status of paid, refunded or cancelled. Reload to restore the sample.

## How it works

[analytics.py](analytics.py) matches the question to a rule in [handbook.json](handbook.json) using TF-IDF and phrase matching. SQLite calculates the answer using a fixed query and bound parameters. [main.py](main.py) serves the dashboard on the local computer.

**Optional AI explanations.** Install [Ollama](https://ollama.com/download), start it and run `ollama pull qwen3:1.7b`. Click **Local SQL → Connect to Ollama**. [harness.py](harness.py) passes the retrieved rule and verified result to the local model. The model can request a calculation and explain it. SQL supplies every displayed total.

Run `python -m unittest -v` to check the calculations, input validation, model controls and HTTP routes. The tests simulate model replies.
