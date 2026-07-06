from utils import date_days_ago, safe_divide, clamp
import database

def calculate_momentum(days=7):
    
    start_date = date_days_ago(days - 1)
    end_date = date_days_ago(0)
    sessions = database.get_sessions_between(start_date, end_date)

    if not sessions:
        return {
            "score": 0,
            "reason": "No sessions logged in the last week yet. Momentum starts building "
                       "as soon as you complete your first focus session.",
        }

    total_planned = sum(s["planned_minutes"] for s in sessions)
    total_completed = sum(s["completed_minutes"] for s in sessions)
    total_distraction_min = sum(s["distraction_seconds"] for s in sessions) / 60

    completion_ratio = safe_divide(total_completed, total_planned, default=0)
    completion_score = clamp(completion_ratio, 0, 1) * 40

    days_with_session = len({s["date"] for s in sessions})
    consistency_score = safe_divide(days_with_session, days) * 30

    focus_time = total_completed
    distraction_ratio = safe_divide(total_distraction_min, focus_time + total_distraction_min, 0)
    focus_quality_score = (1 - clamp(distraction_ratio, 0, 1)) * 20

    trend_score = _recent_trend_score(sessions)

    score = completion_score + consistency_score + focus_quality_score + trend_score
    score = round(clamp(score, 0, 100), 1)

    reason = _build_momentum_reason(
        completion_ratio, days_with_session, days, distraction_ratio, trend_score
    )

    database.save_momentum(date_days_ago(0), score, reason)
    return {"score": score, "reason": reason}


def _recent_trend_score(sessions):
    
    if len(sessions) < 2:
        return 5 

    midpoint = len(sessions) // 2
    older_half = sessions[:midpoint]
    newer_half = sessions[midpoint:]

    older_ratio = safe_divide(
        sum(s["completed_minutes"] for s in older_half),
        sum(s["planned_minutes"] for s in older_half),
        0,
    )
    newer_ratio = safe_divide(
        sum(s["completed_minutes"] for s in newer_half),
        sum(s["planned_minutes"] for s in newer_half),
        0,
    )

    improvement = newer_ratio - older_ratio
    return clamp(10 + (improvement * 20), 0, 10)


def _build_momentum_reason(completion_ratio, days_with_session, days, distraction_ratio, trend_score):
    
    pieces = []

    if completion_ratio >= 0.8:
        pieces.append("you're consistently finishing what you plan")
    elif completion_ratio >= 0.4:
        pieces.append("you're completing a moderate share of your planned time")
    else:
        pieces.append("planned sessions haven't been fully completed lately")

    pieces.append(f"you focused on {days_with_session} of the last {days} days")

    if distraction_ratio < 0.15:
        pieces.append("distractions have been low")
    elif distraction_ratio < 0.35:
        pieces.append("distractions have been moderate")
    else:
        pieces.append("distractions have been eating into your focus time")

    if trend_score >= 12:
        pieces.append("and your recent sessions are trending upward")
    elif trend_score <= 6:
        pieces.append("and your recent sessions are trending downward")

    return "Momentum reflects that " + ", ".join(pieces) + "."


def needs_recovery_plan(gap_threshold=2):
   
    sessions = database.get_all_sessions()
    if not sessions:
        return False

    last_session_date = max(s["date"] for s in sessions)
    gap_days = _days_between(last_session_date, date_days_ago(0))
    if gap_days < gap_threshold:
        return False

    # Only show the recovery message once per gap, not on every single
    # launch while the user is still deciding when to come back.
    already_shown_for = database.get_setting("recovery_shown_for_date", "")
    if already_shown_for == last_session_date:
        return False

    return True


def mark_recovery_shown():
   
    sessions = database.get_all_sessions()
    if sessions:
        last_session_date = max(s["date"] for s in sessions)
        database.set_setting("recovery_shown_for_date", last_session_date)


def days_since_last_session():
   
    sessions = database.get_all_sessions()
    if not sessions:
        return 0
    last_session_date = max(s["date"] for s in sessions)
    return _days_between(last_session_date, date_days_ago(0))


def _days_between(earlier_date_str, later_date_str):
    from datetime import datetime
    earlier = datetime.strptime(earlier_date_str, "%Y-%m-%d")
    later = datetime.strptime(later_date_str, "%Y-%m-%d")
    return (later - earlier).days


def generate_recovery_plan(missed_days, previous_average_minutes):
    
    if previous_average_minutes <= 0:
        previous_average_minutes = 25  

   
    recovery_days = clamp(missed_days, 2, 5)
    plan = []

    for day in range(1, recovery_days + 1):
        fraction = day / recovery_days
        planned = round(previous_average_minutes * clamp(fraction, 0.4, 1.0))
        if day == recovery_days:
            note = "Back to your normal planned session length."
        elif day == 1:
            note = "A light session to rebuild the habit, not to prove anything."
        else:
            note = "Slightly longer than yesterday - building back up steadily."
        plan.append({"day": day, "planned_minutes": planned, "note": note})

    return plan



def evaluate_pivot(planned_minutes, minutes_elapsed, minutes_remaining_in_day, distraction_seconds):
   
    distraction_minutes = distraction_seconds / 60
    remaining_planned = max(planned_minutes - minutes_elapsed, 0)

    
    if minutes_remaining_in_day >= remaining_planned and distraction_minutes < remaining_planned * 0.3:
        return {
            "action": "continue",
            "suggested_minutes": remaining_planned,
            "message": "Your plan is still realistic. Keep going as scheduled.",
        }

    
    if minutes_remaining_in_day < remaining_planned:
        today_chunk = max(minutes_remaining_in_day - 5, 5)
        leftover = round(remaining_planned - today_chunk)
        return {
            "action": "split",
            "suggested_minutes": today_chunk,
            "leftover_minutes": leftover,
            "message": (
                f"There isn't enough time left today to finish the full plan. "
                f"Let's do {round(today_chunk)} focused minutes now, and carry "
                f"{leftover} minutes over to tomorrow instead of calling today a failure."
            ),
        }

   
    if distraction_minutes >= remaining_planned * 0.3:
        reduced = round(remaining_planned * 0.6)
        return {
            "action": "reduce",
            "suggested_minutes": reduced,
            "message": (
                "Distractions have taken up a large chunk of this session. "
                f"Let's scale the remaining goal down to {reduced} minutes so it stays achievable."
            ),
        }

   
    return {
        "action": "reschedule",
        "suggested_minutes": remaining_planned,
        "message": "Today's plan needs to move. Consider rescheduling the remaining time to tomorrow.",
    }
