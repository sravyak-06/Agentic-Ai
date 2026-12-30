import os

from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

from rag import (
    read_document,
    read_website,
    add_text,
    answer_question
)

load_dotenv()

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


# ================= HOME =================

@app.route("/")
def home():
    return render_template("index.html")


# ================= UPLOAD DOCUMENT =================

@app.route("/upload", methods=["POST"])
def upload():

    file = request.files.get("file")

    if file is None:
        return jsonify({
            "error": "Please select a file."
        }), 400

    if file.filename == "":
        return jsonify({
            "error": "Please select a file."
        }), 400

    allowed = ["pdf", "docx", "txt"]

    extension = file.filename.rsplit(".", 1)[-1].lower()

    if extension not in allowed:
        return jsonify({
            "error": "Only PDF, DOCX and TXT files are allowed."
        }), 400

    filepath = os.path.join(
        UPLOAD_FOLDER,
        file.filename
    )

    file.save(filepath)

    try:

        text = read_document(filepath)

        if not text.strip():
            return jsonify({
                "error": "Could not extract text from the document."
            }), 400

        chunks = add_text(
            text,
            file.filename
        )

        return jsonify({
            "message":
            f"{file.filename} uploaded successfully. "
            f"{chunks} chunks added."
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# ================= WEBSITE =================

@app.route("/website", methods=["POST"])
def website():

    data = request.get_json()

    url = data.get("url", "").strip()

    if not url:
        return jsonify({
            "error": "Please enter a website URL."
        }), 400

    try:

        text = read_website(url)

        if not text.strip():
            return jsonify({
                "error": "Could not extract text from website."
            }), 400

        chunks = add_text(
            text,
            url
        )

        return jsonify({
            "message":
            f"Website added successfully. "
            f"{chunks} chunks added."
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# ================= ASK QUESTION =================

@app.route("/ask", methods=["POST"])
def ask():

    data = request.get_json()

    question = data.get("question", "").strip()

    if not question:
        return jsonify({
            "error": "Please enter a question."
        }), 400

    try:

        answer = answer_question(question)

        return jsonify({
            "answer": answer
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# ================= RUN =================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )