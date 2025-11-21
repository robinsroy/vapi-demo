from fastapi import APIRouter, Request, HTTPException
from app.schemas.vapi import VapiRequest
from typing import List
import json

router = APIRouter()

# --- MOCK DATABASE ---
# All possible time slots from 9 AM to 5 PM (30-minute intervals)
ALL_SLOTS = [
    "09:00", "09:30", "10:00", "10:30", "11:00", "11:30",  # Morning
    "12:00", "12:30", "13:00", "13:30", "14:00", "14:30",  # Afternoon  
    "15:00", "15:30", "16:00", "16:30", "17:00"            # Late afternoon
]

# Track booked appointments: {(date, time): patient_name}
BOOKED_APPOINTMENTS = {}

def normalize_date(date_str: str) -> str:
    """
    Normalize date string to consistent format to prevent mismatches.
    Handles: "November 22nd", "22nd November", "Nov 22 2026", "22 Nov", etc.
    Returns: "YYYY-MM-DD" (ISO format)
    """
    import re
    from datetime import datetime
    
    # If already in ISO format (YYYY-MM-DD), return as-is
    if re.match(r'^\d{4}-\d{2}-\d{2}$', date_str):
        return date_str
    
    # Remove ordinal suffixes (st, nd, rd, th)
    date_clean = re.sub(r'(\d+)(st|nd|rd|th)', r'\1', date_str)
    
    # Common patterns to try
    patterns = [
        "%B %d %Y",   # "November 22 2025"
        "%d %B %Y",   # "22 November 2025"
        "%b %d %Y",   # "Nov 22 2025"
        "%d %b %Y",   # "22 Nov 2025"
        "%B %d",      # "November 22" (no year)
        "%d %B",      # "22 November" (no year)
        "%b %d",      # "Nov 22" (no year)
        "%d %b",      # "22 Nov" (no year)
        "%Y-%m-%d",   # "2025-11-22" (ISO format)
        "%m/%d/%Y",   # "11/22/2025"
        "%d/%m/%Y",   # "22/11/2025"
    ]
    
    for pattern in patterns:
        try:
            parsed = datetime.strptime(date_clean.strip(), pattern)
            # If no year provided (defaults to 1900), use current year
            if parsed.year == 1900:
                parsed = parsed.replace(year=datetime.now().year)
            return parsed.strftime("%Y-%m-%d")
        except ValueError:
            continue
    
    # If all parsing fails, return original (fallback)
    logger.warning(f"Could not normalize date: {date_str}, using as-is")
    return date_str

def get_available_slots(date: str) -> list:
    """Get available slots for a specific date"""
    # Normalize the date before checking
    date_normalized = normalize_date(date)
    booked_times = [time for (d, time), _ in BOOKED_APPOINTMENTS.items() if d == date_normalized]
    available = [slot for slot in ALL_SLOTS if slot not in booked_times]
    return available

def parse_time_to_24h(time_str: str) -> str:
    """
    Parse various time formats to 24-hour HH:MM format.
    Handles: "11 AM", "11AM", "11 am", "3:30 PM", "3:30PM", "15:00", etc.
    Returns: "HH:MM" in 24-hour format
    """
    import re
    
    time_str = time_str.strip()
    
    # Check for AM/PM (case insensitive)
    is_pm = bool(re.search(r'pm|p\.m\.', time_str, re.IGNORECASE))
    is_am = bool(re.search(r'am|a\.m\.', time_str, re.IGNORECASE))
    
    # Remove all AM/PM markers and extra spaces
    time_clean = re.sub(r'(am|pm|a\.m\.|p\.m\.)', '', time_str, flags=re.IGNORECASE).strip()
    
    # Parse hour and minute
    if ":" in time_clean:
        parts = time_clean.split(":")
        hour = int(parts[0].strip())
        minute = parts[1].strip().zfill(2)  # Ensure 2 digits
    else:
        hour = int(time_clean)
        minute = "00"
    
    # Convert to 24-hour format
    if is_pm and hour != 12:
        hour += 12
    elif is_am and hour == 12:
        hour = 0
    
    # Format as HH:MM with leading zeros
    return f"{hour:02d}:{minute}"

def format_time_12h(time_24h: str) -> str:
    """Convert 24h format (HH:MM) to 12h format (H:MM AM/PM)"""
    hour, minute = time_24h.split(":")
    hour = int(hour)
    
    if hour == 0:
        return f"12:{minute} AM"
    elif hour < 12:
        return f"{hour}:{minute} AM" if minute != "00" else f"{hour} AM"
    elif hour == 12:
        return f"12:{minute} PM" if minute != "00" else f"12 PM"
    else:
        hour_12 = hour - 12
        return f"{hour_12}:{minute} PM" if minute != "00" else f"{hour_12} PM"

import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@router.post("/vapi-webhook")
async def vapi_webhook(request: Request):
    body = await request.json()
    logger.info("--------------------------------------------------")
    logger.info("Received Webhook Payload (Raw):")
    logger.info(json.dumps(body, indent=2))
    logger.info("--------------------------------------------------")

    try:
        payload = VapiRequest(**body)
    except Exception as e:
        logger.error(f"Validation Error: {e}")
        pass
    
    results = []
    
    # If validation failed, payload might be undefined or we need to work with body
    if 'payload' not in locals():
        class MockPayload:
            class Message:
                toolCalls = []
                toolCallList = []
            message = Message()
        
        if 'message' in body:
            pass
        
        payload = MockPayload()

    results = []

    # Collect all tool calls from both possible fields
    calls_to_process = []
    
    if payload.message.toolCalls:
        for tc in payload.message.toolCalls:
            calls_to_process.append((tc.id, tc.function.name, tc.function.arguments))
            
    if payload.message.toolCallList:
        for tc in payload.message.toolCallList:
            # Try to get name/args from flat structure or nested function
            t_name = tc.name
            t_args = tc.arguments
            
            if not t_name and tc.function:
                t_name = tc.function.name
                t_args = tc.function.arguments
                
            if t_name and t_args is not None:
                calls_to_process.append((tc.id, t_name, t_args))
            else:
                logger.warning(f"Skipping tool call {tc.id} - missing name or arguments: {tc}")

    # Loop through all tool calls in the request
    try:
        for call_id, func_name, args in calls_to_process:
            
            result_text = ""

            # --- LOGIC: CHECK & SUGGEST ---
            if func_name == "check_availability":
                appointment_date = args.get("appointmentDate")
                appointment_time = args.get("appointmentTime")
                
                logger.info(f"Checking availability for date: {appointment_date}, time: {appointment_time}")
                
                if appointment_time and appointment_date:
                    # Normalize date FIRST to ensure consistent comparison
                    date_normalized = normalize_date(appointment_date)
                    logger.info(f"Original date: {appointment_date}, Normalized to: {date_normalized}")
                    
                    # Parse time using robust parsing function
                    req_clean = parse_time_to_24h(appointment_time)
                    logger.info(f"Original time: {appointment_time}, Parsed to 24h format: {req_clean}")
                    
                    # Check if this exact slot is already booked (CONFLICT DETECTION)
                    is_booked = (date_normalized, req_clean) in BOOKED_APPOINTMENTS
                    logger.info(f"Checking if ({date_normalized}, {req_clean}) is booked: {is_booked}")
                    logger.info(f"Currently booked appointments: {BOOKED_APPOINTMENTS}")
                    
                    # Get available slots for this date
                    available_slots = get_available_slots(date_normalized)
                    logger.info(f"Available slots for {date_normalized}: {available_slots}")
                    
                    if req_clean in available_slots:
                        result_text = f"Great news! {appointment_time} on {appointment_date} is available. Would you like to proceed with booking this time?"
                    else:
                        # Check if it's booked or just not a valid slot
                        if req_clean in ALL_SLOTS:
                            # It's a valid slot but booked
                            if available_slots:
                                # Suggest nearest alternatives
                                suggestions = available_slots[:2]  # Take first 2 available
                                suggestions_formatted = [format_time_12h(s) for s in suggestions]
                                result_text = (
                                    f"I'm sorry, but {appointment_time} on {appointment_date} is already booked. "
                                    f"However, I have these available time slots: {', '.join(suggestions_formatted)}. "
                                    f"Would any of these work for you?"
                                )
                            else:
                                result_text = f"I'm sorry, but {appointment_date} is fully booked. Could you please try another date?"
                        else:
                            # Not a valid slot time
                            if available_slots:
                                suggestions = available_slots[:2]
                                suggestions_formatted = [format_time_12h(s) for s in suggestions]
                                result_text = (
                                    f"I'm sorry, but {appointment_time} is not one of our available time slots. "
                                    f"Our available times on {appointment_date} are: {', '.join(suggestions_formatted)}. "
                                    f"Which time would work best for you?"
                                )
                            else:
                                result_text = f"I'm sorry, but {appointment_date} is fully booked. Please try another date."
                else:
                    result_text = "Please provide both a date and time to check."

            # --- LOGIC: BOOK ---
            elif func_name == "book_appointment":
                appointment_date = args.get("date")
                appointment_time = args.get("time")
                patient_name = args.get("patient_name", "Guest")
                
                logger.info(f"Booking appointment for {patient_name} on {appointment_date} at {appointment_time}")
                
                if appointment_date and appointment_time:
                    # Normalize date FIRST to ensure consistent comparison
                    date_normalized = normalize_date(appointment_date)
                    logger.info(f"Original date: {appointment_date}, Normalized to: {date_normalized}")
                    
                    # Parse time using robust parsing function
                    time_clean = parse_time_to_24h(appointment_time)
                    logger.info(f"Original time: {appointment_time}, Parsed to 24h format: {time_clean}")
                    
                    # CRITICAL: Check if this exact slot is already booked (CONFLICT DETECTION)
                    is_already_booked = (date_normalized, time_clean) in BOOKED_APPOINTMENTS
                    
                    if is_already_booked:
                        # CONFLICT DETECTED!
                        existing_patient = BOOKED_APPOINTMENTS[(date_normalized, time_clean)]
                        logger.warning(f"⚠️ CONFLICT: Slot ({date_normalized}, {time_clean}) already booked by {existing_patient}")
                        
                        # Get alternative suggestions
                        available_slots = get_available_slots(date_normalized)
                        if available_slots:
                            suggestions = available_slots[:2]
                            suggestions_formatted = [format_time_12h(s) for s in suggestions]
                            result_text = (
                                f"I'm sorry, but {appointment_time} on {appointment_date} is already booked. "
                                f"However, I have these available times: {', '.join(suggestions_formatted)}. "
                                f"Would you like to book one of these instead?"
                            )
                        else:
                            result_text = f"I'm sorry, but {appointment_date} is fully booked. Would you like to try a different date?"
                    else:
                        # Verify slot is in valid time range
                        if time_clean in ALL_SLOTS:
                            # Book it!
                            BOOKED_APPOINTMENTS[(date_normalized, time_clean)] = patient_name
                            logger.info(f"✅ BOOKED: {date_normalized} (from '{appointment_date}') at {time_clean} for {patient_name}")
                            logger.info(f"Updated bookings: {BOOKED_APPOINTMENTS}")
                            result_text = f"Perfect! Your appointment is confirmed for {appointment_date} at {appointment_time}, {patient_name}. We look forward to seeing you!"
                        else:
                            # Not a valid slot time
                            logger.warning(f"⚠️ Invalid time slot: {time_clean}")
                            available_slots = get_available_slots(date_normalized)
                            if available_slots:
                                suggestions = available_slots[:2]
                                suggestions_formatted = [format_time_12h(s) for s in suggestions]
                                result_text = (
                                    f"I'm sorry, but {appointment_time} is not one of our available time slots. "
                                    f"Our available times on {appointment_date} are: {', '.join(suggestions_formatted)}. "
                                    f"Which time would work best for you?"
                                )
                            else:
                                result_text = f"I'm sorry, but {appointment_date} is fully booked. Would you like to try a different date?"
                else:
                    result_text = "Please provide date, time, and patient name to book."

            # Format response for Vapi
            results.append({
                "toolCallId": call_id,
                "result": result_text
            })
    except Exception as e:
        logger.error(f"ERROR processing tool call: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    return {"results": results}
