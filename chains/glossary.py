"""Colloquial Egyptian words -> the law's own wording, added as extra search queries."""
import re

from config import settings

# (regex over the normalised question, legal wording to search for)
GLOSSARY = [
    # minors: the definition (under 18) must reach the model together with the limits
    (r"طفل|اطفال|قاصر|(عنده|عندها|سنه|عمره|عمرها) 1[0-7]( |$)|1[0-7] سنه",
     ["ويعتبر طفلا فى تطبيق أحكام هذا القانون كل من لم يبلغ ثمانى عشرة سنة",
      "يحظر تشغيل الطفل أكثر من ست ساعات يوميا أو ساعات عمل إضافية",
      "يحظر تشغيل الأطفال قبل بلوغهم خمس عشرة سنة"]),
    (r"شتم|هين|اهان|تحرش|تنمر", ["يحظر التحرش أو التنمر أو ممارسة أى عنف لفظى أو جسدى أو نفسى على العامل",
                              "بيئة عمل آمنة وغير عدائية خالية من التحرش والتنمر والعنف"]),
    (r"ضرب|اتعدي", ["للعامل إنهاء العقد إذا وقع عليه اعتداء من صاحب العمل أو من يمثله"]),
    (r"سلف|قرض", ["ما يقرضه صاحب العمل للعامل من مال وحدود الاستقطاع من الأجر دون فائدة"]),
    (r"تمشي|يمشو|مشوني|رفد|طرد|متجيش|فصل", ["لا يجوز إنهاء عقد العمل غير محدد المدة إلا بمبرر مشروع",
                                        "إخطار الطرف الآخر كتابة قبل إنهاء عقد العمل ومهلة الإخطار"]),
    (r"انذار|اخطار", ["مهلة الإخطار قبل إنهاء عقد العمل ولا يجوز توجيهه خلال الإجازة"]),
    (r"يوم العيد|في العيد|اجازه رسميه", ["إجازة بأجر كامل فى الأعياد والعطلات الرسمية وتشغيل العامل فيها"]),
    (r"(^| )(احج|الحج)( |$)", ["إجازة بأجر كامل لأداء فريضة الحج"]),
    (r"تعبت|عيان|مرض", ["العامل المريض الذى يثبت مرضه له الحق فى إجازة مرضية وأجر"]),
    (r"حامل|حمل|ولاده", ["العاملة الحامل إجازة الوضع وعدم تشغيلها ساعات عمل إضافية"]),
    (r"اتجوز|جواز", ["للعاملة أن تنهى عقد العمل بسبب زواجها أو حملها أو إنجابها"]),
    (r"عشان (انا )?(ست|بنت)|تمييز|اكتر مني", ["يحظر التمييز فى الأجر بين العمال بسبب الجنس"]),
    (r"خصم|جزا", ["الجزاءات التأديبية ولا يجوز توقيع أكثر من جزاء على المخالفة الواحدة"]),
    (r"ولا يوم اجازه|من غير (ولا )?اجازه|اسبوعين", ["راحة أسبوعية لا تقل عن أربع وعشرين ساعة كاملة"]),
    (r"مكنه|المكن |عطلان|روحوني", ["إذا حضر العامل لمزاولة عمله وحالت دون ذلك أسباب ترجع إلى صاحب العمل استحق أجره"]),
    (r"شهاده خبره|شهاده", ["يلتزم صاحب العمل بإعطاء العامل شهادة خبرة ورد ما أودعه من أوراق وشهادات"]),
]


def normalise(text: str) -> str:
    text = re.sub(r"[ًٌٍَُِّْـ]", "", text)
    text = re.sub("[أإآ]", "ا", text).replace("ة", "ه").replace("ى", "ي")
    return re.sub(r"[^\w ]+", " ", text).strip()


def glossary_queries(case: str) -> list[str]:
    text = normalise(case)
    return [q for pattern, queries in GLOSSARY if re.search(pattern, text) for q in queries]


def retrieve(chain, queries: list[str], case: str, reserved: int = 3) -> list[dict]:
    """Normal retrieval, plus a few reserved places for the articles the glossary points to.

    The glossary searches separately, so its queries cannot reshuffle the normal ranking."""
    base = chain.invoke(queries)
    legal = glossary_queries(case)
    if not legal:
        return base
    # one article from each legal wording in turn, so the first wording cannot take every place
    ranked = [chain.invoke([q]) for q in legal]
    extra, seen = [], set()
    for row in zip(*ranked):
        for article in row:
            if article["article_id"] not in seen and len(extra) < reserved:
                seen.add(article["article_id"])
                extra.append(article)
    taken = {a["article_id"] for a in extra}
    rest = [a for a in base if a["article_id"] not in taken]
    return extra + rest[: settings.MAX_CONTEXT_ARTICLES - len(extra)]
