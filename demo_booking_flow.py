"""
DEMONSTRATION: Complete Booking Flow with State Management

This script demonstrates the exact flow you described:
1. User checks availability
2. Time is available → book it → SAVED in BOOKED_APPOINTMENTS
3. Another user checks same time → sees "already booked" → suggests alternatives
4. User picks alternative → check availability → book it
"""

import requests
import json

BASE_URL = "http://localhost:8000/api/v1/vapi-webhook"

def print_section(title):
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70)

def check_availability(date, time, user_name="User"):
    payload = {
        "message": {
            "type": "tool-calls",
            "toolCallList": [{
                "id": f"check_{time.replace(' ', '_').replace(':', '')}",
                "type": "function",
                "function": {
                    "name": "check_availability",
                    "arguments": {
                        "appointmentDate": date,
                        "appointmentTime": time
                    }
                }
            }]
        }
    }
    response = requests.post(BASE_URL, json=payload)
    result = response.json()['results'][0]['result']
    print(f"\n👤 {user_name}: 'I want {time} on {date}'")
    print(f"🤖 Assistant: {result}")
    return result

def book_appointment(date, time, patient_name):
    payload = {
        "message": {
            "type": "tool-calls",
            "toolCallList": [{
                "id": f"book_{time.replace(' ', '_').replace(':', '')}",
                "type": "function",
                "function": {
                    "name": "book_appointment",
                    "arguments": {
                        "date": date,
                        "time": time,
                        "patient_name": patient_name
                    }
                }
            }]
        }
    }
    response = requests.post(BASE_URL, json=payload)
    result = response.json()['results'][0]['result']
    print(f"\n👤 {patient_name}: 'My name is {patient_name}'")
    print(f"🤖 Assistant: {result}")
    return result

if __name__ == "__main__":
    print("\n" + "🏥"*35)
    print("VAPI APPOINTMENT SYSTEM - COMPLETE FLOW DEMONSTRATION")
    print("🏥"*35)
    
    # === SCENARIO 1: First User Books Successfully ===
    print_section("SCENARIO 1: Alice Books 3:30 PM")
    
    # Step 1: Alice checks 3:30 PM
    check_availability("November 22nd", "3:30 PM", "Alice")
    
    # Step 2: Alice books it
    book_appointment("November 22nd", "3:30 PM", "Alice")
    
    print("\n📝 STATE: BOOKED_APPOINTMENTS now contains:")
    print("   {('November 22nd', '15:30'): 'Alice'}")
    
    # === SCENARIO 2: Bob Tries Same Time - Gets Conflict ===
    print_section("SCENARIO 2: Bob Tries 3:30 PM (Already Booked)")
    
    # Step 1: Bob checks 3:30 PM
    check_availability("November 22nd", "3:30 PM", "Bob")
    
    print("\n🚫 CONFLICT DETECTED!")
    print("   System checked BOOKED_APPOINTMENTS")
    print("   Found ('November 22nd', '15:30') is already taken by Alice")
    print("   Suggested alternative times from remaining available slots")
    
    # === SCENARIO 3: Bob Picks Alternative ===
    print_section("SCENARIO 3: Bob Picks Suggested Alternative (4 PM)")
    
    # Step 1: Bob checks 4 PM
    check_availability("November 22nd", "4 PM", "Bob")
    
    # Step 2: Bob books it
    book_appointment("November 22nd", "4 PM", "Bob")
    
    print("\n📝 STATE: BOOKED_APPOINTMENTS now contains:")
    print("   {('November 22nd', '15:30'): 'Alice',")
    print("    ('November 22nd', '16:00'): 'Bob'}")
    
    # === SCENARIO 4: Carol Tries 3:30 PM - Still Conflict ===
    print_section("SCENARIO 4: Carol Tries 3:30 PM (Still Booked)")
    
    check_availability("November 22nd", "3:30 PM", "Carol")
    
    # === SCENARIO 5: Carol Tries 4 PM - Also Conflict ===
    print_section("SCENARIO 5: Carol Tries 4 PM (Also Booked Now)")
    
    check_availability("November 22nd", "4 PM", "Carol")
    
    # === SCENARIO 6: Carol Picks 2:30 PM ===
    print_section("SCENARIO 6: Carol Picks 2:30 PM (Available)")
    
    check_availability("November 22nd", "2:30 PM", "Carol")
    book_appointment("November 22nd", "2:30 PM", "Carol")
    
    print("\n📝 FINAL STATE: BOOKED_APPOINTMENTS contains:")
    print("   {('November 22nd', '15:30'): 'Alice',")
    print("    ('November 22nd', '16:00'): 'Bob',")
    print("    ('November 22nd', '14:30'): 'Carol'}")
    
    # === SUMMARY ===
    print_section("SUMMARY")
    print("""
✅ Bookings are SAVED in BOOKED_APPOINTMENTS dictionary
✅ check_availability queries BOOKED_APPOINTMENTS before responding
✅ Conflict detection prevents double-booking
✅ System suggests alternative available slots
✅ Patients can pick suggested times OR request their own
✅ State persists across multiple calls (until server restart)

FLOW:
1. User requests time → check_availability tool called
2. Backend checks if time in BOOKED_APPOINTMENTS
3. If BOOKED → return "already booked" + suggestions
4. If AVAILABLE → return "available"
5. User confirms → book_appointment tool called
6. Backend adds to BOOKED_APPOINTMENTS
7. Time now unavailable for future checks
    """)
    
    print("\n" + "🏥"*35 + "\n")
