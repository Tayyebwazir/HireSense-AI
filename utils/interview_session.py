def should_auto_start_interview(interview_started: bool, existing_interview) -> bool:
    if interview_started:
        return False
    if existing_interview and existing_interview.get("status") == "Completed":
        return False
    return True
