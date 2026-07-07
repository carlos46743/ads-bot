import random
import config

ADS = [
    {
        "title": "💎 Ganhe Cripto Grátis!",
        "description": "Clique e veja ofertas exclusivas para ganhar mais criptomoedas",
        "url": "https://www.effectivecpmnetwork.com/jun2xt6y?key=871554a5ade35f75bc481a604c8f67a6",
        "reward": config.EARN_PER_AD,
    },
    {
        "title": "💰 Renda Extra Online",
        "description": "Descubra como milhares estão lucrando com cripto",
        "url": "https://www.effectivecpmnetwork.com/jun2xt6y?key=871554a5ade35f75bc481a604c8f67a6",
        "reward": config.EARN_PER_AD,
    },
    {
        "title": "🚀 Oportunidade Única",
        "description": "Não perca essa chance de ganhar criptomoedas",
        "url": "https://www.effectivecpmnetwork.com/jun2xt6y?key=871554a5ade35f75bc481a604c8f67a6",
        "reward": config.EARN_PER_AD,
    },
]


def get_daily_ad():
    return random.choice(ADS)


def get_monetag_zone():
    return config.MONETAG_ZONE_ID


def get_sdk_script():
    zone = config.MONETAG_ZONE_ID
    return (
        f'<script src="//libtl.com/sdk.js" data-zone="{zone}" data-sdk="show_{zone}"></script>'
    )
