"""
Test date normalization fix
This should prevent double booking when Vapi sends different date formats
"""
import requests
import json

BASE_URL = "http://localhost:8000/api/v1/vapi-webhook"

def test_scenario(title, date, time, name):
    print(f"\n{'='*60}")
    print(f"{title}")
    print(f"{'='*60}")
    
    # Check availability
    check_payload = {
        "message": {
            "type": "tool-calls",
            "toolCallList": [{
                "id": f"check_{name}",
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
    
    response = requests.post(BASE_URL, json=check_payload)
    result = response.json()['results'][0]['result']
    print(f"Date format: '{date}'")
    print(f"Check result: {result[:80]}...")
    
    # If available, try to book
    if "available" in result.lower() and "already booked" not in result.lower():
        book_payload = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [{
                    "id": f"book_{name}",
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
        
        response = requests.post(BASE_URL, json=book_payload)
        result = response.json()['results'][0]['result']
        print(f"Book result: {result[:80]}...")

if __name__ == "__main__":
    print("\n" + "="*60)
    print("DATE NORMALIZATION FIX - TEST")
    print("="*60)
    print("\nTesting that different date formats map to same date...")
    
    # Test 1: Book with "December 25th" format
    test_scenario(
        "TEST 1: Book with 'December 25th' format",
        "December 25th",
        "2 PM",
        "Alice"
    )
    
    # Test 2: Try to book same date with "25th December" format (should show conflict)
    test_scenario(
        "TEST 2: Try '25th December' format (should be CONFLICT)",
        "25th December",
        "2 PM",
        "Bob"
    )
    
    # Test 3: Try another variation "Dec 25" (should also show conflict)
    test_scenario(
        "TEST 3: Try 'Dec 25' format (should be CONFLICT)",
        "Dec 25",
        "2 PM",
        "Carol"
    )
    
    # Test 4: Different time same date (should be available)
    test_scenario(
        "TEST 4: Different time '25th December 3 PM' (should be AVAILABLE)",
        "25th December",
        "3 PM",
        "David"
    )
    
    print("\n" + "="*60)
    print("TEST COMPLETE")
    print("="*60)
    print("\nIf fix works:")
    print("- Test 1: Alice books December 25th at 2 PM ✅")
    print("- Test 2: Bob gets CONFLICT (same date, same time) ✅")
    print("- Test 3: Carol gets CONFLICT (same date, same time) ✅")
    print("- Test 4: David books successfully (same date, different time) ✅")
    print()
