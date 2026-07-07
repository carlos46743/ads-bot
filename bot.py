import logging
import re
import json

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
)
import config
import database as db
import adsterra

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

MAX_ADS_PER_DAY = 50


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db.create_user(user.id, user.username, user.full_name)

    if context.args and context.args[0].startswith("ref_"):
        try:
            ref_id = int(context.args[0].replace("ref_", ""))
            if ref_id != user.id:
                db.add_earning(ref_id, config.EARN_PER_AD * 0.1)
        except ValueError:
            pass

    keyboard = [
        [InlineKeyboardButton("📺 Ver Anúncio", callback_data="watch_ad")],
        [InlineKeyboardButton("💰 Saldo", callback_data="balance")],
        [InlineKeyboardButton("💸 Sacar", callback_data="withdraw")],
        [InlineKeyboardButton("👥 Convidar Amigos", callback_data="referral")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"👋 Bem-vindo, {user.full_name}!\n\n"
        f"📺 Ganhe {config.EARN_PER_AD} {config.PAYMENT_CURRENCY} por anúncio assistido!\n"
        f"💰 Saque mínimo: {config.MIN_WITHDRAWAL} {config.PAYMENT_CURRENCY}\n"
        f"💳 Pagamentos via @cwalletbot\n\n"
        f"Clique em 'Ver Anúncio' para começar a ganhar!",
        reply_markup=reply_markup,
    )


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id

    if query.data == "watch_ad":
        await show_ad(query, context)
    elif query.data == "confirm_watch":
        await confirm_ad_watch(query, user_id)
    elif query.data == "balance":
        await show_balance(query)
    elif query.data == "withdraw":
        await show_withdraw_menu(query)
    elif query.data == "confirm_withdraw":
        await process_withdraw(query, context)
    elif query.data == "referral":
        await show_referral(query)
    elif query.data == "back":
        await show_main_menu(query)


async def show_ad(query, context: ContextTypes.DEFAULT_TYPE):
    user_id = query.from_user.id
    today_count = db.get_ads_watched_today(user_id)

    if today_count >= MAX_ADS_PER_DAY:
        await query.edit_message_text(
            f"⚠️ Você já assistiu {MAX_ADS_PER_DAY} anúncios hoje.\n"
            f"Volte amanhã para mais!",
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("🔙 Voltar", callback_data="back")]]
            ),
        )
        return

    ad = adsterra.get_daily_ad()

    if config.MINI_APP_URL:
        web_app_url = (
            f"{config.MINI_APP_URL}"
            f"?reward={config.EARN_PER_AD}"
            f"&ads_today={today_count}"
            f"&max_ads={MAX_ADS_PER_DAY}"
            f"&user_id={user_id}"
        )
        web_app_keyboard = [
            [InlineKeyboardButton("📺 Assistir Anúncio", web_app=WebAppInfo(url=web_app_url))],
            [InlineKeyboardButton("🔙 Voltar", callback_data="back")],
        ]
    else:
        web_app_keyboard = [
            [InlineKeyboardButton("▶️ Ver Anúncio", url=ad["url"])],
            [InlineKeyboardButton("✅ Já vi! Me pagar", callback_data="confirm_watch")],
            [InlineKeyboardButton("🔙 Voltar", callback_data="back")],
        ]

    await query.edit_message_text(
        f"📺 **Anúncio Disponível**\n\n"
        f"📌 {ad['title']}\n"
        f"📝 {ad['description']}\n\n"
        f"💰 **Recompensa:** {ad['reward']} {config.PAYMENT_CURRENCY}\n"
        f"📊 Hoje: {today_count}/{MAX_ADS_PER_DAY}\n\n"
        f"Clique no botão, assista o anúncio no Mini App e receba automaticamente!",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(web_app_keyboard),
    )


async def confirm_ad_watch(query, user_id):
    today_count = db.get_ads_watched_today(user_id)

    if today_count >= MAX_ADS_PER_DAY:
        await query.edit_message_text(
            "⚠️ Limite diário atingido!",
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("🔙 Voltar", callback_data="back")]]
            ),
        )
        return

    user_data = query.from_user
    ip = f"telegram_{user_data.id}"
    db.add_earning(user_id, config.EARN_PER_AD)
    db.log_ad_watch(user_id, ip, config.EARN_PER_AD)

    user_info = db.get_user(user_id)
    balance = user_info["balance"]

    await query.edit_message_text(
        f"✅ **+{config.EARN_PER_AD} {config.PAYMENT_CURRENCY} creditado!**\n\n"
        f"💰 Saldo atual: `{balance:.6f} {config.PAYMENT_CURRENCY}`\n"
        f"📺 Anúncios hoje: {today_count + 1}/{MAX_ADS_PER_DAY}",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(
            [
                [InlineKeyboardButton("📺 Próximo Anúncio", callback_data="watch_ad")],
                [InlineKeyboardButton("🔙 Menu", callback_data="back")],
            ]
        ),
    )


async def handle_web_app_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    web_app_data = update.effective_message.web_app_data

    if not web_app_data:
        return

    try:
        data = json.loads(web_app_data.data)
    except json.JSONDecodeError:
        return

    action = data.get("action")

    if action == "ad_completed":
        user_id = user.id
        today_count = db.get_ads_watched_today(user_id)

        if today_count >= MAX_ADS_PER_DAY:
            await update.effective_message.reply_text(
                "⚠️ Limite diário de anúncios atingido!"
            )
            return

        ip = f"telegram_{user_id}"
        db.add_earning(user_id, config.EARN_PER_AD)
        db.log_ad_watch(user_id, ip, config.EARN_PER_AD)

        user_info = db.get_user(user_id)
        balance = user_info["balance"]

        await update.effective_message.reply_text(
            f"✅ **+{config.EARN_PER_AD} {config.PAYMENT_CURRENCY} creditado!**\n\n"
            f"💰 Saldo atual: `{balance:.6f} {config.PAYMENT_CURRENCY}`\n"
            f"📺 Anúncios hoje: {today_count + 1}/{MAX_ADS_PER_DAY}",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(
                [
                    [InlineKeyboardButton("📺 Próximo Anúncio", callback_data="watch_ad")],
                    [InlineKeyboardButton("🔙 Menu", callback_data="back")],
                ]
            ),
        )


async def show_balance(query):
    user_id = query.from_user.id
    user_info = db.get_user(user_id)
    if not user_info:
        await query.edit_message_text("Usuário não encontrado.")
        return

    wallet = user_info.get("cwallet_username") or "Não configurado"

    keyboard = [
        [InlineKeyboardButton("💸 Sacar", callback_data="withdraw")],
        [InlineKeyboardButton("🔙 Menu", callback_data="back")],
    ]

    await query.edit_message_text(
        f"💰 **Seu Saldo**\n\n"
        f"Saldo: `{user_info['balance']:.6f} {config.PAYMENT_CURRENCY}`\n"
        f"Total ganho: `{user_info['total_earned']:.6f} {config.PAYMENT_CURRENCY}`\n"
        f"Anúncios assistidos: `{user_info['ads_watched']}`\n\n"
        f"💳 Usuário Cwallet: `{wallet}`\n"
        f"📉 Saque mínimo: `{config.MIN_WITHDRAWAL} {config.PAYMENT_CURRENCY}`",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def show_withdraw_menu(query):
    user_id = query.from_user.id
    user_info = db.get_user(user_id)

    if user_info["balance"] < config.MIN_WITHDRAWAL:
        await query.edit_message_text(
            f"❌ Saldo insuficiente para saque.\n"
            f"Mínimo: `{config.MIN_WITHDRAWAL} {config.PAYMENT_CURRENCY}`\n"
            f"Seu saldo: `{user_info['balance']:.6f} {config.PAYMENT_CURRENCY}`",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("🔙 Voltar", callback_data="back")]]
            ),
        )
        return

    wallet = user_info.get("cwallet_username")

    if not wallet:
        await query.edit_message_text(
            f"💳 **Configurar Cwallet**\n\n"
            f"Digite seu **nome de usuário do @cwalletbot** "
            f"(o username que aparece no seu perfil Cwallet).\n\n"
            f"Exemplo: se seu Cwallet for @joao, digite `joao`",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("🔙 Voltar", callback_data="back")]]
            ),
        )
        return

    await query.edit_message_text(
        f"💸 **Solicitar Saque**\n\n"
        f"Valor disponível: `{user_info['balance']:.6f} {config.PAYMENT_CURRENCY}`\n"
        f"Valor do saque: `{config.MIN_WITHDRAWAL} {config.PAYMENT_CURRENCY}`\n"
        f"Taxa: `0`\n"
        f"Você receberá: `{config.MIN_WITHDRAWAL} {config.PAYMENT_CURRENCY}`\n"
        f"Cwallet: `{wallet}`\n\n"
        f"Confirmar saque?",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(
            [
                [InlineKeyboardButton("✅ Confirmar Saque", callback_data="confirm_withdraw")],
                [InlineKeyboardButton("🔙 Voltar", callback_data="back")],
            ]
        ),
    )


async def process_withdraw(query, context: ContextTypes.DEFAULT_TYPE):
    user_id = query.from_user.id
    user_info = db.get_user(user_id)

    if user_info["balance"] < config.MIN_WITHDRAWAL:
        await query.edit_message_text("❌ Saldo insuficiente.")
        return

    wallet = user_info.get("cwallet_username")
    if not wallet:
        await query.edit_message_text("❌ Configure seu Cwallet primeiro.")
        return

    amount_to_send = config.MIN_WITHDRAWAL
    db.deduct_balance(user_id, amount_to_send)
    db.add_withdrawal(user_id, amount_to_send, config.PAYMENT_CURRENCY, wallet)

    username = query.from_user.username or query.from_user.full_name

    await query.edit_message_text(
        f"✅ **Saque solicitado com sucesso!**\n\n"
        f"💰 `{amount_to_send} {config.PAYMENT_CURRENCY}`\n"
        f"📤 Enviaremos para `{wallet}` no Cwallet\n\n"
        f"⏳ O pagamento será processado em até 24h pelo admin.\n"
        f"Você receberá uma notificação quando for pago!",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton("🔙 Menu", callback_data="back")]]
        ),
    )

    await notify_admin(
        context.bot,
        f"💸 **NOVO SAQUE**\n\n"
        f"👤 Nome: {username}\n"
        f"🆔 ID: {user_id}\n"
        f"💰 Valor: {amount_to_send} {config.PAYMENT_CURRENCY}\n"
        f"💳 Cwallet: `{wallet}`\n\n"
        f"Para pagar, use @cwalletbot e envie para `{wallet}`\n"
        f"Depois confirme com: /pay {user_id}",
        parse_mode="Markdown",
    )


async def show_referral(query):
    user_id = query.from_user.id
    bot_username = (await query.get_bot()).username
    link = f"https://t.me/{bot_username}?start=ref_{user_id}"

    keyboard = [
        [InlineKeyboardButton("📤 Compartilhar", url=f"https://t.me/share/url?url={link}&text=Ganhe cripto assistindo anúncios!")],
        [InlineKeyboardButton("🔙 Menu", callback_data="back")],
    ]

    await query.edit_message_text(
        f"👥 **Convide Amigos**\n\n"
        f"Compartilhe seu link e ganhe **10%** do que seus amigos ganham!\n\n"
        f"🔗 `{link}`",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def show_main_menu(query):
    keyboard = [
        [InlineKeyboardButton("📺 Ver Anúncio", callback_data="watch_ad")],
        [InlineKeyboardButton("💰 Saldo", callback_data="balance")],
        [InlineKeyboardButton("💸 Sacar", callback_data="withdraw")],
        [InlineKeyboardButton("👥 Convidar Amigos", callback_data="referral")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.edit_message_text(
        f"🏠 **Menu Principal**\n\nEscolha uma opção abaixo:",
        parse_mode="Markdown",
        reply_markup=reply_markup,
    )


async def handle_cwallet_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text.strip().lstrip("@")

    username_pattern = re.compile(r"^[a-zA-Z0-9_]{3,32}$")
    if username_pattern.match(text):
        db.set_cwallet_username(user_id, text)
        await update.message.reply_text(
            f"✅ Cwallet configurado com sucesso!\n\n"
            f"💳 @{text}\n\n"
            f"Agora use /start e vá em 💸 Sacar para solicitar seu pagamento.",
            parse_mode="Markdown",
        )
    else:
        await update.message.reply_text(
            "❌ Username inválido.\n"
            "Digite apenas letras, números e underscore (3-32 caracteres)."
        )


async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != config.ADMIN_ID:
        await update.message.reply_text("⛔ Acesso negado.")
        return

    stats = db.get_stats()

    await update.message.reply_text(
        f"📊 **Estatísticas do Bot**\n\n"
        f"👥 Usuários: `{stats['users']}`\n"
        f"📺 Total anúncios: `{stats['total_ads']}`\n"
        f"💰 Total pago: `{stats['total_earned']:.6f} {config.PAYMENT_CURRENCY}`\n"
        f"⏳ Saques pendentes: `{stats['pending_withdrawals']}`",
        parse_mode="Markdown",
    )


async def admin_pay(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != config.ADMIN_ID:
        await update.message.reply_text("⛔ Acesso negado.")
        return

    args = context.args
    if len(args) < 1:
        await update.message.reply_text("Uso: /pay <user_id>")
        return

    try:
        target_id = int(args[0])
    except ValueError:
        await update.message.reply_text("❌ ID inválido.")
        return

    db.confirm_withdrawal(target_id)
    await update.message.reply_text(f"✅ Saque do usuário {target_id} marcado como pago!")

    try:
        await context.bot.send_message(
            chat_id=target_id,
            text=f"✅ **Pagamento confirmado!**\n\nSeu saque de {config.MIN_WITHDRAWAL} {config.PAYMENT_CURRENCY} foi enviado para seu Cwallet!",
            parse_mode="Markdown",
        )
    except Exception:
        pass


async def admin_pending(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != config.ADMIN_ID:
        await update.message.reply_text("⛔ Acesso negado.")
        return

    withdrawals = db.get_pending_withdrawals()
    if not withdrawals:
        await update.message.reply_text("✅ Nenhum saque pendente.")
        return

    msg = "⏳ **Saques Pendentes**\n\n"
    for w in withdrawals[:10]:
        msg += (
            f"🆔 {w['user_id']} | "
            f"💰 {w['amount']} {w['currency']} | "
            f"💳 {w['wallet']}\n"
        )
    msg += "\nUse /pay <id> para confirmar pagamento."

    await update.message.reply_text(msg, parse_mode="Markdown")


async def admin_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != config.ADMIN_ID:
        await update.message.reply_text("⛔ Acesso negado.")
        return

    msg = " ".join(context.args)
    if not msg:
        await update.message.reply_text("Uso: /broadcast <mensagem>")
        return

    await update.message.reply_text("📢 Mensagem enviada!")
    logger.info(f"Broadcast: {msg}")


async def notify_admin(bot, message):
    try:
        await bot.send_message(chat_id=config.ADMIN_ID, text=message, parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Erro ao notificar admin: {e}")


def main():
    db.init_db()

    app = Application.builder().token(config.BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stats", admin_stats))
    app.add_handler(CommandHandler("pay", admin_pay))
    app.add_handler(CommandHandler("pending", admin_pending))
    app.add_handler(CommandHandler("broadcast", admin_broadcast))
    app.add_handler(CallbackQueryHandler(handle_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_cwallet_message))
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, handle_web_app_data))

    logger.info("Bot iniciado!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
