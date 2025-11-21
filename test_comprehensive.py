"""
Comprehensive test suite for Vapi appointment booking system
Tests:
1. 3:30 PM availability (should be available now)
2. 3:30 AM availability (should not exist in slots)
3. Booking 3:30 PM
4. Conflict detection for 3:30 PM after booking
5. Checking other PM slots are still available
"""

import requests
import json

BASE_URL = "http://localhost:8000/api/v1/vapi-webhook"

def test_check_availability(date, time, test_name):
    payload = {
        "message": {
            "type": "tool-calls",
            "toolCallList": [{
                "id": f"test_{test_name}",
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
    result = response.json()
    print(f"\n{'='*60}")
    print(f"TEST: {test_name}")
    print(f"Checking: {time} on {date}")
    print(f"Response: {result['results'][0]['result']}")
    return result

def test_book_appointment(date, time, name, test_name):
    payload = {
        "message": {
            "type": "tool-calls",
            "toolCallList": [{
                "id": f"test_{test_name}",
                "type": "function",
                "function": {
                    "name": "book_appointment",
                    "arguments": {
                        "date": date,
                        "time": time,
                        "patient_name": name
                    }
                }
            }]
        }
    }
    response = requests.post(BASE_URL, json=payload)
    result = response.json()
    print(f"\n{'='*60}")
    print(f"TEST: {test_name}")
    print(f"Booking: {time} on {date} for {name}")
    print(f"Response: {result['results'][0]['result']}")
    return result

if __name__ == "__main__":
    print("\n" + "="*60)
    print("VAPI APPOINTMENT SYSTEM - COMPREHENSIVE TESTS")
    print("="*60)
    
    # Test 1: Check 3:30 PM (should be available)
    test_check_availability("November 22nd", "3:30 PM", "3:30_PM_available")
    
    # Test 2: Check 3:30 AM (should not be a valid slot)
    test_check_availability("November 22nd", "3:30 AM", "3:30_AM_invalid")
    
    # Test 3: Book 3:30 PM
    test_book_appointment("November 22nd", "3:30 PM", "Alice Smith", "book_330pm")
    
    # Test 4: Try to check 3:30 PM again (should show conflict)
    test_check_availability("November 22nd", "3:30 PM", "3:30_PM_conflict")
    
    # Test 5: Check another PM slot (4 PM should still be available)
    test_check_availability("November 22nd", "4 PM", "4_PM_available")
    
    # Test 6: Check an AM slot
    test_check_availability("November 22nd", "11 AM", "11_AM_available")
    
    print("\n" + "="*60)
    print("ALL TESTS COMPLETED")
    print("="*60 + "\n")
