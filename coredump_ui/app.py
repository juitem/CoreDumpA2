
import os
import subprocess
import glob
import uuid
import threading
import queue
import json
from flask import Flask, render_template, request, jsonify, Response, stream_with_context
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
app.config['SERVER_DEMO_PATH'] = os.path.abspath(os.path.join(os.path.dirname(__file__), '../coredump_demo_plus/build'))
app.config['ANALYZER_SCRIPT'] = os.path.abspath(os.path.join(os.path.dirname(__file__), '../coredump_analyzer/analyze_core.py'))

app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
app.config['SERVER_DEMO_PATH'] = os.path.abspath(os.path.join(os.path.dirname(__file__), '../coredump_demo_plus/build'))
app.config['ANALYZER_SCRIPT'] = os.path.abspath(os.path.join(os.path.dirname(__file__), '../coredump_analyzer/analyze_core.py'))

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Global job store (in-memory for demo purposes)
# Structure: job_id -> {'status': 'running'|'done'|'error', 'core_path': ..., 'exec_path': ..., 'report_path': ...}
jobs = {}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/list_server_files')
def list_files():
    """Lists cores and binaries from the server demo path."""
    cores_dir = os.path.join(app.config['SERVER_DEMO_PATH'], 'cores')
    tizen_dir = os.path.join(app.config['SERVER_DEMO_PATH'], 'tizen_samples')
    bin_dir = os.path.join(app.config['SERVER_DEMO_PATH'], 'bin')
    
    cores = [os.path.basename(f) for f in glob.glob(os.path.join(cores_dir, 'core_*'))]
    tizen_samples = [os.path.basename(f) for f in glob.glob(os.path.join(tizen_dir, '*.tar.gz'))]
    
    # Merge regular cores and Tizen samples
    all_cores = sorted(cores + tizen_samples)
    
    bins = [os.path.basename(f) for f in glob.glob(os.path.join(bin_dir, '*')) if os.path.isfile(f)]
    
    return jsonify({'cores': all_cores, 'bins': sorted(bins)})

@app.route('/analyze', methods=['POST'])
def analyze():
    mode = request.form.get('mode')
    core_path = ""
    exec_path = ""
    
    if mode == 'server':
        core_name = request.form.get('server_core')
        bin_name = request.form.get('server_bin')
        
        if not core_name or not bin_name:
            return jsonify({'error': 'Missing server file selection'}), 400
            
        core_path = os.path.join(app.config['SERVER_DEMO_PATH'], 'cores', core_name)
        if not os.path.exists(core_path):
             # Try Tizen samples directory
             tizen_path = os.path.join(app.config['SERVER_DEMO_PATH'], 'tizen_samples', core_name)
             if os.path.exists(tizen_path):
                 core_path = tizen_path
        
        # Binary selection logic needs similar fix or just use as is (Tizen doesn't need bin usually)
        # But if user selected a binary, we use it. If not selected (likely for Tizen), we need dummy.
        if not bin_name:
             if core_name.endswith('.tar.gz'):
                  bin_name = "dummy_exec_for_tizen"
                  exec_path = os.path.join(app.config['UPLOAD_FOLDER'], bin_name)
                  with open(exec_path, 'w') as f:
                       f.write("dummy")
             else:
                  return jsonify({'error': 'Binary selection required for ELF'}), 400
        else:
             exec_path = os.path.join(app.config['SERVER_DEMO_PATH'], 'bin', bin_name)
        
    elif mode == 'upload':
        if 'upload_core' not in request.files or 'upload_bin' not in request.files:
            return jsonify({'error': 'Missing file uploads'}), 400
            
        core_file = request.files['upload_core']
        bin_file = request.files['upload_bin']
        
        if core_file.filename == '':
            return jsonify({'error': 'No selected file'}), 400
            
        core_filename = secure_filename(core_file.filename)
        bin_filename = secure_filename(bin_file.filename)
        
        # Tizen Bundle Special Case: Binary is optional
        if core_filename.endswith('.tar.gz') and bin_filename == '':
             bin_filename = "dummy_exec_for_tizen"
             # Create a dummy file for the script to reference
             exec_path = os.path.join(app.config['UPLOAD_FOLDER'], bin_filename)
             with open(exec_path, 'w') as f:
                 f.write("dummy")
        elif bin_filename == '':
             return jsonify({'error': 'Binary file is required for ELF core dumps'}), 400
        else:
             exec_path = os.path.join(app.config['UPLOAD_FOLDER'], bin_filename)
             bin_file.save(exec_path)

        core_path = os.path.join(app.config['UPLOAD_FOLDER'], core_filename)
        core_file.save(core_path)
        
        # Ensure helper scripts/permissions if needed, but for python script execution simple save is enough.
        # Make binary executable just in case GDB needs it? GDB usually handles it.
        os.chmod(exec_path, 0o755)

    else:
        return jsonify({'error': 'Invalid mode'}), 400

    # Create Job ID
    job_id = str(uuid.uuid4())
    jobs[job_id] = {
        'status': 'running',
        'core_path': core_path,
        'exec_path': exec_path,
        'report_path': None
    }
    
    return jsonify({'success': True, 'job_id': job_id})

import sys



@app.route('/api/stream/<job_id>')
def stream_log(job_id):
    def generate():
        job = jobs.get(job_id)
        if not job:
            yield "event: error\ndata: Job not found\n\n"
            return

        # Use sys.executable to ensure we use the same python interpreter (e.g. venv)
        cmd = [sys.executable, "-u", app.config['ANALYZER_SCRIPT'], "--core", job['core_path'], "--exec", job['exec_path']]
        
        print(f"[DEBUG] Executing command: {cmd}")

        # Merge stdout/stderr to capture everything
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        
        for line in proc.stdout:
            # Check for report path line
            try:
                line_content = line.strip()
                # print(f"[DEBUG] Line: {line_content}") # verbose
                if "Report saved to:" in line_content:
                    path = line_content.split("Report saved to:")[1].strip()
                    print(f"[DEBUG] Captured Report Path: {path}")
                    job['report_path'] = path
                if "JSON Report saved to:" in line_content:
                    json_path = line_content.split("JSON Report saved to:")[1].strip()
                    print(f"[DEBUG] Captured JSON Path: {json_path}")
                    job['json_report_path'] = json_path
            except Exception as e:
                print(f"[DEBUG] Error parsing line: {e}")
                pass
            
            yield f"data: {line}\n\n"
        
        proc.wait()
        job['status'] = 'done'
        yield "event: done\ndata: Analysis Complete\n\n"

    return Response(stream_with_context(generate()), mimetype='text/event-stream')

@app.route('/api/report/<job_id>')
def get_report(job_id):
    job = jobs.get(job_id)
    if not job:
        return jsonify({'error': 'Job not found'}), 404
        
    if not job.get('report_path') or not os.path.exists(job['report_path']):
        # Fallback: maybe analysis failed or didn't generate report
        return jsonify({'error': 'Report not found (Analysis might have failed)'}), 404
        
    try:
        response_data = {}
        
        # Read Text Report
        if job.get('report_path') and os.path.exists(job['report_path']):
            with open(job['report_path'], 'r') as f:
                response_data['report'] = f.read()
        
        # Read JSON Report
        if job.get('json_report_path') and os.path.exists(job['json_report_path']):
            with open(job['json_report_path'], 'r') as f:
                response_data['json_report'] = json.load(f)
                
        return jsonify(response_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/source')
def get_source():
    file_path = request.args.get('file')
    line_num = request.args.get('line')
    search_path = request.args.get('search_path')
    
    if not file_path or not line_num:
        return jsonify({'error': 'Missing file or line'}), 400
        
    try:
        line_num = int(line_num)
    except:
        return jsonify({'error': 'Invalid line number'}), 400

    # Security: Prevent traversing outside project
    # We assume source files are in coredump_demo_plus or user workspace
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    
    # Try to resolve relative path
    # Files in JSON report: "src/demo_deadlock.c" -> project_root/coredump_demo_plus/src/demo_deadlock.c
    # But it might differ. We check a few locations.
    possible_paths = [
        os.path.join(project_root, file_path),
        os.path.join(project_root, 'coredump_demo_plus', file_path),
        os.path.abspath(file_path) # Absolute path case (if file_path is abs)
    ]
    
    # Add custom search path if provided
    if search_path and os.path.isdir(search_path):
         possible_paths.insert(0, os.path.join(search_path, file_path))
         possible_paths.insert(1, os.path.join(search_path, os.path.basename(file_path)))
    
    resolved_path = None
    for p in possible_paths:
        # Check existence
        if os.path.exists(p) and os.path.isfile(p):
            # Relaxed security for local tool usage: allow reading any file if it exists and user asks for it
            # But normally we'd restrict to project_root.
            # Given the request "do I need to input source location", we should allow arbitrary local read if explicitly requested.
            resolved_path = p
            break
            
    if not resolved_path:
         return jsonify({'error': f'Source file not found. Checked: {[p for p in possible_paths if not os.path.exists(p)]}'}), 404

    try:
        with open(resolved_path, 'r') as f:
            lines = f.readlines()
            
        start = max(0, line_num - 5)
        end = min(len(lines), line_num + 5)
        
        snippet = []
        for i in range(start, end):
            snippet.append({
                'line': i + 1,
                'content': lines[i].rstrip(),
                'highlight': (i + 1 == line_num)
            })
            
        return jsonify({'file': file_path, 'snippet': snippet})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
