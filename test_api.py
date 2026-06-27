import requests
import sys

def test_upload(filename):
    session = requests.Session()
    # 1. Login
    login_url = "http://localhost:5000/login"
    session.post("http://localhost:5000/register", data={"username": "test_admin", "password": "YOUR_TEST_PASSWORD"})
    session.post(login_url, data={"username": "test_admin", "password": "YOUR_TEST_PASSWORD"})
    
    # 2. Upload
    upload_url = "http://localhost:5000/api/upload_csv"
    with open(filename, 'rb') as f:
        files = {'file': (filename, f, 'text/csv')}
        res = session.post(upload_url, files=files)
        print(f"Upload {filename} response:", res.status_code, res.text)
        
    # 3. Check Optimization
    print(f"Starting optimization for {filename}...")
    opt_res = session.get("http://localhost:5000/api/optimize?clinics=2")
    print(f"Optimize {filename} status:", opt_res.status_code)

print("Testing 10...")
test_upload("test_10.csv")
print("Testing 100...")
test_upload("test_100.csv")
print("Testing 500...")
test_upload("test_500.csv")
print("Done.")
