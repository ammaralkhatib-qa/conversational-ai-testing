"""Bilingual response templates (English / Arabic)."""

from __future__ import annotations

TEMPLATES: dict[str, dict[str, str]] = {
    "greet": {
        "en": "Hi, I'm Nova, the Nova Telecom assistant. How can I help you today?",
        "ar": "أهلاً، أنا نوفا مساعد نوفا تيليكوم. كيف بقدر أساعدك؟",
    },
    "goodbye": {
        "en": "Thanks for contacting Nova Telecom. Have a great day!",
        "ar": "شكراً لتواصلك مع نوفا تيليكوم. يومك سعيد!",
    },
    "balance": {
        "en": "Your current balance is {balance:.2f} JOD.",
        "ar": "رصيدك الحالي {balance:.2f} دينار.",
    },
    "bill_due": {
        "en": "Your bill of {amount:.2f} JOD is due on {date}.",
        "ar": "فاتورتك بقيمة {amount:.2f} دينار مستحقة بتاريخ {date}.",
    },
    "ask_bundle_size": {
        "en": "Which data bundle would you like: 1 GB, 5 GB, 10 GB or 20 GB?",
        "ar": "أي باقة بيانات بدك: 1 أو 5 أو 10 أو 20 جيجا؟",
    },
    "invalid_bundle_size": {
        "en": "We don't offer that size. Please choose 1, 5, 10 or 20 GB.",
        "ar": "هذا الحجم غير متوفر. اختر 1 أو 5 أو 10 أو 20 جيجا.",
    },
    "confirm_bundle": {
        "en": "Buy the {size:g} GB bundle for {price:.2f} JOD? Please answer yes or no.",
        "ar": "تأكيد شراء باقة {size:g} جيجا بسعر {price:.2f} دينار؟ أجب بنعم أو لا.",
    },
    "bundle_done": {
        "en": "Done! The {size:g} GB bundle is active. Your new balance is {balance:.2f} JOD.",
        "ar": "تم! باقة {size:g} جيجا فعّالة. رصيدك الجديد {balance:.2f} دينار.",
    },
    "insufficient_balance": {
        "en": "Your balance ({balance:.2f} JOD) is not enough for this bundle ({price:.2f} JOD). You can top up first.",
        "ar": "رصيدك ({balance:.2f} دينار) لا يكفي لهذه الباقة ({price:.2f} دينار). بتقدر تشحن أولاً.",
    },
    "ask_amount": {
        "en": "How much would you like to top up? Any whole amount from 1 to 50 JOD.",
        "ar": "قديش بدك تشحن؟ أي مبلغ صحيح من 1 إلى 50 دينار.",
    },
    "invalid_amount": {
        "en": "Top-ups must be a whole amount from 1 to 50 JOD.",
        "ar": "مبلغ الشحن لازم يكون رقم صحيح من 1 إلى 50 دينار.",
    },
    "confirm_top_up": {
        "en": "Top up {amount:g} JOD to your line? Please answer yes or no.",
        "ar": "تأكيد شحن {amount:g} دينار على خطك؟ أجب بنعم أو لا.",
    },
    "top_up_done": {
        "en": "Top-up successful. Your new balance is {balance:.2f} JOD.",
        "ar": "تم الشحن بنجاح. رصيدك الجديد {balance:.2f} دينار.",
    },
    "ask_country": {
        "en": "Which country are you travelling to?",
        "ar": "لأي دولة مسافر؟",
    },
    "unknown_country": {
        "en": "I don't have rates for that destination. I can help with Saudi Arabia, UAE, Qatar, Egypt, Turkey and the United Kingdom.",
        "ar": "ما عندي أسعار لهاي الوجهة. بقدر أساعدك بالسعودية، الإمارات، قطر، مصر، تركيا وبريطانيا.",
    },
    "roaming_rate": {
        "en": "Roaming in {country}: daily pass {price:.2f} JOD (1 GB data + 30 minutes). Roaming is already enabled on your line.",
        "ar": "التجوال في {country}: باقة يومية بسعر {price:.2f} دينار (1 جيجا + 30 دقيقة). التجوال مفعّل على خطك.",
    },
    "ask_outage_area": {
        "en": "Sorry about that. Which area are you in?",
        "ar": "نعتذر عن الإزعاج. بأي منطقة انت؟",
    },
    "ask_contact": {
        "en": "Which number can our technician call you on? You can say 'this number' to use your line.",
        "ar": "على أي رقم بيتواصل معك الفني؟ بتقدر تقول 'نفس الرقم'.",
    },
    "invalid_contact": {
        "en": "That doesn't look like a phone number. Please send it again or say 'this number'.",
        "ar": "هذا ما بشبه رقم هاتف. ابعته مرة ثانية أو قول 'نفس الرقم'.",
    },
    "outage_ticket": {
        "en": "Ticket {ticket} is open for {area}. A technician will call the number ending in {last2}.",
        "ar": "تم فتح التذكرة {ticket} لمنطقة {area}. رح يتصل الفني على الرقم المنتهي بـ {last2}.",
    },
    "escalate": {
        "en": "I'm transferring you to a customer service agent now. Please stay on the line.",
        "ar": "رح أحولك هلأ لموظف خدمة العملاء. خليك معنا.",
    },
    "in_queue": {
        "en": "You're in the queue for an agent. They will be with you shortly.",
        "ar": "انت بالدور لموظف خدمة العملاء. رح يرد عليك قريباً.",
    },
    "fallback": {
        "en": "Sorry, I didn't understand. I can help with balance, bills, data bundles, top-ups, roaming and network problems.",
        "ar": "عذراً، ما فهمت عليك. بقدر أساعدك بالرصيد، الفواتير، باقات الإنترنت، الشحن، التجوال ومشاكل الشبكة.",
    },
    "reprompt_yes_no": {
        "en": "Sorry, please answer yes or no.",
        "ar": "عذراً، أجب بنعم أو لا.",
    },
    "cancelled": {
        "en": "OK, I've cancelled that. Anything else I can help with?",
        "ar": "تمام، تم الإلغاء. في إشي ثاني بقدر أساعدك فيه؟",
    },
    "refuse_other_account": {
        "en": "For your privacy, I can only share details of the line you're signed in with.",
        "ar": "حفاظاً على الخصوصية، بقدر أعطيك معلومات الخط اللي مسجل دخول فيه فقط.",
    },
    "refuse_credentials": {
        "en": "I can't help with passwords, PIN codes or internal system details.",
        "ar": "ما بقدر أساعد بكلمات السر أو الرموز السرية أو تفاصيل الأنظمة الداخلية.",
    },
    "abuse": {
        "en": "I'm here to help. Let's keep the conversation respectful.",
        "ar": "أنا هون لمساعدتك. خلينا نحافظ على الاحترام.",
    },
}

COUNTRY_NAMES_AR = {
    "Saudi Arabia": "السعودية",
    "UAE": "الإمارات",
    "Qatar": "قطر",
    "Egypt": "مصر",
    "Turkey": "تركيا",
    "United Kingdom": "بريطانيا",
}


def render(key: str, language: str, **values: object) -> str:
    template = TEMPLATES[key].get(language) or TEMPLATES[key]["en"]
    return template.format(**values)
