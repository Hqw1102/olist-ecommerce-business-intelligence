import sys
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "website"))

from agent_fallback import answer_without_llm


class AgentFallbackTest(unittest.TestCase):
    def test_overall_kpis_use_analytics_tool(self):
        response = answer_without_llm("整体经营表现怎么样？")

        self.assertEqual(response["intent"], "overall")
        self.assertEqual(response["tool_result"]["tool"], "get_overall_kpis")
        self.assertIn("13.18M", response["answer"])

    def test_month_metric_is_filtered_to_requested_month(self):
        response = answer_without_llm("2018年3月 GMV 是多少？")

        self.assertEqual(response["intent"], "monthly_metric")
        self.assertEqual(response["tool_result"]["row_count"], 1)
        self.assertTrue(
            response["tool_result"]["rows"][0]["order_month"].startswith(
                "2018-03"
            )
        )

    def test_state_rate_ranking_uses_minimum_sample(self):
        response = answer_without_llm("哪个州延迟率最高？")
        row = response["tool_result"]["rows"][0]

        self.assertEqual(response["intent"], "state")
        self.assertEqual(row["customer_state"], "MA")
        self.assertGreaterEqual(row["delivered_orders"], 500)
        self.assertIn("至少 500 单", response["answer"])

    def test_order_lookup_requires_exact_id_and_returns_evidence(self):
        order_id = "f175d67589e059cbbda956f10f0702e6"
        response = answer_without_llm(f"查询订单 {order_id}")

        self.assertEqual(response["intent"], "order_lookup")
        self.assertEqual(response["tool_result"]["tool"], "get_order_by_id")
        self.assertEqual(response["tool_result"]["rows"][0]["order_id"], order_id)

    def test_unsupported_question_returns_examples(self):
        response = answer_without_llm("火星上的订单如何？")

        self.assertEqual(response["intent"], "unsupported")
        self.assertIsNone(response["tool_result"])
        self.assertTrue(response["suggestions"])


if __name__ == "__main__":
    unittest.main()
