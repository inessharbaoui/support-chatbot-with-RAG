"""All customer-facing text in English, French and Arabic."""
from src import scope

CALLBACK_EN = ("Your callback request has been successfully recorded!\n\n"
               "One of our support representatives will contact you to arrange a convenient time to discuss your issue.\n\n"
               "Thank you for contacting HP Instant Ink Support. We appreciate your patience!\n\n"
               "Is there anything else I can help you with today?")
URL = scope.SUPPORT_URL
KEYS = ["dir", "title", "tagline", "hello", "help", "placeholder", "new", "human", "tickets", "view", "close",
        "language", "auto", "helpful_q", "yes", "no", "thanks", "copy", "retry", "error", "solved", "more",
        "handoff", "offer", "which", "describe", "submit", "continue", "exists", "save_error", "setup", "footer",
        "callback_msg", "unsure", "refund", "hardware", "topics", "suggestions", "cats",
        "created", "callback", "no_callback", "date", "time", "method", "extra", "history", "submitted",
        "update", "saved", "problem", "summary", "steps", "no_steps", "next"]

_EN = ["ltr", "Ines", "HP Instant Ink support", "Hi, I'm Ines. How can I help?",
       "I can help with plans and billing, cartridge deliveries, printer connection and your account. We'll take it one step at a time.",
       "Ask about your Instant Ink", "New conversation", "Talk to a human agent", "My tickets", "View", "Close ticket view",
       "Language", "Automatic", "Was this answer helpful?", "Yes, helpful", "No, I still need help", "Thanks for your feedback.",
       "Copy", "Try again", "I couldn't get an answer just now. Please try again in a moment.",
       "Wonderful, I'm so happy it works!", "Could you tell me a bit more about what's happening?",
       "I'm sorry this is still giving you trouble. I don't want to keep you going in circles, so I think a human colleague should take a look. You can create a support ticket below.",
       "I've prepared a support ticket summarizing your issue. Would you like to submit it?",
       "Which issue do you want to escalate?", "Please describe the problem you want help with first.",
       "Submit support ticket", "Continue troubleshooting", "You already have a ticket for this issue:",
       "I couldn't save the ticket. Please try again.", "Ines isn't available yet. Please try again later.",
       "Ines is a virtual assistant and can't see your account.",
       CALLBACK_EN, scope.INK_FALLBACK,
       "My HP Instant Ink documentation doesn't give enough information to answer this refund question, and I can't promise a refund. I can prepare a support ticket for you.",
       scope.HARDWARE_FALLBACK,
       ["Billing or payment", "Cancel or change my plan", "Cartridges or shipments", "Can't print or connection", "My account or login", "Something else"],
       [("Billing", "I have a question about my subscription billing."), ("Ink delivery", "When will my ink cartridges be delivered?"),
        ("Printer connection", "My printer isn't connecting to Instant Ink."), ("Change or cancel my plan", "How do I change or cancel my plan?"),
        ("Missing shipment", "My ink shipment hasn't arrived."), ("Account problem", "I can't sign in to my account.")],
       {"Billing": "Billing", "Subscription": "Subscription", "Shipment": "Shipment", "Cartridges": "Cartridges", "Connectivity": "Connectivity", "Account": "Account", "Other": "Other"},
       "created", "Callback", "No callback scheduled yet.", "Date", "Time", "Contact method: Phone call", "Additional information",
       "History", "Ticket submitted", "Latest support update", "Your ticket is saved in Ines. It has not been sent to HP.",
       "Problem", "Summary", "Troubleshooting steps suggested", "No troubleshooting steps were performed before escalation.", "Recommended next action"]

_FR = ["ltr", "Ines", "Assistance HP Instant Ink", "Bonjour, je suis Ines. Comment puis-je vous aider ?",
       "Je peux vous aider pour l’abonnement et la facturation, la livraison des cartouches, la connexion de l’imprimante et votre compte. Nous avancerons étape par étape.",
       "Posez votre question sur Instant Ink", "Nouvelle conversation", "Parler à un conseiller", "Mes tickets", "Voir", "Fermer le ticket",
       "Langue", "Automatique", "Cette réponse vous a-t-elle aidé ?", "Oui, utile", "Non, j’ai encore besoin d’aide", "Merci pour votre avis.",
       "Copier", "Réessayer", "Je n’ai pas pu obtenir de réponse. Veuillez réessayer dans un instant.",
       "Parfait, je suis ravie que cela fonctionne !", "Pouvez-vous m’en dire un peu plus sur ce qui se passe ?",
       "Je suis désolée que le problème persiste. Pour éviter de tourner en rond, je pense qu’un conseiller devrait l’examiner. Vous pouvez créer un ticket ci-dessous.",
       "J’ai préparé un ticket qui résume votre problème. Voulez-vous l’envoyer ?",
       "Quel problème voulez-vous transmettre ?", "Veuillez d’abord décrire votre problème.",
       "Créer le ticket", "Continuer le dépannage", "Vous avez déjà un ticket pour ce problème :",
       "Le ticket n’a pas pu être enregistré. Veuillez réessayer.", "Ines n’est pas encore disponible. Veuillez réessayer plus tard.",
       "Ines est une assistante virtuelle et ne voit pas votre compte.",
       "Votre demande de rappel a bien été enregistrée !\n\nUn conseiller vous contactera pour convenir d’un moment pour discuter de votre problème.\n\nMerci d’avoir contacté l’assistance HP Instant Ink. Nous vous remercions de votre patience !\n\nPuis-je vous aider pour autre chose aujourd’hui ?",
       f"Je n’ai pas trouvé assez d’informations à ce sujet dans ma documentation HP Instant Ink et je ne veux pas vous induire en erreur. Consultez votre compte Instant Ink ou l’assistance officielle HP : {URL}",
       "Ma documentation ne permet pas de répondre à cette question de remboursement, et je ne peux pas promettre de remboursement. Je peux préparer un ticket pour vous.",
       f"Je suis spécialisée dans HP Instant Ink et ma documentation ne couvre pas suffisamment ce problème matériel. Consultez l’assistance officielle HP : {URL}",
       ["Facturation ou paiement", "Résilier ou changer de forfait", "Cartouches ou livraison", "Impression ou connexion", "Mon compte", "Autre chose"],
       [("Facturation", "J’ai une question sur la facturation de mon abonnement."), ("Livraison d’encre", "Quand mes cartouches seront-elles livrées ?"),
        ("Connexion imprimante", "Mon imprimante ne se connecte pas à Instant Ink."), ("Changer ou résilier", "Comment changer ou résilier mon forfait ?"),
        ("Colis manquant", "Ma livraison d’encre n’est pas arrivée."), ("Problème de compte", "Je ne peux pas me connecter à mon compte.")],
       {"Billing": "Facturation", "Subscription": "Abonnement", "Shipment": "Livraison", "Cartridges": "Cartouches", "Connectivity": "Connexion", "Account": "Compte", "Other": "Autre"},
       "créé le", "Rappel", "Aucun rappel programmé pour le moment.", "Date", "Heure", "Moyen de contact : appel téléphonique", "Informations complémentaires",
       "Historique", "Ticket créé", "Dernière mise à jour", "Votre ticket est enregistré dans Ines. Il n’a pas été envoyé à HP.",
       "Problème", "Résumé", "Étapes de dépannage proposées", "Aucune étape de dépannage avant la transmission.", "Prochaine action recommandée"]

_AR = ["rtl", "Ines", "دعم HP Instant Ink", "مرحباً، أنا Ines. كيف يمكنني مساعدتك؟",
       "أساعدك في الاشتراك والفواتير وتوصيل خراطيش الحبر واتصال الطابعة وحسابك، خطوة بخطوة.",
       "اسأل عن Instant Ink", "محادثة جديدة", "التحدث مع موظف", "تذاكري", "عرض", "إغلاق التذكرة",
       "اللغة", "تلقائي", "هل كانت هذه الإجابة مفيدة؟", "نعم، مفيدة", "لا، ما زلت بحاجة للمساعدة", "شكراً على رأيك.",
       "نسخ", "حاول مجدداً", "تعذر الحصول على إجابة الآن. يرجى المحاولة بعد قليل.",
       "رائع، يسعدني أن المشكلة حُلّت!", "هل يمكنك إخباري بالمزيد عما يحدث؟",
       "يؤسفني أن المشكلة ما زالت قائمة. أعتقد أن على موظف الدعم الاطلاع عليها. يمكنك إنشاء تذكرة أدناه.",
       "أعددت تذكرة دعم تلخص مشكلتك. هل تريد إرسالها؟",
       "ما المشكلة التي تريد تصعيدها؟", "يرجى وصف المشكلة أولاً.",
       "إرسال تذكرة الدعم", "متابعة حل المشكلة", "لديك تذكرة لهذه المشكلة:",
       "تعذر حفظ التذكرة. يرجى المحاولة مجدداً.", "Ines غير متاحة حالياً. يرجى المحاولة لاحقاً.",
       "Ines مساعدة افتراضية ولا يمكنها رؤية حسابك.",
       "تم تسجيل طلب معاودة الاتصال بنجاح!\n\nسيتصل بك أحد ممثلي الدعم لتحديد وقت مناسب لمناقشة مشكلتك.\n\nشكراً لتواصلك مع دعم HP Instant Ink. نقدّر صبرك!\n\nهل يمكنني مساعدتك في أي شيء آخر اليوم؟",
       f"لم أجد معلومات كافية عن هذا الموضوع في وثائق HP Instant Ink ولا أريد إعطاءك معلومات غير صحيحة. راجع حسابك أو موقع دعم HP الرسمي: {URL}",
       "لا تحتوي وثائقي على معلومات كافية للإجابة عن سؤال الاسترداد، ولا يمكنني أن أعدك باسترداد المبلغ. يمكنني إعداد تذكرة دعم لك.",
       f"أنا متخصصة في HP Instant Ink ولا تغطي وثائقي هذه المشكلة في العتاد بشكل كافٍ. راجع موقع دعم HP الرسمي: {URL}",
       ["الفواتير أو الدفع", "إلغاء أو تغيير الخطة", "الخراطيش أو الشحن", "الطباعة أو الاتصال", "حسابي", "شيء آخر"],
       [("الفواتير", "لدي سؤال حول فواتير اشتراكي."), ("توصيل الحبر", "متى ستصل خراطيش الحبر؟"),
        ("اتصال الطابعة", "طابعتي لا تتصل بخدمة Instant Ink."), ("تغيير أو إلغاء الخطة", "كيف أغير أو ألغي خطتي؟"),
        ("شحنة مفقودة", "لم تصل شحنة الحبر."), ("مشكلة في الحساب", "لا أستطيع تسجيل الدخول إلى حسابي.")],
       {"Billing": "الفواتير", "Subscription": "الاشتراك", "Shipment": "الشحن", "Cartridges": "الخراطيش", "Connectivity": "الاتصال", "Account": "الحساب", "Other": "أخرى"},
       "أُنشئت في", "معاودة الاتصال", "لم يتم تحديد موعد للاتصال بعد.", "التاريخ", "الوقت", "وسيلة التواصل: مكالمة هاتفية", "معلومات إضافية",
       "السجل", "تم إرسال التذكرة", "آخر تحديث من الدعم", "تذكرتك محفوظة في Ines ولم تُرسل إلى HP.",
       "المشكلة", "الملخص", "خطوات الحل المقترحة", "لم تُنفذ خطوات قبل التصعيد.", "الإجراء التالي الموصى به"]

TEXT = {code: dict(zip(KEYS, values, strict=True)) for code, values in (("en", _EN), ("fr", _FR), ("ar", _AR))}


def t(lang, key):
    return TEXT.get(lang, TEXT["en"])[key]


def fallback_text(lang, topic, question):
    """question is the English form, used to spot refund requests."""
    key = "refund" if "refund" in question.lower() else "hardware" if topic == "hardware" else "unsure"
    return t(lang, key)


# Invoice Detective and ticket tracking
_K = ['track', 'back', 'all', 'none', 'status', 'simulated', 'sim_note', 'st_received', 'st_review', 'st_waiting', 'st_resolved', 'up_received', 'up_review', 'up_waiting', 'up_resolved', 'inv', 'inv_file', 'privacy', 'analyse', 'inv_error', 'about', 'remove', 'missing', 'f_invoice_date', 'f_billing_period', 'f_plan', 'f_amount_charged', 'f_additional_pages', 'f_taxes_or_credits']
for _code, _v in {'en': "Track my tickets|Back to chat|All tickets|You have no tickets yet.|Current status|simulated|Simulated student project: no HP staff receive or review these tickets. Keep this page address private; it is how your tickets are found again.|Received|Under review|Waiting for additional information|Resolved|Your ticket is saved in Ines. It has not been sent to HP.|Simulation: the ticket is marked as under review.|Simulation: more information is needed.|Simulation: the ticket is marked as resolved.|Invoice Detective|Upload an invoice (PDF or image)|Hide your name, address and payment details first. The text may be sent to the configured AI service. The file is not saved.|Analyse invoice|I couldn't read or explain this invoice. Try a clearer file, or try again later.|Ask about my invoice|Remove invoice|Not found|Invoice date|Billing period|Plan|Amount charged|Additional pages|Taxes or credits", 'fr': "Suivre mes tickets|Retour au chat|Tous les tickets|Vous n'avez pas encore de ticket.|Statut actuel|simulé|Projet étudiant simulé : aucun agent HP ne reçoit ni n'examine ces tickets. Gardez l'adresse de cette page privée ; elle permet de retrouver vos tickets.|Reçu|En cours d'examen|En attente d'informations|Résolu|Votre ticket est enregistré dans Ines. Il n'a pas été envoyé à HP.|Simulation : le ticket est marqué en cours d'examen.|Simulation : des informations supplémentaires sont nécessaires.|Simulation : le ticket est marqué comme résolu.|Détective de factures|Importer une facture (PDF ou image)|Masquez d'abord vos nom, adresse et données de paiement. Le texte peut être envoyé au service d'IA configuré. Le fichier n'est pas enregistré.|Analyser la facture|Impossible de lire ou d'expliquer cette facture. Essayez un fichier plus net ou réessayez plus tard.|Questions sur ma facture|Retirer la facture|Non trouvé|Date de facture|Période de facturation|Forfait|Montant facturé|Pages supplémentaires|Taxes ou crédits", 'ar': 'تتبع تذاكري|العودة إلى المحادثة|كل التذاكر|لا توجد تذاكر بعد.|الحالة الحالية|محاكاة|مشروع طلابي للمحاكاة: لا يستلم أي موظف من HP هذه التذاكر. احتفظ بعنوان الصفحة خاصاً فهو وسيلة استرجاع تذاكرك.|تم الاستلام|قيد المراجعة|بانتظار معلومات إضافية|تم الحل|تذكرتك محفوظة في Ines ولم تُرسل إلى HP.|محاكاة: التذكرة قيد المراجعة.|محاكاة: هناك حاجة إلى معلومات إضافية.|محاكاة: تم وضع علامة الحل على التذكرة.|محقق الفواتير|ارفع فاتورة (PDF أو صورة)|أخفِ اسمك وعنوانك وبيانات الدفع أولاً. قد يُرسل النص إلى خدمة الذكاء الاصطناعي المستخدمة. لا يتم حفظ الملف.|تحليل الفاتورة|تعذرت قراءة الفاتورة أو شرحها. جرّب ملفاً أوضح أو حاول لاحقاً.|أسئلة حول فاتورتي|إزالة الفاتورة|غير موجود|تاريخ الفاتورة|فترة الفوترة|الخطة|المبلغ المحصّل|الصفحات الإضافية|الضرائب أو الخصومات'}.items():
    TEXT[_code].update(zip(_K, _v.split('|'), strict=True))
