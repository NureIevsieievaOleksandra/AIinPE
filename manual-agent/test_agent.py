import unittest
from unittest.mock import patch
import environment
import main


class TestManualAgent(unittest.TestCase):

    # 1. Тести середовища (environment.py)
    def test_lookup_known_status(self):
        result = environment.lookup_http_status("400")
        self.assertIsInstance(result, str)
        self.assertIn("400", result)

    def test_lookup_unknown_status(self):
        result = environment.lookup_http_status("999")
        self.assertIsInstance(result, str)
        self.assertNotIn("400 Bad Request", result)

    # 2. Тести валідатора (білий список дій та аргументів)
    def test_validate_action_valid_lookup(self):
        error = main.validate_action("lookup_http_status", {"status_code": "401"})
        self.assertIsNone(error)

    def test_validate_action_valid_finish(self):
        error = main.validate_action("finish", {"answer": "Готова відповідь"})
        self.assertIsNone(error)

    def test_validate_action_unknown_action(self):
        error = main.validate_action("drop_database", {})
        self.assertIsNotNone(error)
        self.assertIn("Невідома дія", error)

    def test_validate_action_missing_status_code(self):
        error = main.validate_action("lookup_http_status", {})
        self.assertIsNotNone(error)
        self.assertIn("status_code", error)

    def test_validate_action_missing_answer(self):
        error = main.validate_action("finish", {})
        self.assertIsNotNone(error)
        self.assertIn("answer", error)

    # 3. Тести диспетчера дій
    def test_dispatch_lookup(self):
        result = main.dispatch_action("lookup_http_status", {"status_code": "403"})
        self.assertIn("403", result)

    def test_dispatch_finish(self):
        result = main.dispatch_action("finish", {"answer": "Тест пройдено"})
        self.assertEqual(result, "Тест пройдено")

    # 4. Тести циклу агента (з моком LLM, без реальних запитів до API)
    @patch("main.save_trace")
    @patch("main.llm_decide")
    def test_run_agent_success(self, mock_llm, mock_save):
        mock_llm.side_effect = [
            main.AgentDecision(
                decision_summary="Перевіряю код 400",
                action="lookup_http_status",
                arguments={"status_code": "400"}
            ),
            main.AgentDecision(
                decision_summary="Маю все необхідне",
                action="finish",
                arguments={"answer": "Код 400 — це Bad Request."}
            )
        ]

        result = main.run_agent("Що таке 400?")
        self.assertEqual(result, "Код 400 — це Bad Request.")
        self.assertEqual(mock_llm.call_count, 2)
        mock_save.assert_called_once()

    @patch("main.save_trace")
    @patch("main.llm_decide")
    def test_run_agent_max_steps(self, mock_llm, mock_save):
        # Імітуємо ситуацію, коли агент зациклився і не викликає finish
        mock_llm.return_value = main.AgentDecision(
            decision_summary="Знову перевіряю 400",
            action="lookup_http_status",
            arguments={"status_code": "400"}
        )

        result = main.run_agent("Нескінченний запит")
        self.assertEqual(result, "Error: Reached MAX_STEPS")
        self.assertEqual(mock_llm.call_count, main.MAX_STEPS)
        mock_save.assert_called_once()


if __name__ == "__main__":
    unittest.main()