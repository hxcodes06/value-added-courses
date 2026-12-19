"""Run all tests with python -m unittest -v. No external services are required."""
import io
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from analytics import RULES, QuestionError, read_orders
from harness import answer, ollama
from main import Handler

QUESTION = "What were Friday’s net sales?"
HEADER = "order_id,day,item,status,amount_inr\n"


class ReportTests(unittest.TestCase):
    def test_example(self):
        r = answer(QUESTION)
        self.assertEqual((r["stat"], r["source"], r["ids"]), ("₹180", "S1", ["F01", "F02"]))
        self.assertEqual(r["parameters"], ["paid", "Friday"])

    def test_every_metric(self):
        for rule, expected in zip(RULES, ["₹1,400", "₹1,540", "₹140", "18", "24", "3", "₹77.78", "3", "Lunch combo"]):
            with self.subTest(rule=rule["id"]):
                response = answer("Weekly " + rule["name"])
                self.assertEqual(response["source"], rule["id"])
                self.assertEqual(response["stat"], expected)

    def test_examples(self):
        cases = {"Which day had the highest sales?":"Wednesday",
                 "What was the most popular item?":"Lunch combo",
                 "How much money was refunded this week?":"₹140",
                 "What was the average order value?":"₹77.78",
                 "Compare Thursday and Friday net sales":"₹190 vs ₹180",
                 "Compare Friday and Thursday sales":"₹180 vs ₹190",
                 "Friday gross revenue":"₹240", "How many refunds?":"3",
                 "How much revenue did the canteen generate on Friday?":"₹180",
                 "How many orders were cancelled on Friday?":"1",
                 "Friday average order value":"₹90",
                 "How many paid orders were placed on Friday?":"2",
                 "What were Friday’s sales after refunds?":"₹180",
                 "How much did we earn on Friday?":"₹180",
                 "How many orders of tea were sold on Friday?":"0",
                 "Fried rice sales on Friday":"₹80",
                 "Which day had the most refunds?":"Thursday & Friday"}
        for q,expected in cases.items():
            with self.subTest(question=q):
                self.assertEqual(answer(q)["stat"],expected)

    def test_rule_consistency_for_each_weekday(self):
        for day in ["Monday","Tuesday","Wednesday","Thursday","Friday"]:
            results = [answer(day+" "+r["name"]) for r in RULES]
            self.assertEqual([r["source"] for r in results],[r["id"] for r in RULES])
            ids = [set(r["ids"]) for r in results]
            self.assertEqual(ids[0] | ids[2],ids[1])
            self.assertEqual(ids[3] | ids[5] | ids[7],ids[4])
            self.assertEqual(ids[0],ids[6])

    def test_chart_consistency(self):
        for rule in RULES:
            if rule["operation"]=="top":
                continue
            for p in answer(rule["name"])["series"]:
                self.assertEqual(p["label"],answer(p["day"]+" "+rule["name"])["stat"])

    def test_definition(self):
        self.assertEqual(answer("What are net sales?")["kind"],"definition")

    def test_missing_evidence(self):
        with self.assertRaisesRegex(QuestionError,"cost"):
            answer("What was Friday's profit?")
        for q in ("Saturday net sales","Friday net and gross sales","Monday sales for pizza",
                  "What will total sales be next week?", "Friday sales for UPI",
                  "Show net sales after 2pm", " ", 4, "Friday sales at breakfast", "Friday orders and sales"):
            with self.subTest(q=q), self.assertRaises(QuestionError):
                answer(q)

    def test_custom_file(self):
        csv = HEADER+"X1,Sunday,Filter coffee,paid,31\nX2,Sunday,Tea,paid,40\n"
        self.assertEqual(answer("Sunday sales", csv)["stat"],"₹71")
        self.assertEqual(answer("Average order value", csv)["stat"],"₹35.50")
        self.assertEqual(answer("Top item", csv)["stat"],"Filter coffee, Tea")
        self.assertEqual(answer("Sunday sales for tea",csv)["stat"],"₹40")
        self.assertEqual(answer(QUESTION)["stat"],"₹180")

    def test_zero_vs_no_data(self):
        csv = HEADER+"A1,Sunday,Dosa,cancelled,70\n"
        self.assertEqual(answer("Sunday sales",csv)["stat"],"₹0")
        self.assertEqual(answer("Sunday average bill",csv)["stat"],"No paid orders")
        with self.assertRaises(QuestionError):
            answer("Friday sales",csv)

    def test_bad_data(self):
        row = "X1,Friday,Tea,paid,40\n"
        for body in ["",HEADER,HEADER+row+row,HEADER+row.replace("40","-40"),
                     HEADER+row.replace("paid","other"),HEADER+row.replace("Tea","=1+2"),
                     HEADER+row.replace("Friday","Sundayy")]:
            with self.subTest(body=body), self.assertRaises(QuestionError):
                read_orders(body)


class AgentTests(unittest.TestCase):
    def test_two_controlled_actions(self):
        seen = []
        def simulated(messages):
            facts = json.loads(messages[1]["content"])
            seen.append(facts)
            if facts["report"] is None:
                return {"action":"calculate","source":"S1","text":""}
            return {"action":"answer","source":"S1","text":"Only paid orders contribute to net sales."}
        r = answer(QUESTION,model=simulated)
        self.assertEqual(len(seen),2)
        self.assertNotIn("records",seen[1])
        self.assertEqual(r["engine"],"Qwen3 + SQL")
        self.assertEqual(seen[1]["report"]["stat"],"₹180")

    def test_rejections(self):
        for action,source in [("calculate","S1"),("answer","S1"),("delete","S1"),("calculate","S5")]:
            def invalid(messages):
                return {"action":action,"source":source,"text":"Made up"}
            result=answer(QUESTION,model=invalid)
            self.assertEqual(result["stat"],"₹180")
            self.assertIn("fallback",result["engine"])

    def test_number_injection(self):
        def simulated(messages):
            report=json.loads(messages[1]["content"])["report"]
            return {"action":"answer" if report else "calculate","source":"S1","text":"Sales were 9999."}
        self.assertNotIn("explanation",answer(QUESTION,model=simulated))

    def test_ollama_adapter(self):
        result={"action":"calculate","source":"S1","text":""}
        fake=io.BytesIO(json.dumps({"message":{"content":json.dumps(result)}}).encode())
        with patch("harness.urlopen",return_value=fake) as send:
            self.assertEqual(ollama([]),result)
            self.assertEqual(send.call_args.args[0].full_url,"http://127.0.0.1:11434/api/chat")


class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        cls.url=f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def post(self,q):
        request=Request(self.url+"/ask",json.dumps({"question":q}).encode(),
                        {"Content-Type":"application/json","Origin":self.url})
        with urlopen(request,timeout=5) as r:
            return json.load(r)

    def test_assets(self):
        for path in ["/","/app.js","/style.css","/orders.csv"]:
            with urlopen(self.url+path,timeout=5) as r:
                self.assertEqual(r.status,200)
                self.assertGreater(len(r.read()),100)

    def test_question(self):
        self.assertEqual(self.post(QUESTION)["stat"],"₹180")

    def test_unknown(self):
        with self.assertRaises(HTTPError) as err:
            self.post("Friday profit")
        self.assertEqual(err.exception.code,422)
        err.exception.close()


if __name__=="__main__":
    unittest.main()
