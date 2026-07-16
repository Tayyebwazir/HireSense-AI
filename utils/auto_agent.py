"""
IntelliHire — Autonomous Shortlisting Agent
============================================
Runs automatically after all resumes are scored for a job.

Pipeline:
  1. Fetch all scored candidates (status = 'Screened') for the job.
  2. Send the full ranked candidate list + JD to the LLM for a comparative
     analysis — the LLM holistically decides who should be shortlisted
     (not a simple score cutoff).
  3. For selected candidates → send interview invite email.
  4. For skipped candidates → mark status.
  5. Persist every decision in agent_runs / agent_decisions tables.
  6. Yield live log messages throughout so the UI can stream progress.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Generator

from database import (
    get_candidates_by_job, get_job,
    update_candidate_status,
    create_agent_run, log_agent_decision,
)
from utils.email_service import send_interview_invite
from utils.llm_client import ask_claude_json

# ── LLM system prompt for the agent ──────────────────────────────────────────
_AGENT_SYSTEM = (
    "You are IntelliHire's autonomous AI recruitment agent. "
    "Your job is to compare candidates fairly and select the ones most likely "
    "to succeed in the role based on their resume score, matched skills, and "
    "overall fit. You are analytical, evidence-based, and fair. "
    "Never shortlist or skip a candidate based on name, gender, age, or any "
    "protected characteristic — base every decision on professional merit only."
)


@dataclass
class AgentRunResult:
    run_id: int
    job_title: str
    total: int
    shortlisted: int
    skipped: int
    llm_reasoning: str
    decisions: list[dict] = field(default_factory=list)   # {name, decision, reason, email_ok}
    errors: list[str] = field(default_factory=list)


# ─────────────────────────────────────────────────────────────────────────────
# Public entry-point
# ─────────────────────────────────────────────────────────────────────────────

def run_shortlist_agent(job_id: int) -> Generator[str, None, AgentRunResult]:
    """
    Generator that yields human-readable log strings as it runs.
    The final value (via StopIteration.value) is an AgentRunResult.

    Usage in UI:
        result = None
        for msg in run_shortlist_agent(job_id):
            display(msg)
        # after loop, result is available via the generator's return value
    """
    job = get_job(job_id)
    if not job:
        yield "❌ Job not found — aborting."
        return AgentRunResult(0, "Unknown", 0, 0, 0, "Job not found.")

    yield f"🔍 **Step 1 / 4** — Fetching candidates for *{job['title']}*…"

    # Only consider candidates who have been screened (have a score) and
    # haven't already been invited, interviewed, or previously skipped.
    all_candidates = [
        dict(c) for c in get_candidates_by_job(job_id)
        if c["score"] is not None and c["status"] in ("Screened",)
    ]

    if not all_candidates:
        yield "⚠️ No eligible candidates found (need status = 'Screened' with a score)."
        return AgentRunResult(0, job["title"], 0, 0, 0,
                              "No eligible candidates to process.")

    yield f"📋 Found **{len(all_candidates)}** eligible candidates. Building comparative profile…"

    # ── Step 2: LLM comparative analysis ─────────────────────────────────────
    yield "🧠 **Step 2 / 4** — AI is comparing all candidates against the job description…"

    candidate_summaries = []
    for c in all_candidates:
        breakdown = {}
        if c.get("score_breakdown"):
            try:
                breakdown = json.loads(c["score_breakdown"])
            except Exception:
                pass
        candidate_summaries.append({
            "candidate_id": c["id"],
            "name": c["name"] or "Unknown",
            "overall_score": round(c["score"] or 0, 1),
            "skills_score": breakdown.get("skills_score", "N/A"),
            "experience_score": breakdown.get("experience_score", "N/A"),
            "education_score": breakdown.get("education_score", "N/A"),
            "matched_skills": breakdown.get("matched_skills", []),
            "missing_skills": breakdown.get("missing_skills", []),
            "score_reason": c.get("score_reason", ""),
            "recommendation": breakdown.get("recommendation", ""),
        })

    prompt = f"""
You are acting as IntelliHire's autonomous shortlisting agent for the following role.

JOB TITLE: {job['title']}

JOB DESCRIPTION:
\"\"\"{job['description']}\"\"\"

REQUIRED SKILLS: {job['required_skills'] or 'See job description above'}

CANDIDATE POOL (sorted by score, highest first):
{json.dumps(candidate_summaries, indent=2)}

TASK:
Perform a rigorous, comparative analysis of all candidates. Select candidates who
should receive an interview invitation based on their overall fit for this specific role.

Selection guidelines:
- Prioritise skills match above all else (it is weighted 50% in the score).
- Be selective — typically shortlist the top 30–40% unless the pool is very small
  (≤ 4 candidates → shortlist up to 2; 5–10 → up to top 3–4).
- If several candidates have very similar scores, prefer those with more matched
  required skills and less critical missing skills.
- Give a specific, evidence-based reason (1–2 sentences) for EACH candidate.

Return ONLY valid JSON in this exact structure (no markdown, no preamble):
{{
  "overall_reasoning": "2-3 sentence summary of your comparative analysis and selection strategy",
  "selections": [
    {{
      "candidate_id": <integer>,
      "decision": "shortlisted",
      "reason": "Specific reason this candidate was selected."
    }},
    {{
      "candidate_id": <integer>,
      "decision": "skipped",
      "reason": "Specific reason this candidate was not selected."
    }}
  ]
}}
"""

    try:
        analysis = ask_claude_json(prompt, system=_AGENT_SYSTEM, max_tokens=2000)
    except Exception as exc:
        yield f"❌ LLM analysis failed: {exc}"
        return AgentRunResult(0, job["title"], len(all_candidates), 0, 0,
                              f"LLM error: {exc}")

    overall_reasoning = analysis.get("overall_reasoning", "")
    selections = {
        s["candidate_id"]: s for s in analysis.get("selections", [])
    }

    yield f"✅ AI analysis complete. Overall reasoning: *{overall_reasoning}*"

    # ── Step 3 & 4: Act on decisions ─────────────────────────────────────────
    yield "📧 **Step 3 / 4** — Sending invites to shortlisted candidates…"

    shortlisted_count = 0
    skipped_count = 0
    decision_log: list[dict] = []
    errors: list[str] = []

    # Build a lookup by candidate id
    candidate_map = {c["id"]: c for c in all_candidates}

    # Process in score order (highest first)
    for summary in candidate_summaries:
        cid = summary["candidate_id"]
        candidate = candidate_map[cid]
        sel = selections.get(cid)

        if sel is None:
            # LLM didn't mention this candidate — treat as skipped
            decision = "skipped"
            reason = "Not selected by the agent (not included in AI analysis output)."
        else:
            decision = sel.get("decision", "skipped")
            reason = sel.get("reason", "")

        if decision == "shortlisted":
            email_ok = False
            if candidate.get("email"):
                try:
                    ok, msg = send_interview_invite(
                        to_email=candidate["email"],
                        candidate_name=candidate["name"] or "Candidate",
                        job_title=job["title"],
                        token=candidate["interview_token"],
                    )
                    email_ok = ok
                    if not ok:
                        errors.append(f"Email to {candidate['name']}: {msg}")
                        yield f"  ⚠️  Email failed for **{candidate['name']}**: {msg}"
                    else:
                        yield f"  📨 Invite sent → **{candidate['name']}** (score {summary['overall_score']}/100)"
                except Exception as exc:
                    errors.append(f"Email exception for {candidate['name']}: {exc}")
                    yield f"  ⚠️  Email exception for **{candidate['name']}**: {exc}"
            else:
                errors.append(f"{candidate['name']} has no email address — cannot send invite.")
                yield f"  ⚠️  **{candidate['name']}** has no email — skipping invite."

            update_candidate_status(cid, "Invited")
            shortlisted_count += 1
            decision_log.append({
                "name": candidate["name"],
                "decision": "shortlisted",
                "reason": reason,
                "email_ok": email_ok,
                "score": summary["overall_score"],
            })
        else:
            update_candidate_status(cid, "Skipped by Agent")
            skipped_count += 1
            decision_log.append({
                "name": candidate["name"],
                "decision": "skipped",
                "reason": reason,
                "email_ok": False,
                "score": summary["overall_score"],
            })
            yield f"  ⏭️  Skipping **{candidate['name']}** (score {summary['overall_score']}/100) — {reason}"

    # ── Step 5: Persist the run ───────────────────────────────────────────────
    yield "💾 **Step 4 / 4** — Saving run record to database…"

    run_id = create_agent_run(
        job_id=job_id,
        total=len(all_candidates),
        shortlisted=shortlisted_count,
        skipped=skipped_count,
        reasoning=overall_reasoning,
    )

    for summary in candidate_summaries:
        cid = summary["candidate_id"]
        log_entry = next((d for d in decision_log if d["name"] == candidate_map[cid]["name"]), None)
        if log_entry:
            log_agent_decision(
                run_id=run_id,
                candidate_id=cid,
                decision=log_entry["decision"],
                reason=log_entry["reason"],
                email_sent=log_entry.get("email_ok", False),
            )

    result = AgentRunResult(
        run_id=run_id,
        job_title=job["title"],
        total=len(all_candidates),
        shortlisted=shortlisted_count,
        skipped=skipped_count,
        llm_reasoning=overall_reasoning,
        decisions=decision_log,
        errors=errors,
    )

    yield (
        f"\n🎉 **Agent run complete!**  "
        f"✅ {shortlisted_count} shortlisted · "
        f"⏭️ {skipped_count} skipped · "
        f"{'⚠️ ' + str(len(errors)) + ' errors' if errors else '📬 All emails sent'}"
    )

    return result
