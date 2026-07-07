import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
PAYMENT_METHOD = os.getenv("PAYMENT_METHOD", "cwallet")
PAYMENT_CURRENCY = os.getenv("PAYMENT_CURRENCY", "USDT")
EARN_PER_AD = float(os.getenv("EARN_PER_AD", "0.001"))
MIN_WITHDRAWAL = float(os.getenv("MIN_WITHDRAWAL", "10"))
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
DATABASE_PATH = os.path.join(os.path.dirname(__file__), "bot_data.db")

MINI_APP_URL = os.getenv("MINI_APP_URL", "")
MONETAG_ZONE_ID = os.getenv("MONETAG_ZONE_ID", "11250210")
