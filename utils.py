from datetime import datetime, timedelta


def today_str():
   
    return datetime.now().strftime("%Y-%m-%d")


def date_days_ago(days):
   
    return (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")


def format_minutes(total_minutes):
   
    total_minutes = int(total_minutes)
    hours = total_minutes // 60
    minutes = total_minutes % 60
    if hours and minutes:
        return f"{hours}h {minutes}m"
    if hours:
        return f"{hours}h"
    return f"{minutes}m"


def format_seconds(total_seconds):
    
    total_seconds = int(total_seconds)
    minutes = total_seconds // 60
    seconds = total_seconds % 60
    return f"{minutes:02d}:{seconds:02d}"


def clamp(value, low, high):
    
    return max(low, min(high, value))


def safe_divide(numerator, denominator, default=0):
  
    if denominator == 0:
        return default
    return numerator / denominator
