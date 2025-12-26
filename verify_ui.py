import requests
import time
import sys
import json


BASE_URL = "http://127.0.0.1:8000"


def wait_for_server():
    print("[*] Waiting for server to come online...")
    for _ in range(10):
        try:
            r = requests.get(BASE_URL)
            if r.status_code == 200:
                print("[+] Server is online!")
                return True
        except requests.exceptions.ConnectionError:
            pass
        time.sleep(1)
    return False

def run_verification():
    if not wait_for_server():
        print("[!] Server failed to start.")
        sys.exit(1)

    # 1. List Files
    print("[*] Listing files...")
    r = requests.get(f"{BASE_URL}/api/list_server_files")
    if r.status_code != 200:
        print(f"[!] Listing failed: {r.text}")
        sys.exit(1)
    
    data = r.json()
    cores = data.get('cores', [])
    bins = data.get('bins', [])
    print(f"    Cores: {cores}")
    print(f"    Bins: {bins}")
    
    if not cores or not bins:
        print("[!] No cores or binaries found. Did you run run_demo_cli.sh?")
        # Even if not found, we can't proceed with analysis
        sys.exit(1)
        
    core_name = cores[0]
    # Try to match binary to core (simple heuristic: core_X looks for X)
    # core_demo_doublefree.dump -> demo_doublefree
    bin_name = bins[0]
    for b in bins:
        if b in core_name:
            bin_name = b
            break
            
    print(f"[*] Selecting Core: {core_name}, Bin: {bin_name}")
    
    # 2. Start Analysis
    payload = {
        'mode': 'server',
        'server_core': core_name,
        'server_bin': bin_name
    }
    r = requests.post(f"{BASE_URL}/analyze", data=payload)
    if r.status_code != 200:
        print(f"[!] Analysis start failed: {r.text}")
        sys.exit(1)
        
    job_id = r.json().get('job_id')
    print(f"[+] Job started. ID: {job_id}")
    
    # 3. Stream Logs / Wait for completion
    print("[*] Streaming logs...")
    with requests.get(f"{BASE_URL}/api/stream/{job_id}", stream=True) as s:
        for line in s.iter_lines():
            if line:
                decoded = line.decode('utf-8')
                if decoded.startswith("data:"):
                    print(f"    LOG: {decoded[6:]}")
                if "Analysis Complete" in decoded:
                    break
                    
    # 4. Get Report
    print("[*] Fetching report...")
    r = requests.get(f"{BASE_URL}/api/report/{job_id}")
    if r.status_code != 200:
        print(f"[!] Fetch report failed: {r.text}")
        sys.exit(1)
        
    report = r.json()
    findings = report.get('json_report', {}).get('findings', [])
    print(f"[+] Report received. {len(findings)} findings.")
    print("    First finding: " + str(findings[0] if findings else "None"))
    
    if len(findings) > 0:
        print("[PASS] Verification Successful.")
    else:
        print("[FAIL] No findings in report.")
        sys.exit(1)

if __name__ == "__main__":
    run_verification()
