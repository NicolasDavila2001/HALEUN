import json
from unittest import TestCase
from unittest.mock import Mock, patch

from .services.lesson_evaluation import (
    LessonEvaluationError,
    _parse_evaluation,
)


class LessonEvaluationTests(TestCase):
    def test_parse_evaluation_accepts_valid_json(self):
        result = _parse_evaluation(
            json.dumps({"score": 82.5, "feedback": "Buen trabajo."})
        )

        self.assertEqual(result, {"score": 82.5, "feedback": "Buen trabajo."})

    def test_parse_evaluation_accepts_json_code_fences(self):
        result = _parse_evaluation(
            '```json\n{"score": 70, "feedback": "Sigue practicando."}\n```'
        )

        self.assertEqual(result["score"], 70)

    def test_parse_evaluation_rejects_invalid_score(self):
        with self.assertRaises(LessonEvaluationError):
            _parse_evaluation('{"score": 120, "feedback": "Invalid"}')

    def test_parse_evaluation_rejects_invalid_json(self):
        with self.assertRaises(LessonEvaluationError):
            _parse_evaluation("not json")
