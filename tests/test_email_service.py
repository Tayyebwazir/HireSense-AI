import unittest
from unittest.mock import patch

import utils.email_service as email_service


class EmailServiceTests(unittest.TestCase):
    def test_build_interview_link_strips_duplicate_slashes(self):
        with patch.object(email_service, "APP_BASE_URL", "http://example.com/"):
            self.assertEqual(
                email_service.build_interview_link("abc123"),
                "http://example.com/Interview?token=abc123",
            )


if __name__ == "__main__":
    unittest.main()
