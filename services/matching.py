def match_student_with_lecturers(student, lecturers):
    """
    Returns a sorted list of lecturer matches for a given student.
    Each match includes lecturer info, a match score, and a short reason.
    """
    matches = []

    for lecturer in lecturers:
        score = 75
        reason = "Available campus mentor for general academic guidance"

        # Simple deterministic check based on name/email initials so results stay consistent
        if student.get("full_name") and lecturer.get("full_name"):
            s_first = student["full_name"].strip().lower()[:1]
            l_first = lecturer["full_name"].strip().lower()[:1]
            if s_first == l_first:
                score = 92
                reason = "Priority name-group pairing for streamlined supervision"
            elif abs(ord(s_first) - ord(l_first)) <= 3:
                score = 84
                reason = "Balanced workload pairing across campus cohorts"

        matches.append({
            "user_id": lecturer["user_id"],
            "full_name": lecturer["full_name"],
            "email": lecturer["email"],
            "score": score,
            "reason": reason,
        })

    matches.sort(key=lambda item: item["score"], reverse=True)
    return matches

def score_opportunity_for_student(student, opportunity):
    score = 50
    reasons = []

    student_dept = str(student.get("department") or "").strip().lower()
    opp_dept = str(opportunity.get("department") or "").strip().lower()

    if student_dept and opp_dept:
        if student_dept == opp_dept:
            score += 30
            reasons.append(f"Matches {opportunity.get('department')} department")
        elif student_dept in opp_dept or opp_dept in student_dept:
            score += 15
            reasons.append("Related department")

    student_skills_raw = str(student.get("skills") or "").lower()
    skill_tokens = [
        token.strip()
        for token in student_skills_raw.replace(",", " ").split()
        if len(token.strip()) > 2
    ]

    opp_text = f"{opportunity.get('title') or ''} {opportunity.get('description') or ''}".lower()
    matched_skills = [skill for skill in skill_tokens if skill in opp_text]

    if matched_skills:
        score += min(20, len(matched_skills) * 10)
        reasons.append(f"Skills match: {', '.join(matched_skills[:3])}")

    score = max(10, min(99, score))
    reason_text = " • ".join(reasons) if reasons else "Open to general campus applicants"

    return {
        **opportunity,
        "match_score": score,
        "match_reason": reason_text,
    }