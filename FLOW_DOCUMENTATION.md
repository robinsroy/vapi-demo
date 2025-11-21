# Complete Appointment Booking Flow Documentation

## Overview
This document explains the complete flow from initiating a call to booking an appointment with proper conflict detection.

---

## Flow Diagram

```
1. TRIGGER CALL (trigger_call.py)
   ↓
2. VAPI receives call request with:
   - First message
   - Patient name
   - Assistant configuration
   ↓
3. VAPI Assistant starts conversation
   ↓
4. Patient requests appointment with date/time
   ↓
5. VAPI calls check_availability tool
   ↓
6. Webhook processes check_availability
   - Normalizes date format
   - Converts time to 24h format
   - Checks BOOKED_APPOINTMENTS for conflicts
   - Returns availability status + suggestions
   ↓
7. VAPI receives response and tells patient:
   - If available: "That time is available!"
   - If booked: "That time is taken, but I have [suggestions]"
   ↓
8. Patient confirms a time
   ↓
9. VAPI calls book_appointment tool
   ↓
10. Webhook processes book_appointment
    - Normalizes date format
    - Converts time to 24h format
    - CHECKS FOR CONFLICTS (critical!)
    - If available: Books and confirms
    - If conflict: Returns error + suggestions
    ↓
11. VAPI confirms to patient
    ↓
12. Call ends with confirmation
```

---

## 1. Trigger Call (trigger_call.py)

**Purpose**: Initiate outbound call to patient

**Key Components**:
```python
payload = {
  "assistantId": ASSISTANT_ID,
  "phoneNumberId": PHONE_NUMBER_ID,
  "customer": {
    "number": CUSTOMER_NUMBER,
    "name": "domex"
  },
  "assistantOverrides": {
      "firstMessage": "Hello domex. This is plato. What can I do for you today?",
      "variableValues": {
          "patient_name": "domex"
      }
  }
}
```

**What happens**:
- Script sends POST to `https://api.vapi.ai/call`
- VAPI makes outbound call to patient
- Assistant says first message
- Patient name is stored in context

---

## 2. VAPI Assistant Configuration

**System Prompt** (from vapi_resources.md):
```
You are a helpful scheduler for Care Corner.

Your Process:
1. Receive Request: The user will ask for a specific date and time.
2. Check First: ALWAYS call the check_availability tool with their requested date/time.
3. Analyze Result:
    - If 'Available': Proceed to book immediately using book_appointment.
    - If 'Unavailable': Tell user and offer suggestions from the tool.
4. Finalize: Once user agrees to a suggestion, call book_appointment.
```

**Tools Configured**:
1. `check_availability(appointmentDate, appointmentTime)`
2. `book_appointment(date, time, patient_name)`

Both point to: `https://[YOUR-NGROK-URL]/api/v1/vapi-webhook`

---

## 3. check_availability Tool Flow

**When Called**: Patient requests specific date/time

**Parameters**:
- `appointmentDate`: e.g., "November 22nd", "22 Nov", "Nov 22"
- `appointmentTime`: e.g., "3:30 PM", "3 PM", "15:30"

**Processing Steps**:

### Step 1: Date Normalization
```python
date_normalized = normalize_date(appointment_date)
# "November 22nd" → "2025-11-22"
# "22 Nov" → "2025-11-22"
# Ensures consistent format for comparison
```

### Step 2: Time Parsing
```python
# Input: "3:30 PM"
# Parse: Extract hour=3, minute=30, PM flag
# Convert: 3 + 12 = 15
# Output: "15:30" (24-hour format)
```

### Step 3: Conflict Detection
```python
is_booked = (date_normalized, time_clean) in BOOKED_APPOINTMENTS
# Checks: ("2025-11-22", "15:30") in BOOKED_APPOINTMENTS
```

### Step 4: Response Generation

**If Available**:
```json
{
  "result": "Great news! 3:30 PM on November 22nd is available. Would you like to proceed?"
}
```

**If Booked (CONFLICT DETECTED)**:
```json
{
  "result": "I'm sorry, but 3:30 PM on November 22nd is already booked. However, I have these available: 4:00 PM, 4:30 PM. Would any of these work?"
}
```

**If Invalid Time**:
```json
{
  "result": "I'm sorry, but 8:00 PM is not one of our available slots. Our times are: 9:00 AM to 5:00 PM."
}
```

---

## 4. book_appointment Tool Flow

**When Called**: Patient confirms they want to book

**Parameters**:
- `date`: e.g., "November 22nd"
- `time`: e.g., "3:30 PM"
- `patient_name`: e.g., "domex"

**Processing Steps**:

### Step 1: Date & Time Normalization
```python
date_normalized = normalize_date(appointment_date)  # "2025-11-22"
time_clean = parse_to_24h(appointment_time)          # "15:30"
```

### Step 2: **CRITICAL CONFLICT CHECK**
```python
is_already_booked = (date_normalized, time_clean) in BOOKED_APPOINTMENTS

if is_already_booked:
    # CONFLICT DETECTED - Another patient already booked this
    existing_patient = BOOKED_APPOINTMENTS[(date_normalized, time_clean)]
    return error_with_suggestions()
```

**Why This Matters**:
- Prevents double-booking
- Handles race conditions (two patients booking same time)
- Ensures data consistency

### Step 3: Book or Reject

**If Available**:
```python
BOOKED_APPOINTMENTS[(date_normalized, time_clean)] = patient_name
# Now: ("2025-11-22", "15:30") → "domex"

result = "Perfect! Your appointment is confirmed for November 22nd at 3:30 PM, domex."
```

**If Conflict**:
```python
result = "I'm sorry, but 3:30 PM on November 22nd is already booked. Available times: 4:00 PM, 4:30 PM."
```

---

## 5. Data Storage Structure

### BOOKED_APPOINTMENTS Dictionary
```python
{
  ("2025-11-22", "09:00"): "John Doe",
  ("2025-11-22", "10:30"): "Jane Smith",
  ("2025-11-23", "14:00"): "domex",
  ("2025-11-25", "15:30"): "Alice Johnson"
}
```

**Key Format**: `(normalized_date, 24h_time)`
**Value**: Patient name

### ALL_SLOTS List
```python
[
  "09:00", "09:30", "10:00", "10:30", "11:00", "11:30",
  "12:00", "12:30", "13:00", "13:30", "14:00", "14:30",
  "15:00", "15:30", "16:00", "16:30", "17:00"
]
```

### Available Slots Calculation
```python
def get_available_slots(date):
    date_normalized = normalize_date(date)
    booked_times = [time for (d, time), _ in BOOKED_APPOINTMENTS.items() 
                    if d == date_normalized]
    available = [slot for slot in ALL_SLOTS if slot not in booked_times]
    return available
```

---

## 6. Conflict Detection - How It Works

### Problem (OLD CODE - FIXED):
```python
# ❌ BAD: Date not normalized before checking
available_slots = get_available_slots(appointment_date)  # Uses original format
if time_clean in available_slots:
    BOOKED_APPOINTMENTS[(normalize_date(date), time)] = name
```

**Issue**: 
- `get_available_slots("November 22nd")` normalizes to "2025-11-22"
- But if another booking used "Nov 22", it normalizes differently
- Result: Same slot appears available when it's actually booked!

### Solution (NEW CODE):
```python
# ✅ GOOD: Normalize FIRST, then check
date_normalized = normalize_date(appointment_date)
is_booked = (date_normalized, time_clean) in BOOKED_APPOINTMENTS

if is_booked:
    # CONFLICT DETECTED!
    return error_with_suggestions()
```

**Why This Works**:
- All dates converted to "YYYY-MM-DD" format
- All times converted to "HH:MM" 24-hour format
- Consistent keys = accurate conflict detection

---

## 7. Example Scenarios

### Scenario 1: Successful Booking
```
Patient: "I'd like to book November 22nd at 3 PM"
→ check_availability("November 22nd", "3 PM")
→ Webhook: Normalize → ("2025-11-22", "15:00")
→ Check: Not in BOOKED_APPOINTMENTS
→ Response: "3 PM is available!"

Patient: "Yes, please book it"
→ book_appointment("November 22nd", "3 PM", "domex")
→ Webhook: Normalize → ("2025-11-22", "15:00")
→ Check: Still not booked
→ Book: BOOKED_APPOINTMENTS[("2025-11-22", "15:00")] = "domex"
→ Response: "Confirmed for November 22nd at 3 PM!"
```

### Scenario 2: Conflict Detected
```
Patient 1 books: ("2025-11-22", "15:00") → "Alice"

Patient 2: "I'd like to book Nov 22 at 3 PM"
→ check_availability("Nov 22", "3 PM")
→ Webhook: Normalize → ("2025-11-22", "15:00")
→ Check: ("2025-11-22", "15:00") in BOOKED_APPOINTMENTS ✅
→ Response: "3 PM is already booked. Available: 3:30 PM, 4:00 PM"

Patient 2: "Okay, 3:30 PM then"
→ book_appointment("Nov 22", "3:30 PM", "Bob")
→ Webhook: Normalize → ("2025-11-22", "15:30")
→ Check: Not booked ✅
→ Book: BOOKED_APPOINTMENTS[("2025-11-22", "15:30")] = "Bob"
→ Response: "Confirmed for Nov 22 at 3:30 PM!"
```

### Scenario 3: Race Condition Prevention
```
Patient 1 & 2 simultaneously say: "Book Nov 22 at 3 PM"

Request 1 arrives:
→ book_appointment normalizes → ("2025-11-22", "15:00")
→ Check: Not booked
→ Book: BOOKED_APPOINTMENTS[("2025-11-22", "15:00")] = "Patient1"

Request 2 arrives 100ms later:
→ book_appointment normalizes → ("2025-11-22", "15:00")
→ Check: ALREADY BOOKED by Patient1! ✅ CONFLICT DETECTED
→ Response: "Sorry, just booked. Available: 3:30 PM, 4:00 PM"
```

---

## 8. Key Improvements Made

### 1. **Consistent Date Normalization**
- ✅ Normalize date BEFORE all checks
- ✅ Prevents format mismatches
- ✅ "November 22nd" = "Nov 22" = "2025-11-22"

### 2. **Pre-Booking Conflict Check**
- ✅ Check `BOOKED_APPOINTMENTS` BEFORE booking
- ✅ Prevents double-booking
- ✅ Handles race conditions

### 3. **Enhanced Logging**
- ✅ Log normalized values
- ✅ Log conflict detection results
- ✅ Easier debugging

### 4. **Better Error Messages**
- ✅ Distinguish between "booked" vs "invalid time"
- ✅ Provide specific alternatives
- ✅ Clear patient communication

---

## 9. Testing the Flow

### Test 1: Basic Booking
```bash
# 1. Start server
cd "C:\Ba0Ba0 Projects\vapi demo\backend"
uv run uvicorn app.main:app --reload

# 2. Start ngrok (in another terminal)
ngrok http 8000

# 3. Update VAPI assistant with ngrok URL

# 4. Trigger call
uv run python trigger_call.py

# 5. Say: "I'd like to book November 22nd at 3 PM"
# Expected: "3 PM is available!"

# 6. Say: "Yes, please"
# Expected: "Confirmed for November 22nd at 3 PM!"
```

### Test 2: Conflict Detection
```bash
# After Test 1...

# 7. Trigger another call
uv run python trigger_call.py

# 8. Say: "I want Nov 22 at 3 PM" (same time, different format)
# Expected: "3 PM is already booked. Available times: 3:30 PM, 4:00 PM"

# 9. Say: "Okay, 3:30 PM"
# Expected: "Confirmed for Nov 22 at 3:30 PM!"
```

### Test 3: Invalid Time
```bash
# 10. Say: "I want Nov 22 at 8 PM" (outside business hours)
# Expected: "8 PM is not available. Our times are 9 AM to 5 PM"
```

---

## 10. Common Issues & Solutions

### Issue: "Time shows available but fails to book"
**Cause**: Date normalization inconsistency
**Solution**: ✅ FIXED - Now normalizes date before all checks

### Issue: "Same time booked twice"
**Cause**: Missing conflict check in book_appointment
**Solution**: ✅ FIXED - Added pre-booking conflict validation

### Issue: "Different date formats cause conflicts"
**Cause**: "Nov 22" vs "November 22nd" treated as different dates
**Solution**: ✅ FIXED - normalize_date() handles all formats

### Issue: "12 PM becomes 00:00 or 24:00"
**Cause**: Incorrect 12-hour to 24-hour conversion
**Solution**: ✅ FIXED - Special handling for 12 AM/PM

---

## 11. Next Steps / Future Enhancements

1. **Persistent Storage**: Replace in-memory dict with database
2. **Multi-Doctor Support**: Track appointments per doctor
3. **Appointment Duration**: Support 15/30/60 minute slots
4. **Cancellation**: Add cancel_appointment tool
5. **Rescheduling**: Add reschedule_appointment tool
6. **SMS Reminders**: Send confirmation SMS after booking
7. **Calendar Integration**: Sync with Google Calendar

---

## Summary

The flow now properly:
1. ✅ Triggers outbound calls via VAPI
2. ✅ Checks availability with conflict detection
3. ✅ Normalizes dates/times for consistency
4. ✅ Prevents double-booking with pre-booking validation
5. ✅ Suggests alternatives when conflicts occur
6. ✅ Books appointments with confirmation

**The conflict detection issue is FIXED!** 🎉
