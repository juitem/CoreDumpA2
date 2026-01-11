import os
import tarfile
import random

BASE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "tizen_samples")
SAMPLE_DIR = os.path.join(BASE_DIR, "tizen_coredump_sample")

def create_dummy_file(path, size=1024):
    with open(path, "wb") as f:
        f.write(os.urandom(size))

def create_text_file(path, content):
    with open(path, "w") as f:
        f.write(content)

def main():
    if not os.path.exists(SAMPLE_DIR):
        os.makedirs(SAMPLE_DIR)

    # 1. Create dummy `core` file
    create_dummy_file(os.path.join(SAMPLE_DIR, "core"), size=2 * 1024 * 1024) # 2MB

    # 2. Create `proc_maps`
    proc_maps_content = """00400000-00401000 r-xp 00000000 08:01 123456 /usr/bin/app
00600000-00601000 r--p 00001000 08:01 123456 /usr/bin/app
00601000-00602000 rw-p 00002000 08:01 123456 /usr/bin/app
7f1234560000-7f1234561000 r-xp 00000000 08:01 654321 /lib64/libc.so.6
"""
    create_text_file(os.path.join(SAMPLE_DIR, "proc_maps"), proc_maps_content)

    # 3. Create `coredump_info`
    coredump_info = """PID: 1234
Signal: 11
Executable: /usr/bin/app
Timestamp: 1678888888
"""
    create_text_file(os.path.join(SAMPLE_DIR, "coredump_info"), coredump_info)

    # 4. Create logs
    logs_dir = os.path.join(SAMPLE_DIR, "logs")
    if not os.path.exists(logs_dir):
        os.makedirs(logs_dir)
    
    create_text_file(os.path.join(logs_dir, "syslog"), "Oct 10 10:00:00 localhost app[1234]: main loop started\\nOct 10 10:00:01 localhost app[1234]: crash imminent\\n")
    create_text_file(os.path.join(logs_dir, "dlog_main"), "D/MY_TAG ( 1234): Application started\\nE/MY_TAG ( 1234): Null pointer exception\\n")

    # 5. Compress
    output_tar = os.path.join(BASE_DIR, "tizen_coredump_sample.tar.gz")
    with tarfile.open(output_tar, "w:gz") as tar:
        tar.add(SAMPLE_DIR, arcname=os.path.basename(SAMPLE_DIR))
    
    print(f"Created {output_tar}")

if __name__ == "__main__":
    main()
