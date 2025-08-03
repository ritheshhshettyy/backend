#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for Temple Management System
Tests all endpoints with proper authentication, role-based access, and data validation
"""

import requests
import json
from datetime import datetime, timedelta
import uuid
import time

# Configuration
BASE_URL = "https://5bf7ee77-0a9a-4503-8d62-bcee9ede9146.preview.emergentagent.com/api"
HEADERS = {"Content-Type": "application/json"}

# Test data storage
test_data = {
    "admin_token": None,
    "user_token": None,
    "admin_user": None,
    "regular_user": None,
    "temple_id": None,
    "event_id": None,
    "donation_id": None,
    "booking_id": None
}

def log_test(test_name, status, details=""):
    """Log test results"""
    status_symbol = "✅" if status == "PASS" else "❌"
    print(f"{status_symbol} {test_name}: {details}")
    return status == "PASS"

def make_request(method, endpoint, data=None, token=None, expected_status=200):
    """Make HTTP request with proper error handling"""
    url = f"{BASE_URL}{endpoint}"
    headers = HEADERS.copy()
    
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    try:
        if method == "GET":
            response = requests.get(url, headers=headers)
        elif method == "POST":
            response = requests.post(url, headers=headers, json=data)
        elif method == "PUT":
            response = requests.put(url, headers=headers, json=data)
        elif method == "DELETE":
            response = requests.delete(url, headers=headers)
        
        if response.status_code == expected_status:
            return True, response.json() if response.content else {}
        else:
            return False, f"Expected {expected_status}, got {response.status_code}: {response.text}"
    
    except Exception as e:
        return False, f"Request failed: {str(e)}"

def test_root_endpoint():
    """Test the root API endpoint"""
    success, result = make_request("GET", "/")
    if success and result.get("message") == "Temple Management API is running":
        return log_test("Root Endpoint", "PASS", "API is running")
    return log_test("Root Endpoint", "FAIL", str(result))

def test_user_registration():
    """Test user registration for both admin and regular user"""
    # Use unique emails with timestamp to avoid conflicts
    timestamp = str(int(time.time()))
    
    # Register admin user
    admin_data = {
        "name": "Rajesh Kumar",
        "email": f"rajesh.admin.{timestamp}@temple.com",
        "phone": "+91-9876543210",
        "password": "SecureAdmin123!",
        "role": "admin"
    }
    
    success, result = make_request("POST", "/auth/register", admin_data, expected_status=200)
    if success and result.get("email") == admin_data["email"]:
        test_data["admin_user"] = result
        test_data["admin_email"] = admin_data["email"]
        test_data["admin_password"] = admin_data["password"]
        log_test("Admin Registration", "PASS", f"Admin user created: {result['name']}")
    else:
        return log_test("Admin Registration", "FAIL", str(result))
    
    # Register regular user
    user_data = {
        "name": "Priya Sharma",
        "email": f"priya.user.{timestamp}@temple.com",
        "phone": "+91-9876543211",
        "password": "SecureUser123!",
        "role": "user"
    }
    
    success, result = make_request("POST", "/auth/register", user_data, expected_status=200)
    if success and result.get("email") == user_data["email"]:
        test_data["regular_user"] = result
        test_data["user_email"] = user_data["email"]
        test_data["user_password"] = user_data["password"]
        return log_test("User Registration", "PASS", f"Regular user created: {result['name']}")
    return log_test("User Registration", "FAIL", str(result))

def test_user_login():
    """Test user login and JWT token generation"""
    # Login admin
    admin_login = {
        "email": test_data["admin_email"],
        "password": test_data["admin_password"]
    }
    
    success, result = make_request("POST", "/auth/login", admin_login, expected_status=200)
    if success and result.get("access_token") and result.get("user"):
        test_data["admin_token"] = result["access_token"]
        log_test("Admin Login", "PASS", f"Admin token received for {result['user']['name']}")
    else:
        return log_test("Admin Login", "FAIL", str(result))
    
    # Login regular user
    user_login = {
        "email": test_data["user_email"],
        "password": test_data["user_password"]
    }
    
    success, result = make_request("POST", "/auth/login", user_login, expected_status=200)
    if success and result.get("access_token") and result.get("user"):
        test_data["user_token"] = result["access_token"]
        return log_test("User Login", "PASS", f"User token received for {result['user']['name']}")
    return log_test("User Login", "FAIL", str(result))

def test_get_current_user():
    """Test getting current user information"""
    # Test admin user info
    success, result = make_request("GET", "/auth/me", token=test_data["admin_token"])
    if success and result.get("role") == "admin":
        log_test("Admin User Info", "PASS", f"Admin info retrieved: {result['name']}")
    else:
        return log_test("Admin User Info", "FAIL", str(result))
    
    # Test regular user info
    success, result = make_request("GET", "/auth/me", token=test_data["user_token"])
    if success and result.get("role") == "user":
        return log_test("User Info", "PASS", f"User info retrieved: {result['name']}")
    return log_test("User Info", "FAIL", str(result))

def test_temple_management():
    """Test temple CRUD operations"""
    # Create temple (admin only)
    temple_data = {
        "name": "Shri Ganesh Mandir",
        "location": "Mumbai, Maharashtra, India",
        "description": "Ancient temple dedicated to Lord Ganesh, known for its beautiful architecture and peaceful atmosphere.",
        "images": ["https://example.com/temple1.jpg", "https://example.com/temple2.jpg"],
        "timings": {
            "morning": "6:00 AM - 12:00 PM",
            "evening": "4:00 PM - 9:00 PM"
        },
        "contact_phone": "+91-9876543212",
        "contact_email": "info@ganeshmandir.com",
        "facilities": ["Parking", "Wheelchair Access", "Prasadam Counter", "Book Store"]
    }
    
    success, result = make_request("POST", "/temples", temple_data, token=test_data["admin_token"])
    if success and result.get("name") == temple_data["name"]:
        test_data["temple_id"] = result["id"]
        log_test("Temple Creation", "PASS", f"Temple created: {result['name']}")
    else:
        return log_test("Temple Creation", "FAIL", str(result))
    
    # Test user cannot create temple (should fail)
    success, result = make_request("POST", "/temples", temple_data, token=test_data["user_token"], expected_status=403)
    if not success and ("403" in str(result) or "Not enough permissions" in str(result)):
        log_test("Temple Creation Permission", "PASS", "Regular user correctly denied temple creation")
    else:
        log_test("Temple Creation Permission", "FAIL", f"Regular user should not be able to create temples: {result}")
    
    # Get all temples (public access)
    success, result = make_request("GET", "/temples")
    if success and isinstance(result, list) and len(result) > 0:
        log_test("Get All Temples", "PASS", f"Retrieved {len(result)} temples")
    else:
        return log_test("Get All Temples", "FAIL", str(result))
    
    # Get specific temple
    success, result = make_request("GET", f"/temples/{test_data['temple_id']}")
    if success and result.get("id") == test_data["temple_id"]:
        log_test("Get Specific Temple", "PASS", f"Retrieved temple: {result['name']}")
    else:
        return log_test("Get Specific Temple", "FAIL", str(result))
    
    # Update temple (admin only)
    update_data = {
        "description": "Updated: Ancient temple dedicated to Lord Ganesh with modern facilities.",
        "facilities": ["Parking", "Wheelchair Access", "Prasadam Counter", "Book Store", "Audio System"]
    }
    
    success, result = make_request("PUT", f"/temples/{test_data['temple_id']}", update_data, token=test_data["admin_token"])
    if success and "Updated:" in result.get("description", ""):
        return log_test("Temple Update", "PASS", "Temple updated successfully")
    return log_test("Temple Update", "FAIL", str(result))

def test_event_management():
    """Test event CRUD operations"""
    # Create event (admin only)
    event_data = {
        "temple_id": test_data["temple_id"],
        "name": "Ganesh Chaturthi Celebration",
        "description": "Grand celebration of Lord Ganesh's birthday with special prayers, cultural programs, and prasadam distribution.",
        "date": (datetime.now() + timedelta(days=30)).isoformat(),
        "duration_hours": 8,
        "images": ["https://example.com/event1.jpg"],
        "max_attendees": 500,
        "requirements": ["Bring your own water bottle", "Dress modestly", "Remove shoes before entering"]
    }
    
    success, result = make_request("POST", "/events", event_data, token=test_data["admin_token"])
    if success and result.get("name") == event_data["name"]:
        test_data["event_id"] = result["id"]
        log_test("Event Creation", "PASS", f"Event created: {result['name']}")
    else:
        return log_test("Event Creation", "FAIL", str(result))
    
    # Test user cannot create event (should fail)
    success, result = make_request("POST", "/events", event_data, token=test_data["user_token"], expected_status=403)
    if not success and ("403" in str(result) or "Not enough permissions" in str(result)):
        log_test("Event Creation Permission", "PASS", "Regular user correctly denied event creation")
    else:
        log_test("Event Creation Permission", "FAIL", f"Regular user should not be able to create events: {result}")
    
    # Get all events
    success, result = make_request("GET", "/events")
    if success and isinstance(result, list) and len(result) > 0:
        log_test("Get All Events", "PASS", f"Retrieved {len(result)} events")
    else:
        return log_test("Get All Events", "FAIL", str(result))
    
    # Get events by temple
    success, result = make_request("GET", f"/events?temple_id={test_data['temple_id']}")
    if success and isinstance(result, list):
        log_test("Get Events by Temple", "PASS", f"Retrieved {len(result)} events for temple")
    else:
        return log_test("Get Events by Temple", "FAIL", str(result))
    
    # Get specific event
    success, result = make_request("GET", f"/events/{test_data['event_id']}")
    if success and result.get("id") == test_data["event_id"]:
        return log_test("Get Specific Event", "PASS", f"Retrieved event: {result['name']}")
    return log_test("Get Specific Event", "FAIL", str(result))

def test_donation_system():
    """Test donation system"""
    # Create authenticated donation
    donation_data = {
        "temple_id": test_data["temple_id"],
        "amount": 1001.0,
        "currency": "INR",
        "method": "upi",
        "message": "May Lord Ganesh bless everyone with prosperity and happiness",
        "is_anonymous": False
    }
    
    success, result = make_request("POST", "/donations", donation_data, token=test_data["user_token"])
    if success and result.get("amount") == donation_data["amount"]:
        test_data["donation_id"] = result["id"]
        log_test("Authenticated Donation", "PASS", f"Donation created: ₹{result['amount']}")
    else:
        return log_test("Authenticated Donation", "FAIL", str(result))
    
    # Create anonymous donation
    anonymous_donation = {
        "temple_id": test_data["temple_id"],
        "amount": 501.0,
        "currency": "INR",
        "method": "cash",
        "donor_name": "Anonymous Devotee",
        "donor_email": "anonymous@example.com",
        "message": "Blessings to all",
        "is_anonymous": True
    }
    
    success, result = make_request("POST", "/donations", anonymous_donation, token=test_data["user_token"])
    if success and result.get("is_anonymous") == True:
        log_test("Anonymous Donation", "PASS", f"Anonymous donation created: ₹{result['amount']}")
    else:
        return log_test("Anonymous Donation", "FAIL", str(result))
    
    # Get user's own donations
    success, result = make_request("GET", "/donations/my", token=test_data["user_token"])
    if success and isinstance(result, list):
        log_test("Get My Donations", "PASS", f"Retrieved {len(result)} user donations")
    else:
        return log_test("Get My Donations", "FAIL", str(result))
    
    # Admin get all donations
    success, result = make_request("GET", "/donations", token=test_data["admin_token"])
    if success and isinstance(result, list) and len(result) >= 2:
        log_test("Admin Get All Donations", "PASS", f"Admin retrieved {len(result)} donations")
    else:
        return log_test("Admin Get All Donations", "FAIL", str(result))
    
    # Update donation status (admin only)
    update_data = {
        "status": "completed",
        "transaction_id": "TXN123456789"
    }
    
    success, result = make_request("PUT", f"/donations/{test_data['donation_id']}", update_data, token=test_data["admin_token"])
    if success and result.get("status") == "completed":
        return log_test("Donation Status Update", "PASS", "Donation status updated to completed")
    return log_test("Donation Status Update", "FAIL", str(result))

def test_booking_system():
    """Test booking/reservation system"""
    # Create event booking
    booking_data = {
        "event_id": test_data["event_id"],
        "temple_id": test_data["temple_id"],
        "booking_type": "event",
        "date": (datetime.now() + timedelta(days=30)).isoformat(),
        "duration_hours": 8,
        "attendees_count": 4,
        "special_requirements": ["Wheelchair access needed", "Vegetarian prasadam only"],
        "contact_phone": "+91-9876543211",
        "notes": "Family visit for Ganesh Chaturthi celebration"
    }
    
    success, result = make_request("POST", "/bookings", booking_data, token=test_data["user_token"])
    if success and result.get("booking_type") == "event":
        test_data["booking_id"] = result["id"]
        log_test("Event Booking", "PASS", f"Event booking created for {result['attendees_count']} attendees")
    else:
        return log_test("Event Booking", "FAIL", str(result))
    
    # Create temple visit booking
    visit_booking = {
        "temple_id": test_data["temple_id"],
        "booking_type": "visit",
        "date": (datetime.now() + timedelta(days=7)).isoformat(),
        "duration_hours": 2,
        "attendees_count": 2,
        "contact_phone": "+91-9876543211",
        "notes": "Regular temple visit for prayers"
    }
    
    success, result = make_request("POST", "/bookings", visit_booking, token=test_data["user_token"])
    if success and result.get("booking_type") == "visit":
        log_test("Temple Visit Booking", "PASS", f"Temple visit booking created")
    else:
        return log_test("Temple Visit Booking", "FAIL", str(result))
    
    # Get user's own bookings
    success, result = make_request("GET", "/bookings/my", token=test_data["user_token"])
    if success and isinstance(result, list) and len(result) >= 2:
        log_test("Get My Bookings", "PASS", f"Retrieved {len(result)} user bookings")
    else:
        return log_test("Get My Bookings", "FAIL", str(result))
    
    # Admin get all bookings
    success, result = make_request("GET", "/bookings", token=test_data["admin_token"])
    if success and isinstance(result, list):
        log_test("Admin Get All Bookings", "PASS", f"Admin retrieved {len(result)} bookings")
    else:
        return log_test("Admin Get All Bookings", "FAIL", str(result))
    
    # Update booking
    update_data = {
        "attendees_count": 5,
        "notes": "Updated: Family visit for Ganesh Chaturthi celebration - added one more member"
    }
    
    success, result = make_request("PUT", f"/bookings/{test_data['booking_id']}", update_data, token=test_data["user_token"])
    if success and result.get("attendees_count") == 5:
        return log_test("Booking Update", "PASS", "Booking updated successfully")
    return log_test("Booking Update", "FAIL", str(result))

def test_admin_dashboard():
    """Test admin dashboard statistics"""
    success, result = make_request("GET", "/admin/stats", token=test_data["admin_token"])
    if success and all(key in result for key in ["total_temples", "total_events", "total_users", "total_bookings", "total_donations"]):
        stats = f"Temples: {result['total_temples']}, Events: {result['total_events']}, Users: {result['total_users']}, Bookings: {result['total_bookings']}, Donations: {result['total_donations']}"
        log_test("Admin Dashboard Stats", "PASS", stats)
        return True
    return log_test("Admin Dashboard Stats", "FAIL", str(result))

def test_role_based_access():
    """Test role-based access control"""
    # Test user cannot access admin stats
    success, result = make_request("GET", "/admin/stats", token=test_data["user_token"], expected_status=403)
    if not success and ("403" in str(result) or "Not enough permissions" in str(result)):
        log_test("Role-based Access Control", "PASS", "Regular user correctly denied admin access")
        return True
    return log_test("Role-based Access Control", "FAIL", f"Regular user should not access admin endpoints: {result}")

def test_error_handling():
    """Test error handling for invalid requests"""
    # Test invalid temple ID
    success, result = make_request("GET", "/temples/invalid-id", expected_status=404)
    if not success and ("404" in str(result) or "Temple not found" in str(result)):
        log_test("Invalid Temple ID", "PASS", "Correctly returns 404 for invalid temple")
    else:
        return log_test("Invalid Temple ID", "FAIL", f"Should return 404 for invalid temple: {result}")
    
    # Test invalid event ID
    success, result = make_request("GET", "/events/invalid-id", expected_status=404)
    if not success and ("404" in str(result) or "Event not found" in str(result)):
        log_test("Invalid Event ID", "PASS", "Correctly returns 404 for invalid event")
    else:
        return log_test("Invalid Event ID", "FAIL", f"Should return 404 for invalid event: {result}")
    
    # Test unauthorized access
    success, result = make_request("GET", "/auth/me", expected_status=401)
    if not success and ("401" in str(result) or "Not authenticated" in str(result)):
        return log_test("Unauthorized Access", "PASS", "Correctly returns 401 for unauthorized access")
    return log_test("Unauthorized Access", "FAIL", f"Should return 401 for unauthorized access: {result}")

def test_booking_cancellation():
    """Test booking cancellation and capacity management"""
    # Cancel booking
    success, result = make_request("DELETE", f"/bookings/{test_data['booking_id']}", token=test_data["user_token"])
    if success and result.get("message") == "Booking cancelled successfully":
        return log_test("Booking Cancellation", "PASS", "Booking cancelled successfully")
    return log_test("Booking Cancellation", "FAIL", str(result))

def run_all_tests():
    """Run all backend tests"""
    print("🚀 Starting Comprehensive Backend API Testing for Temple Management System")
    print("=" * 80)
    
    test_results = []
    
    # Basic connectivity
    test_results.append(test_root_endpoint())
    
    # Authentication flow
    test_results.append(test_user_registration())
    test_results.append(test_user_login())
    test_results.append(test_get_current_user())
    
    # Temple management
    test_results.append(test_temple_management())
    
    # Event management
    test_results.append(test_event_management())
    
    # Donation system
    test_results.append(test_donation_system())
    
    # Booking system
    test_results.append(test_booking_system())
    
    # Admin dashboard
    test_results.append(test_admin_dashboard())
    
    # Security and access control
    test_results.append(test_role_based_access())
    
    # Error handling
    test_results.append(test_error_handling())
    
    # Booking cancellation
    test_results.append(test_booking_cancellation())
    
    print("\n" + "=" * 80)
    print("📊 TEST SUMMARY")
    print("=" * 80)
    
    passed = sum(test_results)
    total = len(test_results)
    
    print(f"✅ Passed: {passed}/{total}")
    print(f"❌ Failed: {total - passed}/{total}")
    print(f"📈 Success Rate: {(passed/total)*100:.1f}%")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED! Backend is working correctly.")
    else:
        print(f"\n⚠️  {total - passed} tests failed. Please check the issues above.")
    
    return passed == total

if __name__ == "__main__":
    run_all_tests()