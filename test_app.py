import json
import os
import unittest
from unittest.mock import patch

import app


class AppTests(unittest.TestCase):
    def test_always_fails(self):
        self.fail("This branch shows that a failing test stops a release")

    def test_health(self):
        self.assertEqual(app.respond("/health")[0], 200)

    def test_facts_without_a_database(self):
        with patch.dict(os.environ, {"MESSAGE": "<b>hi</b>"}):
            os.environ.pop("DATABASE_URL", None)
            facts = json.loads(app.respond("/api")[2])
            page = app.respond("/")[2]
        self.assertEqual((facts["database"], facts["visits"]), ("not used", None))
        self.assertIn("&lt;b&gt;hi", page)

    def test_database_count_and_failure(self):
        with patch.object(app, "count_visit", return_value=3):
            self.assertEqual(json.loads(app.respond("/api")[2])["visits"], 3)
        with patch.object(app, "count_visit", side_effect=OSError):
            self.assertEqual(app.respond("/")[0], 503)

    def test_lambda_uses_the_same_answers(self):
        self.assertEqual(app.handler({"rawPath": "/health"}, None)["statusCode"], 200)
        self.assertEqual(app.handler({"rawPath": "/nope"}, None)["statusCode"], 404)


if __name__ == "__main__":
    unittest.main()
