import unittest

from utils.interview_session import should_auto_start_interview


class InterviewSessionTests(unittest.TestCase):
    def test_auto_start_when_not_started_and_not_completed(self):
        self.assertTrue(should_auto_start_interview(interview_started=False, existing_interview=None))

    def test_do_not_auto_start_when_already_started(self):
        self.assertFalse(should_auto_start_interview(interview_started=True, existing_interview=None))

    def test_do_not_auto_start_when_existing_interview_is_completed(self):
        self.assertFalse(
            should_auto_start_interview(
                interview_started=False,
                existing_interview={"status": "Completed"},
            )
        )


if __name__ == "__main__":
    unittest.main()
