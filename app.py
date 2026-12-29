import os
import pickle

from flask import Flask, request, jsonify
from flask_cors import CORS

from link_checks import find_signs, parse_link, split_link, verdict

app = Flask(__name__)
CORS(app)  # Enable CORS for Chrome extension

# Made by training/train.py
with open(os.path.join(app.root_path, "model.pkl"), "rb") as file:
    model = pickle.load(file)


def read_link():
    data = request.get_json(silent=True)
    text = data.get("url") if isinstance(data, dict) else None
    return parse_link(text if isinstance(text, str) else "")


@app.errorhandler(ValueError)
def bad_link(error):
    return jsonify({"error": str(error)}), 400


@app.route("/", methods=["GET"])
def page():
    return app.send_static_file("index.html")


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"message": "Flask API is running!"})


@app.route("/check", methods=["POST"])
def check():
    """Used by the web page: the model's result plus the reasons a person can read."""
    link = read_link()
    flagged = bool(model.scores([link])[0] >= 0.5)
    signs = find_signs(link)
    return jsonify({
        "parts": split_link(link),
        "signs": signs,
        "model_flagged": flagged,
        "verdict": verdict(signs, flagged),
    })


@app.route("/predict", methods=["POST"])
def predict():
    """Used by the Chrome extension."""
    link = read_link()
    score = float(model.scores([link])[0])
    return jsonify({
        "url": link,
        "is_phishing": score >= 0.5,
        "phishing_probability": round(score * 100, 2),
        "safe_probability": round((1 - score) * 100, 2),
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
