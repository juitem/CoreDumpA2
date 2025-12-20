
import os
import subprocess
import glob
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
app.config['SERVER_DEMO_PATH'] = os.path.abspath(os.path.join(os.path.dirname(__file__), '../coredump_demo_plus/build'))
app.config['ANALYZER_SCRIPT'] = os.path.abspath(os.path.join(os.path.dirname(__file__), '../coredump_analyzer/analyze_core.py'))

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/list_server_files')
def list_files():
    """Lists cores and binaries from the server demo path."""
    cores_dir = os.path.join(app.config['SERVER_DEMO_PATH'], 'cores')
    bin_dir = os.path.join(app.config['SERVER_DEMO_PATH'], 'bin')
    
    cores = [os.path.basename(f) for f in glob.glob(os.path.join(cores_dir, 'core_*'))]
    bins = [os.path.basename(f) for f in glob.glob(os.path.join(bin_dir, '*')) if os.path.isfile(f)]
    
    return jsonify({'cores': sorted(cores), 'bins': sorted(bins)})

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
        exec_path = os.path.join(app.config['SERVER_DEMO_PATH'], 'bin', bin_name)
        
    elif mode == 'upload':
        if 'upload_core' not in request.files or 'upload_bin' not in request.files:
            return jsonify({'error': 'Missing file uploads'}), 400
            
        core_file = request.files['upload_core']
        bin_file = request.files['upload_bin']
        
        if core_file.filename == '' or bin_file.filename == '':
            return jsonify({'error': 'No selected file'}), 400
            
        core_filename = secure_filename(core_file.filename)
        bin_filename = secure_filename(bin_file.filename)
        
        core_path = os.path.join(app.config['UPLOAD_FOLDER'], core_filename)
        exec_path = os.path.join(app.config['UPLOAD_FOLDER'], bin_filename)
        
        core_file.save(core_path)
        bin_file.save(exec_path)
        
        # Ensure helper scripts/permissions if needed, but for python script execution simple save is enough.
        # Make binary executable just in case GDB needs it? GDB usually handles it.
        os.chmod(exec_path, 0o755)

    else:
        return jsonify({'error': 'Invalid mode'}), 400

    # Run Analysis
    try:
        # We run the analyzer script. 
        # Note: The analyzer creates reports in its own directory structure.
        # We need to capture the stdout (report summary) or find the generated report file.
        # The analyzer prints report to stdout as well.
        
        cmd = ["python3", app.config['ANALYZER_SCRIPT'], "--core", core_path, "--exec", exec_path]
        
        # Run process
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        output_log = result.stdout + "\n" + result.stderr
        
        # Parse output to find report paths?
        # The analyzer output contains "Report saved to: ..."
        # For simplicity in this demo, we just return the stdout as the 'report'
        # and maybe we can find the log path if we parse stdout.
        
        return jsonify({
            'success': True,
            'report': result.stdout,
            'log': result.stderr, # Stderr might contain logs depending on config
            'full_output': output_log
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
