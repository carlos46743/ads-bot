import requests
import config

API_URL = "https://faucetpay.io/api/v1"


def get_balance():
    try:
        resp = requests.post(
            f"{API_URL}/balance",
            data={"api_key": config.FAUCETPAY_API_KEY},
            timeout=10,
        )
        return resp.json()
    except Exception as e:
        return {"error": str(e)}


def send_payout(wallet, amount, currency=None):
    if currency is None:
        currency = config.PAYMENT_CURRENCY
    try:
        resp = requests.post(
            f"{API_URL}/send",
            data={
                "api_key": config.FAUCETPAY_API_KEY,
                "to": wallet,
                "amount": amount,
                "currency": currency,
            },
            timeout=15,
        )
        return resp.json()
    except Exception as e:
        return {"error": str(e), "success": False}


def get_currency_balance(currency=None):
    if currency is None:
        currency = config.PAYMENT_CURRENCY
    data = get_balance()
    if "error" in data:
        return 0
    balances = data.get("balance", {})
    return float(balances.get(currency, {}).get("balance_display", 0))
