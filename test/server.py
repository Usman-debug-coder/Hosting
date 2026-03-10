import os
import sys
import threading
import queue
from flask import Flask, request, jsonify, Response
from flask_cors import CORS
import psycopg2
import json

# Add parent directory to sys.path to import live_demo
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
try:
    from live_demo import run_live_demo
except ImportError as e:
    print(f"Failed to import live_demo: {e}")
    run_live_demo = None

app = Flask(__name__)
# Enable CORS so the separate HTML file can fetch from this server
CORS(app)

recording_event = threading.Event()
gloss_queue = queue.Queue()

def live_demo_thread_func():
    if run_live_demo is None:
        print("Live demo not available.")
        return
        
    def gloss_callback(word):
        gloss_queue.put(word)
    
    try:
        run_live_demo(
            whisper_model_name="base",
            lstm_model_path=os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "model", "language_model_best.h5")),
            tokenizer_path=None,
            sequence_len=None,
            sample_rate=16000,
            chunk_seconds=3.0,
            language="en",
            mic_device=None,
            preferred_context_tokens=3,
            recording_event=recording_event,
            gloss_callback=gloss_callback
        )
    except Exception as e:
        print(f"Error in live_demo thread: {e}")

# Primary Database (neondb)
DB1_HOST = 'ep-lingering-grass-ad60ie3x-pooler.c-2.us-east-1.aws.neon.tech'
DB1_NAME = 'neondb'
DB1_USER = 'neondb_owner'
DB1_PASS = 'npg_uPKH64igIFDz'

# Secondary / Fallback Database (neontwo)
DB2_HOST = 'ep-wandering-rain-adspphp5-pooler.c-2.us-east-1.aws.neon.tech'
DB2_NAME = 'neontwo'
DB2_USER = 'neondb_owner'
DB2_PASS = 'npg_paTPnO7mbz2D'

def get_db_connection(host, dbname, user, password):
    return psycopg2.connect(
        host=host,
        database=dbname,
        user=user,
        password=password,
        sslmode='require'
    )

def query_animation(cur, word):
    """Search the Animations table for a gloss_word. Returns the animation data or None."""
    cur.execute(
        'SELECT animation FROM "Animations" WHERE LOWER(gloss_word) = %s LIMIT 1',
        (word,)
    )
    row = cur.fetchone()
    if not row:
        return None
    anim_data = row[0]
    if isinstance(anim_data, str):
        try:
            anim_data = json.loads(anim_data)
        except Exception as e:
            print(f"Error parsing JSON for word '{word}': {e}")
            return None
    return anim_data

@app.route('/api/start_mic', methods=['POST'])
def start_mic():
    # Make sure UI resets old queue
    while not gloss_queue.empty():
        try:
            gloss_queue.get_nowait()
        except queue.Empty:
            pass
    recording_event.set()
    return jsonify({"status": "started"})

@app.route('/api/stop_mic', methods=['POST'])
def stop_mic():
    recording_event.clear()
    return jsonify({"status": "stopped"})

@app.route('/api/stream_gloss')
def stream_gloss():
    def generate():
        while True:
            word = gloss_queue.get()
            yield f"data: {word}\n\n"
    return Response(generate(), mimetype="text/event-stream")

@app.route('/api/sequence', methods=['POST'])
def get_sequence():
    """
    Expects a JSON payload: {"words": "hello welcome inherited"}
    Returns an ordered list of animation JSON objects.
    Searches neondb first, falls back to neontwo if not found.
    """
    data = request.json
    if not data or 'words' not in data:
        return jsonify({"error": "Missing 'words' in request payload"}), 400

    phrase = data['words'].strip()
    if not phrase:
        return jsonify({"sequence": []})

    words = [w.strip().lower() for w in phrase.split()]
    animations_sequence = []

    try:
        conn1 = get_db_connection(DB1_HOST, DB1_NAME, DB1_USER, DB1_PASS)
        cur1 = conn1.cursor()

        # Open second DB connection lazily only when needed
        conn2 = None
        cur2 = None

        for word in words:
            # Step 1: Search primary database (neondb)
            anim_data = query_animation(cur1, word)

            if anim_data is None:
                # Step 2: Fallback — search secondary database (neontwo)
                print(f"'{word}' not found in neondb. Searching neontwo...")
                if conn2 is None:
                    conn2 = get_db_connection(DB2_HOST, DB2_NAME, DB2_USER, DB2_PASS)
                    cur2 = conn2.cursor()
                anim_data = query_animation(cur2, word)

            if anim_data is not None:
                animations_sequence.append(anim_data)
            else:
                print(f"'{word}' not found in either database. Skipping.")

        cur1.close()
        conn1.close()
        if conn2:
            cur2.close()
            conn2.close()

        return jsonify({
            "sequence": animations_sequence,
            "found_count": len(animations_sequence),
            "requested_count": len(words)
        })

    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"error": "Internal server error connecting to database"}), 500

if __name__ == '__main__':
    t = threading.Thread(target=live_demo_thread_func, daemon=True)
    t.start()
    
    # Run the Flask server on port 5000
    print("Starting NeonDB Animation Server on http://localhost:5000")
    # debug=False is important so that the Werkzeug reloader doesn't spawn two background mic threads
    app.run(host='0.0.0.0', port=5000, debug=False)
