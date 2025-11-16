import requests
import sys
import json
from datetime import datetime

class InterviewAppAPITester:
    def __init__(self, base_url="https://devhub-33.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
        
        result = {
            "test": name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
        self.test_results.append(result)
        
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {name}: {details}")

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if self.token:
            test_headers['Authorization'] = f'Bearer {self.token}'
        
        if headers:
            test_headers.update(headers)

        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers, timeout=30)
            elif method == 'POST':
                if 'form' in str(type(data)):
                    response = requests.post(url, data=data, headers={'Authorization': test_headers.get('Authorization', '')}, timeout=30)
                else:
                    response = requests.post(url, json=data, headers=test_headers, timeout=30)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers, timeout=30)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers, timeout=30)

            success = response.status_code == expected_status
            
            if success:
                try:
                    response_data = response.json()
                    self.log_test(name, True, f"Status: {response.status_code}")
                    return True, response_data
                except:
                    self.log_test(name, True, f"Status: {response.status_code} (No JSON response)")
                    return True, {}
            else:
                try:
                    error_detail = response.json().get('detail', 'Unknown error')
                except:
                    error_detail = response.text[:100]
                self.log_test(name, False, f"Expected {expected_status}, got {response.status_code}: {error_detail}")
                return False, {}

        except Exception as e:
            self.log_test(name, False, f"Exception: {str(e)}")
            return False, {}

    def test_user_registration(self):
        """Test user registration"""
        test_user = f"testuser_{datetime.now().strftime('%H%M%S')}"
        test_email = f"{test_user}@test.com"
        
        success, response = self.run_test(
            "User Registration",
            "POST",
            "register",
            200,
            data={
                "username": test_user,
                "email": test_email,
                "password": "TestPass123!"
            }
        )
        
        if success and 'id' in response:
            self.user_id = response['id']
            return test_user
        return None

    def test_user_login(self, username):
        """Test user login"""
        if not username:
            self.log_test("User Login", False, "No username provided from registration")
            return False
            
        # Use requests directly for form data
        url = f"{self.api_url}/token"
        form_data = {
            'username': username,
            'password': 'TestPass123!'
        }
        
        print(f"\n🔍 Testing User Login...")
        print(f"   URL: {url}")
        
        try:
            response = requests.post(url, data=form_data, timeout=30)
            success = response.status_code == 200
            
            if success:
                response_data = response.json()
                self.log_test("User Login", True, f"Status: {response.status_code}")
                if 'access_token' in response_data:
                    self.token = response_data['access_token']
                    return True
            else:
                try:
                    error_detail = response.json().get('detail', 'Unknown error')
                except:
                    error_detail = response.text[:100]
                self.log_test("User Login", False, f"Expected 200, got {response.status_code}: {error_detail}")
                
        except Exception as e:
            self.log_test("User Login", False, f"Exception: {str(e)}")
            
        return False

    def test_get_current_user(self):
        """Test getting current user info"""
        success, response = self.run_test(
            "Get Current User",
            "GET",
            "me",
            200
        )
        return success

    def test_create_task(self):
        """Test task creation"""
        success, response = self.run_test(
            "Create Task",
            "POST",
            "tasks",
            200,
            data={
                "title": "Test Task",
                "description": "This is a test task",
                "done": False,
                "important": True
            }
        )
        
        if success and 'id' in response:
            return response['id']
        return None

    def test_get_tasks(self):
        """Test getting all tasks"""
        success, response = self.run_test(
            "Get Tasks",
            "GET",
            "tasks",
            200
        )
        return success, response if success else []

    def test_update_task(self, task_id):
        """Test task update"""
        if not task_id:
            self.log_test("Update Task", False, "No task ID provided")
            return False
            
        success, response = self.run_test(
            "Update Task",
            "PUT",
            f"tasks/{task_id}",
            200,
            data={"done": True, "important": False}
        )
        return success

    def test_delete_task(self, task_id):
        """Test task deletion"""
        if not task_id:
            self.log_test("Delete Task", False, "No task ID provided")
            return False
            
        success, response = self.run_test(
            "Delete Task",
            "DELETE",
            f"tasks/{task_id}",
            200
        )
        return success

    def test_start_interview_session(self):
        """Test starting interview session"""
        success, response = self.run_test(
            "Start Interview Session",
            "POST",
            "sessions/start",
            200,
            data={}
        )
        
        if success and 'session_id' in response:
            return response['session_id']
        return None

    def test_get_active_session(self):
        """Test getting active session"""
        success, response = self.run_test(
            "Get Active Session",
            "GET",
            "sessions/active",
            200
        )
        return success, response

    def test_submit_answer(self, session_id):
        """Test submitting answer to interview"""
        if not session_id:
            self.log_test("Submit Answer", False, "No session ID provided")
            return False
            
        success, response = self.run_test(
            "Submit Answer",
            "POST",
            "sessions/answer",
            200,
            data={"answer": "I have 5 years of experience in software development, primarily working with Python and JavaScript."}
        )
        return success

    def run_all_tests(self):
        """Run complete test suite"""
        print("🚀 Starting Interview App API Tests")
        print(f"📍 Testing against: {self.base_url}")
        print("=" * 60)

        # Test user registration and login flow
        username = self.test_user_registration()
        if not username:
            print("\n❌ Registration failed - stopping tests")
            return self.generate_report()

        if not self.test_user_login(username):
            print("\n❌ Login failed - stopping tests")
            return self.generate_report()

        # Test authenticated endpoints
        self.test_get_current_user()

        # Test task management
        task_id = self.test_create_task()
        self.test_get_tasks()
        
        if task_id:
            self.test_update_task(task_id)
            # Don't delete immediately, keep for dashboard stats
            
        # Test interview functionality
        session_id = self.test_start_interview_session()
        self.test_get_active_session()
        
        if session_id:
            # Wait a moment for AI processing
            import time
            time.sleep(2)
            self.test_submit_answer(session_id)

        # Clean up - delete the task
        if task_id:
            self.test_delete_task(task_id)

        return self.generate_report()

    def generate_report(self):
        """Generate test report"""
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        print(f"Tests Run: {self.tests_run}")
        print(f"Tests Passed: {self.tests_passed}")
        print(f"Success Rate: {success_rate:.1f}%")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
        else:
            print(f"⚠️  {self.tests_run - self.tests_passed} test(s) failed")
            
        # Show failed tests
        failed_tests = [t for t in self.test_results if not t['success']]
        if failed_tests:
            print("\n❌ Failed Tests:")
            for test in failed_tests:
                print(f"   - {test['test']}: {test['details']}")
        
        return {
            "total_tests": self.tests_run,
            "passed_tests": self.tests_passed,
            "success_rate": success_rate,
            "failed_tests": failed_tests,
            "all_results": self.test_results
        }

def main():
    tester = InterviewAppAPITester()
    results = tester.run_all_tests()
    
    # Return appropriate exit code
    return 0 if results["passed_tests"] == results["total_tests"] else 1

if __name__ == "__main__":
    sys.exit(main())