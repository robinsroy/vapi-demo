import requests
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("VAPI_PRIVATE_KEY")
ASSISTANT_ID = os.getenv("VAPI_ASSISTANT_ID")
PHONE_NUMBER_ID = os.getenv("VAPI_PHONE_NUMBER_ID")

# You can change this to your own number for testing
CUSTOMER_NUMBER = "+917907678328" 

payload = {
  "assistantId": ASSISTANT_ID,
  "phoneNumberId": PHONE_NUMBER_ID,
  "customer": {
    "number": CUSTOMER_NUMBER,
    "name": "domex"
  },
  "assistantOverrides": {
      # This matches your requirement exactly
      "firstMessage": "Hello domex. This is plato. What can I do for you today?",
      "variableValues": {
          "patient_name": "domex" # Pass name to context so bot knows it
      }
  }
}

print(f"Initiating call to {CUSTOMER_NUMBER}...")
response = requests.post(
    'https://api.vapi.ai/call', 
    json=payload, 
    headers={"Authorization": f"Bearer {API_KEY}"}
)

print(response.status_code)
print(response.json())
