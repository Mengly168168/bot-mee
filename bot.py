"""
BacII Grade Calculator Bot - Telegram Bot for Cambodian High School Students
Helps students calculate their exam scores and track performance
Special Rule: English score > 25 counts (7 subjects total), ≤ 25 doesn't count (6 subjects only)
"""

from typing import Dict, Set, Optional
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
from dataclasses import dataclass, field
from enum import Enum
import logging

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ================= CONFIGURATION =================
TOKEN = "8712613808:AAGIxoZD8wzvEern7RCs5TLz1hkcEXtBm7g"  # Add your bot token here

# Grade thresholds
GRADE_THRESHOLDS = {
    'A+': 460,
    'A': 428,
    'B': 380,
    'C': 333,
    'D': 285,
    'E': 237,
    'F': 0
}

# Subject score limits (maximum scores)
SUBJECT_LIMITS = {
    "ភាសាខ្មែរ": 75,
    "គណិតវិទ្យា": 125,
    "រូបវិទ្យា": 75,
    "គីមីវិទ្យា": 75,
    "ជីវវិទ្យា": 75,
    "ប្រវត្តិវិទ្យា": 50,
    "អង់គ្លេស": 50,
    "ភូមិវិទ្យា": 75,
    "សីលធម៌-ពលរដ្ឋ": 75,
    "ផែនដីវិទ្យា": 50
}

# ================= DATA MODELS =================
class SubjectType(Enum):
    SCIENCE = "science"
    SOCIAL = "social"

@dataclass
class UserSession:
    """User data structure"""
    subject_type: Optional[SubjectType] = None
    scores: Dict[str, float] = field(default_factory=dict)
    current_subject: Optional[str] = None

# ================= KEYBOARDS =================

# Main menu with clear options
MAIN_MENU = ReplyKeyboardMarkup(
    [
        ["📚 ជ្រើសរើសមុខវិជ្ជា", "📊 គណនាពិន្ទុ"],
        ["ℹ️ ព័ត៌មានបន្ថែម", "🔄 ចាប់ផ្តើមថ្មី"],
        ["💎 Premium", "📖 មើលលក្ខខណ្ឌ"]
    ],
    resize_keyboard=True
)

# Subject type selection
SUBJECT_TYPE_MENU = ReplyKeyboardMarkup(
    [
        ["🧪 វិទ្យាសាស្ត្រពិត"],
        ["🏛 វិទ្យាសាស្ត្រសង្គម"],
        ["🔙 ត្រឡប់ក្រោយ"]
    ],
    resize_keyboard=True
)

# Science subjects keyboard
SCIENCE_KEYBOARD = ReplyKeyboardMarkup(
    [
        ["🇰🇭 ភាសាខ្មែរ", "🔢 គណិតវិទ្យា"],
        ["⚡ រូបវិទ្យា", "🧪 គីមីវិទ្យា"],
        ["🧬 ជីវវិទ្យា", "📜 ប្រវត្តិវិទ្យា"],
        ["🇬🇧 អង់គ្លេស", "✅ រួចរាល់"],
        ["🔙 ត្រឡប់ក្រោយ"]
    ],
    resize_keyboard=True
)

# Social subjects keyboard
SOCIAL_KEYBOARD = ReplyKeyboardMarkup(
    [
        ["🇰🇭 ភាសាខ្មែរ", "🔢 គណិតវិទ្យា"],
        ["🌍 ភូមិវិទ្យា", "📜 ប្រវត្តិវិទ្យា"],
        ["⚖️ សីលធម៌-ពលរដ្ឋ", "🌏 ផែនដីវិទ្យា"],
        ["🇬🇧 អង់គ្លេស", "✅ រួចរាល់"],
        ["🔙 ត្រឡប់ក្រោយ"]
    ],
    resize_keyboard=True
)

# Premium menu
PREMIUM_MENU = ReplyKeyboardMarkup(
    [
        ["💎 ទិញ Premium", "📊 សាកល្បងឥតគិតថ្លៃ"],
        ["🔙 ត្រឡប់ក្រោយ"]
    ],
    resize_keyboard=True
)

# ================= GLOBAL STATE =================
user_sessions: Dict[int, UserSession] = {}
premium_users: Set[int] = set()

# ================= HELPER FUNCTIONS =================

def calculate_total_score(scores: Dict[str, float]) -> tuple:
    
    if not scores:
        return 0, 0, ""
    
    english_score = scores.get("អង់គ្លេស", 0)
    total = 0
    subjects_counted = 0
    
    # Add all subjects except English first
    for subject, score in scores.items():
        if subject != "អង់គ្លេស":
            total += score
            subjects_counted += 1
    
    # Apply English rule
    if english_score > 25:
        total += english_score
        subjects_counted += 1
        english_status = f"✅ បានបូកបញ្ចូល (បាន {subjects_counted}/7 មុខ)"
    else:
        english_status = f"❌ មិនបានបូកបញ្ចូល (បានតែ {subjects_counted}/7 មុខ, អង់គ្លេស {english_score} ≤ 25)"
    
    return total, subjects_counted, english_status

def get_grade(total_score: float) -> str:
    """Calculate grade based on total score"""
    for grade, threshold in GRADE_THRESHOLDS.items():
        if total_score >= threshold:
            return grade
    return 'F'

def get_grade_description(grade: str) -> str:
    """Get description for each grade"""
    descriptions = {
        'A+': 'ពូកែវិសេស (Excellent+)',
        'A': 'ពូកែ (Excellent)',
        'B': 'ល្អ (Good)',
        'C': 'មធ្យម (Average)',
        'D': 'គ្រប់គ្រាន់ (Sufficient)',
        'E': 'ខ្សោយ (Weak)',
        'F': 'ធ្លាក់ (Fail)'
    }
    return descriptions.get(grade, 'Unknown')

def is_valid_score(subject: str, score: float) -> bool:
    """Validate if score is within subject limits"""
    max_score = SUBJECT_LIMITS.get(subject, 100)
    return 0 <= score <= max_score

def get_required_subjects(subject_type: SubjectType) -> list:
    """Get list of required subjects for each type"""
    if subject_type == SubjectType.SCIENCE:
        return ["ភាសាខ្មែរ", "គណិតវិទ្យា", "រូបវិទ្យា", "គីមីវិទ្យា", "ជីវវិទ្យា", "ប្រវត្តិវិទ្យា", "អង់គ្លេស"]
    else:
        return ["ភាសាខ្មែរ", "គណិតវិទ្យា", "ភូមិវិទ្យា", "ប្រវត្តិវិទ្យា", "សីលធម៌-ពលរដ្ឋ", "ផែនដីវិទ្យា", "អង់គ្លេស"]

def format_report(scores: Dict[str, float], is_premium: bool = False) -> str:
    """Format the score report with special English rule"""
    if not scores:
        return "📝 មិនទាន់មានពិន្ទុទេ។ សូមបញ្ចូលពិន្ទុមុនគិត!"
    
    total, subjects_counted, english_status = calculate_total_score(scores)
    grade = get_grade(total)
    grade_desc = get_grade_description(grade)
    
    report = "📊 *របាយការណ៍ពិន្ទុប្រឡងបាក់ឌុប*\n"
    report += "═" * 30 + "\n\n"
    
    report += "📚 *ពិន្ទុតាមមុខវិជ្ជា:*\n"
    
    for subject, score in scores.items():
        max_score = SUBJECT_LIMITS.get(subject, 100)
        percentage = (score / max_score) * 100
        bar_length = int(percentage / 10)
        bar = "█" * bar_length + "░" * (10 - bar_length)
        
        # Special marker for English
        if subject == "អង់គ្លេស":
            if score > 25:
                marker = "✅ (បូក)"
            else:
                marker = "❌ (មិនបូក)"
            report += f"\n{subject} {marker}:\n"
        else:
            report += f"\n{subject}:\n"
        
        report += f"  {score:.1f}/{max_score} {bar} {percentage:.0f}%\n"
    
    report += f"\n📈 *ពិន្ទុសរុប*: {total:.1f}/500\n"
    report += f"🎓 *ចំណាត់ថ្នាក់*: {grade} - {grade_desc}\n"
    report += f"ℹ️ *ស្ថានភាព*: {english_status}\n"
    
    # Calculate status
    if total >= 380:
        report += "✅ *លទ្ធផល*: ប្រឡងជាប់ (Passed) 🎉\n"
    elif total >= 237:
        report += "⚠️ *លទ្ធផល*: ប្រឡងជាប់ (Passed) ប៉ុន្តែពិន្ទុទាប\n"
    else:
        report += "❌ *លទ្ធផល*: ប្រឡងធ្លាក់ (Failed) សូមខិតខំបន្ថែម\n"
    
    if is_premium:
        report += "\n✨ *Premium Analytics* ✨\n"
        report += "═" * 20 + "\n"
        
        if subjects_counted > 0:
            report += f"📊 ពិន្ទុមធ្យម: {total/subjects_counted:.1f}\n"
        
        # Best and worst subjects (excluding English if ≤25)
        filtered_scores = {k: v for k, v in scores.items() if k != "អង់គ្លេស" or v > 25}
        if filtered_scores:
            best_subject = max(filtered_scores, key=filtered_scores.get)
            report += f"🏆 មុខវិជ្ជាខ្ពស់បំផុត: {best_subject} ({filtered_scores[best_subject]:.1f})\n"
            worst_subject = min(filtered_scores, key=filtered_scores.get)
            report += f"📉 មុខវិជ្ជាទាបបំផុត: {worst_subject} ({filtered_scores[worst_subject]:.1f})\n"
        
      
    
    return report

def show_progress(session: UserSession) -> str:
    """Show progress of completed subjects"""
    if not session.subject_type:
        return ""
    
    required = get_required_subjects(session.subject_type)
    completed = len(session.scores)
    percentage = (completed / len(required)) * 100
    
    progress = "📊 *វឌ្ឍនភាពបញ្ចូលពិន្ទុ*\n"
    progress += "═" * 25 + "\n"
    progress += f"✅ បានបញ្ចូលរួច: {completed}/{len(required)} មុខវិជ្ជា\n"
    
    bar_length = int(percentage / 10)
    bar = "█" * bar_length + "░" * (10 - bar_length)
    progress += f"📈 វឌ្ឍនភាព: {bar} {percentage:.0f}%\n\n"
    
    if completed < len(required):
        remaining = set(required) - set(session.scores.keys())
        progress += "⏳ *មុខវិជ្ជាដែលនៅសល់:*\n"
        for subject in remaining:
            progress += f"  • {subject}\n"
    
    # Special note for English
    if "អង់គ្លេស" not in session.scores:
        progress += "\n💡 *ចំណាំ*: ពិន្ទុអង់គ្លេសត្រូវ > 25 ទើបបូកបញ្ចូល!"
    
    return progress

# ================= COMMAND HANDLERS =================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user = update.effective_user
    welcome_msg = (
        f"🎓 *សូមស្វាគមន៍មកកាន់ម៉ាស៊ីនគិតពិន្ទុប្រឡងបាក់ឌុប* {user.first_name}! 👋\n\n"
        "ឧបករណ៍នេះនឹងជួយអ្នកគណនាពិន្ទុ និងវាយតម្លៃលទ្ធផលប្រឡងបាក់ឌុបរបស់អ្នក។\n\n"
        "📌 *ជំហានងាយៗ:*\n"
        "1️⃣ ចុច '📚 ជ្រើសរើសមុខវិជ្ជា'\n"
        "2️⃣ ជ្រើសរើសផ្នែកវិទ្យាសាស្ត្រ ឬ សង្គម\n"
        "3️⃣ ជ្រើសរើសមុខវិជ្ជា និង **វាយបញ្ចូលពិន្ទុ** (ឧ: 75)\n"
        "4️⃣ ចុច '📊 គណនាពិន្ទុ' ដើម្បីមើលលទ្ធផល\n\n"
        "💡 *ណែនាំ:* អ្នកអាចវាយបញ្ចូលពិន្ទុដោយផ្ទាល់ (ឧ: 75, 68.5, 100)"
    )
    await update.message.reply_text(welcome_msg, parse_mode='Markdown', reply_markup=MAIN_MENU)
    
    if update.effective_user.id not in user_sessions:
        user_sessions[update.effective_user.id] = UserSession()

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle help command"""
    help_text = (
        "📖 *មគ្គុទេសក៍ប្រើប្រាស់*\n\n"
        "🔹 *ជ្រើសរើសមុខវិជ្ជា* - ជ្រើសរើសផ្នែកវិទ្យាសាស្ត្រ ឬ សង្គម\n"
        "🔹 *បញ្ចូលពិន្ទុ* - វាយបញ្ចូលពិន្ទុដោយផ្ទាល់ (ឧ: 75)\n"
        "🔹 *គណនាពិន្ទុ* - មើលលទ្ធផលសរុប និងចំណាត់ថ្នាក់\n"
        "🔹 *ចាប់ផ្តើមថ្មី* - កំណត់ពិន្ទុទាំងអស់ឡើងវិញ\n\n"
        
        "📌 *ច្បាប់អង់គ្លេស:*\n"
        "• អង់គ្លេស > 25: រាប់បញ្ចូល 7 មុខ\n"
        "• អង់គ្លេស ≤ 25: រាប់តែ 6 មុខ (មិនរាប់អង់គ្លេស)\n\n"
        
        "🎯 *ប្រព័ន្ធចំណាត់ថ្នាក់*\n"
        "A+: 460-500 | A: 428-459 | B: 380-427\n"
        "C: 333-379 | D: 285-332 | E: 237-284 | F: 0-236\n\n"
        
        "💎 *Premium Features:*\n"
        "• របាយការណ៍លម្អិតជាមួយក្រាហ្វ\n"
        "• ការវិភាគពិន្ទុកម្រិតខ្ពស់\n"
        "• ការទស្សន៍ទាយលទ្ធភាពចូលសកលវិទ្យាល័យ\n\n"
        
        "📞 *ទំនាក់ទំនង:* @botadmin បើមានបញ្ហា"
    )
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /cancel command to reset session"""
    user_id = update.effective_user.id
    user_sessions[user_id] = UserSession()
    await update.message.reply_text(
        "✅ *បានកំណត់ឡើងវិញទាំងស្រុង*\n\n"
        "អ្នកអាចចាប់ផ្តើមបញ្ចូលពិន្ទុបានហើយ!",
        parse_mode='Markdown',
        reply_markup=MAIN_MENU
    )

async def unlock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /unlock command for premium access"""
    user_id = update.effective_user.id
    premium_users.add(user_id)
    await update.message.reply_text(
        "✨ *Premium Activated!* ✨\n\n"
        "សូមអបអរសាទរ! អ្នកបានក្លាយជាអតិថិជន Premium ហើយ។\n\n"
        "ឥឡូវនេះអ្នកអាចប្រើប្រាស់មុខងារពិសេសៗដូចជា:\n"
        "✓ របាយការណ៍លម្អិតជាមួយក្រាហ្វ\n"
        "✓ ការវិភាគពិន្ទុកម្រិតខ្ពស់\n"
        "✓ ការទស្សន៍ទាយលទ្ធភាពចូលសកលវិទ្យាល័យ\n\n"
        "សូមអរគុណសម្រាប់ការគាំទ្រ! 🙏",
        parse_mode='Markdown'
    )

# ================= MESSAGE HANDLER =================
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Main message handler with easy button navigation"""
    user_id = update.effective_user.id
    text = update.message.text
    
    if user_id not in user_sessions:
        user_sessions[user_id] = UserSession()
    
    session = user_sessions[user_id]
    
    # Back button
    if text == "🔙 ត្រឡប់ក្រោយ":
        if session.current_subject:
            session.current_subject = None
        await update.message.reply_text("🔙 ត្រឡប់ទៅម៉ឺនុយមេ", reply_markup=MAIN_MENU)
        return
    
    # Main menu buttons
    if text == "📚 ជ្រើសរើសមុខវិជ្ជា":
        await update.message.reply_text(
            "🎓 *ជ្រើសរើសផ្នែកសិក្សា*\n\n"
            "សូមជ្រើសរើសផ្នែកដែលអ្នកកំពុងសិក្សា៖",
            parse_mode='Markdown',
            reply_markup=SUBJECT_TYPE_MENU
        )
        return
    
    if text == "ℹ️ ព័ត៌មានបន្ថែម":
        await help_command(update, context)
        return
    
    if text == "🔄 ចាប់ផ្តើមថ្មី":
        user_sessions[user_id] = UserSession()
        await update.message.reply_text(
            "✅ *បានកំណត់ឡើងវិញទាំងស្រុង*\n\n"
            "ត្រៀមខ្លួនរួចរាល់! សូមចុច '📚 ជ្រើសរើសមុខវិជ្ជា' ដើម្បីចាប់ផ្តើម",
            parse_mode='Markdown',
            reply_markup=MAIN_MENU
        )
        return
    
    if text == "💎 Premium":
        premium_text = (
            "💎 *Premium Features*\n\n"
            "តម្លៃត្រឹមតែ: $2 USD (បង់តែម្តងប្រើបានអស់មួយជីវិត)\n\n"
            "✨ *មុខងារពិសេស:*\n"
            "✓ របាយការណ៍លម្អិតជាមួយក្រាហ្វ\n"
            "✓ ការវិភាគពិន្ទុកម្រិតខ្ពស់\n"
            "✓ ទស្សន៍ទាយលទ្ធភាពចូលសកលវិទ្យាល័យ\n"
            "✓ ប្រៀបធៀបពិន្ទុជាមួយមិត្តភក្តិ\n"
            "✓ គ្មានការផ្សាយពាណិជ្ជកម្ម\n\n"
            "💳 *របៀបទិញ:*\n"
            "1. ផ្ញើប្រាក់ $2 ទៅកាន់ ABA: 001-234-5678\n"
            "2. ផ្ញើសារបញ្ជាក់ការទូទាត់ទៅ @botadmin\n"
            "3. ប្រើប្រាស់ /unlock ដើម្បីដំណើរការ Premium\n\n"
            "សាកល្បងឥតគិតថ្លៃបាន 3 មុខវិជ្ជាដំបូង!"
        )
        await update.message.reply_text(premium_text, parse_mode='Markdown', reply_markup=PREMIUM_MENU)
        return
    
    if text == "💎 ទិញ Premium":
        await update.message.reply_text(
            "💳 *ព័ត៌មានសម្រាប់ការទិញ Premium*\n\n"
            "គណនី ABA: 001-234-5678\n"
            "ឈ្មោះ: BACII Bot\n\n"
            "បន្ទាប់ពីបង់ប្រាក់រួច សូមផ្ញើរូបថតវិក្កយបត្រមក @botadmin\n"
            "រួចប្រើ /unlock ដើម្បីដំណើរការ Premium\n\n"
            "សូមអរគុណ! 🙏",
            parse_mode='Markdown'
        )
        return
    
    if text == "📊 សាកល្បងឥតគិតថ្លៃ":
        await update.message.reply_text(
            "🎁 *សាកល្បងឥតគិតថ្លៃ*\n\n"
            "អ្នកអាចបញ្ចូលពិន្ទុបាន 3 មុខវិជ្ជាដំបូងដោយឥតគិតថ្លៃ!\n\n"
            "ចុច '📚 ជ្រើសរើសមុខវិជ្ជា' ដើម្បីចាប់ផ្តើម",
            parse_mode='Markdown',
            reply_markup=MAIN_MENU
        )
        return
    
    # Subject type selection
    if text == "🧪 វិទ្យាសាស្ត្រពិត":
        session.subject_type = SubjectType.SCIENCE
        session.scores = {}
        await update.message.reply_text(
            "🧪 *ផ្នែកវិទ្យាសាស្ត្រពិត*\n\n"
            "មុខវិជ្ជាទាំងអស់: 7 មុខ\n"
            "ពិន្ទុសរុប: 500\n\n"
            "📌 *ច្បាប់អង់គ្លេស:* បូកបញ្ចូលតែពេល > 25 ពិន្ទុ\n\n"
            "សូមជ្រើសរើសមុខវិជ្ជា និងវាយបញ្ចូលពិន្ទុ៖",
            parse_mode='Markdown',
            reply_markup=SCIENCE_KEYBOARD
        )
        return
    
    if text == "🏛 វិទ្យាសាស្ត្រសង្គម":
        session.subject_type = SubjectType.SOCIAL
        session.scores = {}
        await update.message.reply_text(
            "🏛 *ផ្នែកវិទ្យាសាស្ត្រសង្គម*\n\n"
            "មុខវិជ្ជាទាំងអស់: 7 មុខ\n"
            "ពិន្ទុសរុប: 500\n\n"
            "📌 *ច្បាប់អង់គ្លេស:* បូកបញ្ចូលតែពេល > 25 ពិន្ទុ\n\n"
            "សូមជ្រើសរើសមុខវិជ្ជា និងវាយបញ្ចូលពិន្ទុ៖",
            parse_mode='Markdown',
            reply_markup=SOCIAL_KEYBOARD
        )
        return
    
    # Handle view rules
    if text == "📖 មើលលក្ខខណ្ឌ":
        rules_text = (
            "📊 *ប្រព័ន្ធចំណាត់ថ្នាក់ប្រឡងបាក់ឌុប*\n\n"
            "⭐ *ពិន្ទុសរុប*: 500\n\n"
            
            "🏆 *ចំណាត់ថ្នាក់:*\n"
            "A+  : 460 - 500 \n"
            "A   : 428 - 459 \n"
            "B   : 380 - 427 \n"
            "C   : 333 - 379 \n"
            "D   : 285 - 332 \n"
            "E   : 237 - 284 \n"
            "F   : 0 - 236 \n\n"
            "🎯 *ជោគជ័យក្នុងការប្រឡង!*"
        )
        await update.message.reply_text(rules_text, parse_mode='Markdown')
        return
    
    # Handle calculate score
    if text == "📊 គណនាពិន្ទុ":
        if not session.scores:
            await update.message.reply_text(
                "❌ *មិនទាន់មានពិន្ទុណាមួយទេ*\n\n"
                "សូមធ្វើតាមជំហានខាងក្រោម:\n"
                "1️⃣ ចុច '📚 ជ្រើសរើសមុខវិជ្ជា'\n"
                "2️⃣ ជ្រើសរើសផ្នែកសិក្សា\n"
                "3️⃣ ជ្រើសរើសមុខវិជ្ជា និងវាយបញ្ចូលពិន្ទុ",
                parse_mode='Markdown'
            )
            return
        
        is_premium_user = user_id in premium_users
        report = format_report(session.scores, is_premium_user)
        
        if not is_premium_user and len(session.scores) > 3:
            report += "\n\n💎 *Upgrade to Premium* ដើម្បីមើលរបាយការណ៍ពេញលេញ!"
        
        await update.message.reply_text(report, parse_mode='Markdown', reply_markup=MAIN_MENU)
        return
    
    # Handle "Done" button
    if text == "✅ រួចរាល់":
        required = get_required_subjects(session.subject_type) if session.subject_type else []
        if len(session.scores) == len(required):
            await update.message.reply_text(
                "🎉 *អបអរសាទរ!* អ្នកបានបញ្ចូលពិន្ទុគ្រប់មុខវិជ្ជាហើយ!\n\n"
                "ចុច '📊 គណនាពិន្ទុ' ដើម្បីមើលលទ្ធផល",
                parse_mode='Markdown',
                reply_markup=MAIN_MENU
            )
        else:
            missing = len(required) - len(session.scores)
            await update.message.reply_text(
                f"⚠️ *នៅសល់ {missing} មុខវិជ្ជាទៀត*\n\n"
                "សូមបញ្ចូលពិន្ទុអោយបានពេញលេញ",
                parse_mode='Markdown'
            )
        return
    
    # Handle subject selection
    subject_map = {
        "🇰🇭 ភាសាខ្មែរ": "ភាសាខ្មែរ",
        "🔢 គណិតវិទ្យា": "គណិតវិទ្យា",
        "⚡ រូបវិទ្យា": "រូបវិទ្យា",
        "🧪 គីមីវិទ្យា": "គីមីវិទ្យា",
        "🧬 ជីវវិទ្យា": "ជីវវិទ្យា",
        "🌍 ភូមិវិទ្យា": "ភូមិវិទ្យា",
        "📜 ប្រវត្តិវិទ្យា": "ប្រវត្តិវិទ្យា",
        "🇬🇧 អង់គ្លេស": "អង់គ្លេស",
        "⚖️ សីលធម៌-ពលរដ្ឋ": "សីលធម៌-ពលរដ្ឋ",
        "🌏 ផែនដីវិទ្យា": "ផែនដីវិទ្យា"
    }
    
    if text in subject_map:
        if not session.subject_type:
            await update.message.reply_text(
                "❓ *សូមជ្រើសរើសផ្នែកសិក្សាជាមុនសិន*\n\n"
                "ចុច '📚 ជ្រើសរើសមុខវិជ្ជា'",
                parse_mode='Markdown'
            )
            return
        
        subject = subject_map[text]
        session.current_subject = subject
        max_score = SUBJECT_LIMITS[subject]
        
        if subject == "អង់គ្លេស":
            extra_msg = "\n\n⚠️ *ចំណាំ*: ពិន្ទុអង់គ្លេសនឹងបូកបញ្ចូលតែបើ **> 25** ពិន្ទុ!"
        else:
            extra_msg = ""
        
        await update.message.reply_text(
            f"✍️ *បញ្ចូលពិន្ទុ {subject}*\n\n"
            f"📊 ពិន្ទុពេញ: {max_score}\n"
            f"📝 ឧទាហរណ៍: 75 ឬ 68.5{extra_msg}\n\n"
            f"💡 សូមវាយបញ្ចូលលេខ (ឧ: 75) ហើយផ្ញើមក",
            parse_mode='Markdown'
        )
        return
    
    # Handle score input (user types the score)
    if session.current_subject:
        try:
            score = float(text)
            subject = session.current_subject
            
            if is_valid_score(subject, score):
                session.scores[subject] = score
                max_score = SUBJECT_LIMITS[subject]
                
                if subject == "អង់គ្លេស" and score <= 25:
                    warning_msg = f"\n\n⚠️ *សំខាន់*: ពិន្ទុអង់គ្លេស {score} ≤ 25 នឹង **មិនត្រូវបានបូកបញ្ចូល** ក្នុងពិន្ទុសរុប!"
                else:
                    warning_msg = ""
                
                progress_msg = show_progress(session)
                
                keyboard = SCIENCE_KEYBOARD if session.subject_type == SubjectType.SCIENCE else SOCIAL_KEYBOARD
                
                await update.message.reply_text(
                    f"✅ *បានរក្សាទុកពិន្ទុ {subject}*\n\n"
                    f"📊 ពិន្ទុ: {score:.1f}/{max_score}{warning_msg}\n\n"
                    f"{progress_msg}\n"
                    f"📌 សូមបន្តបញ្ចូលមុខវិជ្ជាបន្ទាប់",
                    parse_mode='Markdown',
                    reply_markup=keyboard
                )
                session.current_subject = None
            else:
                await update.message.reply_text(
                    f"❌ *ពិន្ទុមិនត្រឹមត្រូវ*\n\n"
                    f"សូមបញ្ចូលពិន្ទុចន្លោះ 0 ដល់ {max_score}\n"
                    f"ឧទាហរណ៍: 75 ឬ 68.5",
                    parse_mode='Markdown'
                )
        except ValueError:
            await update.message.reply_text(
                "❌ *សូមបញ្ចូលលេខត្រឹមត្រូវ*\n\n"
                "ឧទាហរណ៍: 75, 68.5, 100\n\n"
                "សូមវាយបញ្ចូលតែលេខប៉ុណ្ណោះ",
                parse_mode='Markdown'
            )
        return
    
    # Default response
    await update.message.reply_text(
        "❓ *សូមជ្រើសរើសប៊ូតុងខាងក្រោម*\n\n"
        "ប្រសិនបើអ្នកមិនច្បាស់ សូមចុច:\n"
        "• '📚 ជ្រើសរើសមុខវិជ្ជា' ដើម្បីចាប់ផ្តើម\n"
        "• 'ℹ️ ព័ត៌មានបន្ថែម' សម្រាប់ការណែនាំ",
        parse_mode='Markdown',
        reply_markup=MAIN_MENU
    )

# ================= ERROR HANDLER =================
async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle errors"""
    logger.error(f"Update {update} caused error {context.error}")
    try:
        if update and update.effective_message:
            await update.effective_message.reply_text(
                "⚠️ *មានបញ្ហាបច្ចេកទេសកើតឡើង*\n\n"
                "សូមអភ័យទោស! សូមចាប់ផ្តើមថ្មីដោយចុច /start\n\n"
                "ប្រសិនបើបញ្ហានៅតែកើតមាន សូមទាក់ទង @botadmin",
                parse_mode='Markdown'
            )
    except:
        pass

# ================= MAIN =================
if __name__ == "__main__":
    application = ApplicationBuilder().token(TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("cancel", cancel))
    application.add_handler(CommandHandler("unlock", unlock))
    
    application.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND, 
        handle_message
    ))
    
    application.add_error_handler(error_handler)
    
    print("🤖 Bot is starting...")
    print("✅ Bot is running! Press Ctrl+C to stop")
    print("📌 English Rule: >25 = count (7 subjects), ≤25 = not count (6 subjects)")
    application.run_polling(allowed_updates=Update.ALL_TYPES)