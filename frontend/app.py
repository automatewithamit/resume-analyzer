from flask import Flask, render_template, request, redirect, url_for, session
import requests
import json
import traceback

app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = "amit-secret-key"   # needed to store data temporarily

API_URL = "http://localhost:8000/analyze"


@app.route("/", methods=["GET"])
def home():
    print("\n[FLASK] ⚡ Rendering index.html")
    return render_template("index.html")


@app.route("/", methods=["POST"])
def analyze():
    print("\n🚀 [FLASK] Received POST request on /")

    # -------------------------------------------------
    # 1. Extract uploaded resume
    # -------------------------------------------------
    try:
        resume = request.files["resume"]
        print(f"[FLASK] Resume uploaded: {resume.filename}, type={resume.mimetype}")
    except Exception as e:
        print("❌ [FLASK] No resume file received!")
        print(traceback.format_exc())
        return redirect(url_for("home"))

    # -------------------------------------------------
    # 2. Extract optional JD
    # -------------------------------------------------
    jd = request.files.get("jd")
    if jd:
        print(f"[FLASK] JD uploaded: {jd.filename}, type={jd.mimetype}")
    else:
        print("[FLASK] No JD uploaded")

    # -------------------------------------------------
    # 3. Build files payload for backend
    # -------------------------------------------------
    files = {
        "resume": (resume.filename, resume.stream, resume.mimetype)
    }

    if jd:
        files["jd"] = (jd.filename, jd.stream, jd.mimetype)

    print("[FLASK] Sending files to backend...")
    print(f"[FLASK] Backend URL → {API_URL}")

    # -------------------------------------------------
    # 4. Send request to backend API
    # -------------------------------------------------
    try:
        resp = requests.post(API_URL, files=files)
        print(f"[FLASK] Backend responded with status → {resp.status_code}")
    except Exception as e:
        print("❌ [FLASK] ERROR sending request to backend")
        print(traceback.format_exc())
        session["analysis"] = {"error": "Backend unreachable"}
        return redirect(url_for("results"))

    # -------------------------------------------------
    # 5. Print raw response text BEFORE JSON parsing
    # -------------------------------------------------
    print("\n📝 [FLASK] Backend RAW response:")
    print("=====================================")
    print(resp.text)
    print("=====================================")

    # -------------------------------------------------
    # 6. Parse JSON response safely
    # -------------------------------------------------
    try:
        data = resp.json()
        print("\n✅ [FLASK] Parsed backend JSON:")
        print(json.dumps(data, indent=4))
    except Exception as e:
        print("❌ [FLASK] JSON decode failed!")
        print(traceback.format_exc())
        data = {"error": "Invalid JSON returned by backend"}

    # -------------------------------------------------
    # 7. Store in session and redirect
    # -------------------------------------------------
    print("[FLASK] Storing analysis in session and redirecting to /results")
    session["analysis"] = data
    return redirect(url_for("results"))


@app.route("/results")
def results():
    print("\n[FLASK] ⚡ Loading results page")
    data = session.get("analysis", None)
    print("[FLASK] Data retrieved from session:")
    print(json.dumps(data, indent=4) if data else "❌ No data found")

    return render_template("results.html", data=data)


if __name__ == "__main__":
    print("\n🔥 Starting FLASK frontend on port 5000 ...")
    print("➡ Visit: http://127.0.0.1:5000/")
    app.run(port=5000, debug=True)
