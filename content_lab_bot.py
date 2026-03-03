#!/usr/bin/env python3
"""
🔬 Content Lab Bot — Telegram Bot pour créateurs de contenu Business
Propulsé par Google Gemini (gratuit)
"""

import logging
import google.generativeai as genai
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters, ConversationHandler
)

# ═══════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════
TELEGRAM_TOKEN = "8724549140:AAGE5dPx7ySP1v-BQmZDwLuUV1E3_yLHAnc"
GEMINI_API_KEY = "AIzaSyDIGXVlKY3x6qFPULUxDZzbznM-z565dWg"

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-1.5-flash")

logging.basicConfig(format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

# États de conversation
WAITING_INPUT = 1

# ═══════════════════════════════════════════
# MENU PRINCIPAL
# ═══════════════════════════════════════════
MAIN_MENU = InlineKeyboardMarkup([
    [InlineKeyboardButton("💡 Angles & Idées", callback_data="menu_ideas"),
     InlineKeyboardButton("🎯 Hooks", callback_data="menu_hooks")],
    [InlineKeyboardButton("🎭 Analyser mon ton", callback_data="menu_tone"),
     InlineKeyboardButton("✍️ Réécrire un texte", callback_data="menu_rewrite")],
    [InlineKeyboardButton("🗺️ Stratégie éditoriale", callback_data="menu_strategy"),
     InlineKeyboardButton("📅 Calendrier contenu", callback_data="menu_calendar")],
    [InlineKeyboardButton("📊 Scorer un post", callback_data="menu_score"),
     InlineKeyboardButton("🎬 Script vidéo", callback_data="menu_script")],
])

# ═══════════════════════════════════════════
# PROMPTS
# ═══════════════════════════════════════════
PROMPTS = {
    "ideas": """Tu es un expert en stratégie de contenu business sur les réseaux sociaux.
Sujet: "{input}"
Niche: Business & Entrepreneuriat

Génère 5 ANGLES créatifs et différents pour traiter ce sujet. Pour chaque angle:
- 🎯 Un titre accrocheur
- L'angle spécifique (en 1 phrase)
- Le format recommandé (carousel, vidéo, story...)
- Le CTA suggéré

Sois concret, original, orienté résultat. Utilise des emojis pour rendre ça lisible sur mobile.""",

    "hooks": """Expert en copywriting pour réseaux sociaux business.
Sujet: "{input}"

Génère 5 HOOKS puissants (premières lignes) pour accrocher l'audience dès les 2 premières secondes.
Chaque hook utilise une technique différente: curiosité, controverse, chiffre, question, affirmation choc.

Format:
1️⃣ [Hook] → (technique utilisée)
2️⃣ etc.

Sois direct et impactant.""",

    "tone": """Expert en personal branding et copywriting.
Description/exemple de contenu: "{input}"

Analyse ce style et crée une CHARTE DE TON personnalisée:

🎭 *Profil de voix* (3 adjectifs clés)
✅ *Ce que je DIS* (3 formulations typiques)
❌ *Ce que je NE DIS JAMAIS* (3 interdits)
📊 *Niveau de familiarité* (de formel à relax)
✨ *Ma signature narrative* (ce qui me rend reconnaissable)

Sois précis et actionnable.""",

    "rewrite": """Expert en copywriting. Réécris ce texte pour les réseaux sociaux business.
Texte: "{input}"

Donne 3 versions dans ces styles:
1️⃣ *Authentique & personnel*
2️⃣ *Direct & punchy*
3️⃣ *Storytelling émotionnel*

+ Une ligne d'explication pour chaque version.""",

    "strategy": """Expert en stratégie de contenu digital pour entrepreneurs.
Business/contexte: "{input}"

Crée une STRATÉGIE DE CONTENU complète:

🏛️ *Les 4 piliers de contenu*
Pour chaque pilier: pourquoi ça marche + types de posts + fréquence recommandée

⭐ *La règle d'or de ce compte*
📈 *Les 3 KPIs à suivre*

Sois stratégique et concret.""",

    "calendar": """Expert en planification de contenu business.
Contexte/thème: "{input}"

Génère un CALENDRIER ÉDITORIAL sur 2 semaines (5 posts/semaine).

Format pour chaque post:
📅 Jour | 🏷️ Pilier | 📝 Sujet | 🎨 Format

Mix: 40% valeur/éducation, 30% engagement, 30% conversion
Utilise des emojis pour rendre lisible.""",

    "score": """Expert en analytics et performance de contenu social media.
Niche: Business & Entrepreneuriat

Analyse ce post et donne un SCORE D'ENGAGEMENT:

POST: "{input}"

Score sur 10 pour chaque critère:
🪝 Hook (accroche): /10
💎 Valeur apportée: /10
🤝 Authenticité: /10
🎯 Clarté du message: /10
📣 CTA: /10
⭐ *Score global: /10*

Puis:
✅ 2 points forts
🔧 2 améliorations concrètes
💡 Version améliorée du hook (si < 7/10)""",

    "script": """Expert en création de contenu vidéo TikTok/Reels pour entrepreneurs.
Sujet/contexte: "{input}"
Niche: Business & Entrepreneuriat

Génère un SCRIPT COMPLET:

🎬 *[HOOK - 0 à 3 sec]*
(Ce que tu dis exactement)

📖 *[DÉVELOPPEMENT]*
(Corps du script avec timing)

🎯 *[CONCLUSION + CTA]*
(Comment terminer)

---
📋 *NOTES DE RÉALISATION*
- Ton recommandé
- Éléments visuels
- Hashtags (5-8)

Écris naturellement, comme si tu parlais directement."""
}

# ═══════════════════════════════════════════
# DESCRIPTIONS DES MODULES
# ═══════════════════════════════════════════
MODULE_INFO = {
    "ideas": ("💡 Angles & Idées", "Entrez votre sujet ou idée brute :\n\n_Ex: Les erreurs que j'ai faites en lançant mon business_"),
    "hooks": ("🎯 Générateur de Hooks", "Entrez le sujet de votre post :\n\n_Ex: Comment j'ai doublé mon CA en 3 mois_"),
    "tone": ("🎭 Analyseur de Ton", "Décrivez votre style OU collez un exemple de votre contenu :\n\n_Ex: Direct, honnête, je partage mes vraies expériences..._"),
    "rewrite": ("✍️ Réécriture", "Collez le texte à réécrire :"),
    "strategy": ("🗺️ Stratégie Éditoriale", "Décrivez votre business et votre audience :\n\n_Ex: Coach business pour solopreneurs 25-40 ans qui veulent quitter le salariat_"),
    "calendar": ("📅 Calendrier de Contenu", "Décrivez votre contexte / thème du moment :\n\n_Ex: Lancement de ma nouvelle formation sur la productivité_"),
    "score": ("📊 Score d'Engagement", "Collez votre post ou caption à analyser :"),
    "script": ("🎬 Script Vidéo", "Décrivez le sujet de votre vidéo + durée souhaitée :\n\n_Ex: Les 3 erreurs qui m'ont coûté 10k€ - vidéo 60 secondes_"),
}

# ═══════════════════════════════════════════
# HANDLERS
# ═══════════════════════════════════════════
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🔬 *Bienvenue dans Content Lab !*\n\n"
        "Votre laboratoire d'analyse de contenu pour entrepreneurs.\n"
        "Pas des posts tout faits — une vraie réflexion stratégique. 🚀\n\n"
        "Choisissez un module :",
        reply_markup=MAIN_MENU,
        parse_mode="Markdown"
    )

async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    module = query.data.replace("menu_", "")

    if module in MODULE_INFO:
        title, prompt_text = MODULE_INFO[module]
        context.user_data["current_module"] = module
        await query.edit_message_text(
            f"*{title}*\n\n{prompt_text}",
            parse_mode="Markdown"
        )
        return WAITING_INPUT

async def process_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    module = context.user_data.get("current_module")
    if not module:
        await update.message.reply_text("Utilisez /start pour commencer.", reply_markup=MAIN_MENU)
        return ConversationHandler.END

    user_input = update.message.text
    title, _ = MODULE_INFO[module]

    # Message "en cours"
    thinking_msg = await update.message.reply_text(f"⏳ Analyse en cours pour *{title}*...", parse_mode="Markdown")

    try:
        prompt = PROMPTS[module].format(input=user_input)
        response = model.generate_content(prompt)
        result = response.text

        await thinking_msg.delete()
        await update.message.reply_text(
            f"*{title}*\n\n{result}\n\n─────────────────",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔄 Même module", callback_data=f"menu_{module}"),
                 InlineKeyboardButton("🏠 Menu principal", callback_data="main_menu")]
            ])
        )
    except Exception as e:
        await thinking_msg.delete()
        await update.message.reply_text(
            f"❌ Erreur: {str(e)}\n\nRéessayez ou revenez au menu.",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🏠 Menu principal", callback_data="main_menu")
            ]])
        )

    return ConversationHandler.END

async def back_to_main(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "🔬 *Content Lab* — Choisissez un module :",
        reply_markup=MAIN_MENU,
        parse_mode="Markdown"
    )
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("✅ Annulé. Menu principal :", reply_markup=MAIN_MENU)
    return ConversationHandler.END

# ═══════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════
def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(menu, pattern="^menu_")],
        states={
            WAITING_INPUT: [MessageHandler(filters.TEXT & ~filters.COMMAND, process_input)],
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            CallbackQueryHandler(back_to_main, pattern="^main_menu$"),
        ],
        per_message=False,
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(conv_handler)
    app.add_handler(CallbackQueryHandler(back_to_main, pattern="^main_menu$"))

    logger.info("🔬 Content Lab Bot démarré !")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
