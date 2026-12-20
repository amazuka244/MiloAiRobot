"""MODULE paypal — tạo đơn + xác nhận thanh toán PayPal Checkout (Orders v2).
Cấu hình .env: PAYPAL_CLIENT_ID, PAYPAL_SECRET, PAYPAL_MODE=sandbox|live.
Chưa cấu hình -> configured()=False, web hiện "liên hệ mua", admin kích
hoạt tay. Không bao giờ tự coi là đã thu tiền khi chưa xác nhận qua API.
"""
import base64
import json
import urllib.request

from . import config


def configured():
    return bool(config.PAYPAL_CLIENT_ID and config.PAYPAL_SECRET)


def _base():
    return ("https://api-m.paypal.com" if config.PAYPAL_MODE == "live"
            else "https://api-m.sandbox.paypal.com")


def _token():
    cred = base64.b64encode(
        f"{config.PAYPAL_CLIENT_ID}:{config.PAYPAL_SECRET}".encode()).decode()
    req = urllib.request.Request(
        _base() + "/v1/oauth2/token", data=b"grant_type=client_credentials",
        headers={"Authorization": "Basic " + cred,
                 "Content-Type": "application/x-www-form-urlencoded"},
        method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())["access_token"]


def _call(path, payload):
    req = urllib.request.Request(
        _base() + path, data=json.dumps(payload).encode(),
        headers={"Authorization": "Bearer " + _token(),
                 "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def create_order(amount_usd, description, return_url, cancel_url):
    """Trả (paypal_order_id, approve_url)."""
    data = _call("/v2/checkout/orders", {
        "intent": "CAPTURE",
        "purchase_units": [{"amount": {"currency_code": "USD",
                                       "value": f"{amount_usd:.2f}"},
                            "description": description}],
        "application_context": {"return_url": return_url,
                                "cancel_url": cancel_url,
                                "user_action": "PAY_NOW"}})
    approve = next((l["href"] for l in data.get("links", [])
                    if l.get("rel") == "approve"), "")
    return data["id"], approve


def capture_order(paypal_order_id):
    """Thu tiền đơn đã được khách duyệt. True chỉ khi PayPal báo COMPLETED."""
    data = _call(f"/v2/checkout/orders/{paypal_order_id}/capture", {})
    return data.get("status") == "COMPLETED"
