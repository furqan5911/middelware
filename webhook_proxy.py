"""
Simple webhook proxy server for Stripe webhooks
Receives webhooks from Stripe and forwards them to RunPod with authentication
Deploy this on a public server (Heroku, Railway, Vercel, etc.)
"""
import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

# Configuration
RUNPOD_ENDPOINT = os.getenv("RUNPOD_ENDPOINT", "https://phyj97aw7n01t8.api.runpod.ai")
RUNPOD_API_KEY = os.getenv("RUNPOD_API_KEY", "rpa_AGWNCFDP99I8SS1TVONZMBV71JFI2Q7JC0SBCOSVijtm6a")

@app.route("/stripe-webhook", methods=["POST"])
def stripe_webhook():
    """Receive Stripe webhook and forward to RunPod"""
    try:
        # Get raw webhook data and signature
        payload = request.get_data()
        stripe_signature = request.headers.get("stripe-signature")
        
        # Forward to RunPod with authentication
        response = requests.post(
            f"{RUNPOD_ENDPOINT}/payments/webhook",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "stripe-signature": stripe_signature,
                "Authorization": f"Bearer {RUNPOD_API_KEY}"
            },
            timeout=60  # Increased timeout for cold starts
        )
        
        # Return RunPod's response
        try:
            return jsonify(response.json()), response.status_code
        except:
            # If response is not JSON, return text
            return response.text, response.status_code
        
    except requests.exceptions.Timeout as e:
        print(f"Timeout forwarding webhook: {e}")
        return jsonify({"error": "RunPod endpoint timeout (cold start?)", "details": str(e)}), 504
    except requests.exceptions.RequestException as e:
        print(f"Request error forwarding webhook: {e}")
        return jsonify({"error": "Failed to forward webhook", "details": str(e)}), 500
    except Exception as e:
        print(f"Unexpected error forwarding webhook: {e}")
        return jsonify({"error": "Failed to forward webhook", "details": str(e)}), 500

@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint"""
    return jsonify({"status": "ok"}), 200

@app.route("/config-check", methods=["GET"])
def config_check():
    """Check if environment variables are configured"""
    return jsonify({
        "runpod_endpoint": RUNPOD_ENDPOINT,
        "runpod_api_key_set": bool(RUNPOD_API_KEY and len(RUNPOD_API_KEY) > 10)
    }), 200

@app.route("/test-runpod", methods=["GET"])
def test_runpod():
    """Test if we can reach RunPod endpoint"""
    try:
        response = requests.get(
            f"{RUNPOD_ENDPOINT}/ping",
            headers={"Authorization": f"Bearer {RUNPOD_API_KEY}"},
            timeout=30
        )
        return jsonify({
            "success": True,
            "status_code": response.status_code,
            "response": response.text[:200]
        }), 200
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
