from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from pyscript import document

# قائمة المواد: (المعرف، هل تتضمن أعمال تطبيقية/شفوي، هل هي مادة مميزة)
SUBJECTS = [
    ("arabic", True, False),
    ("math", False, True),
    ("physics", True, True),
    ("science", True, True),
    ("islamic", False, False),
    ("history", False, False),
    ("french", True, False),
    ("english", True, False),
    ("art", False, False),
    ("pe", False, False),
    ("tamazight", False, False),
]


def fmt(value: Decimal) -> str:
    """تقريب قياسي إلى رقمين عشريين (مثال: 14.625 -> 14.63)."""
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def read_decimal(element_id: str):
    el = document.getElementById(element_id)
    if el is None:
        return None
    raw = el.value.strip().replace(",", ".")
    if raw == "":
        return None
    try:
        return Decimal(raw)
    except InvalidOperation:
        return None


def get_appreciation(avg: Decimal) -> str:
    if avg >= 18:
        return "ممتاز"
    if avg >= 16:
        return "جيد جداً"
    if avg >= 14:
        return "جيد"
    if avg >= 12:
        return "نتائج حسنة"
    if avg >= 10:
        return "نتائج متوسطة"
    if avg >= 8:
        return "دون المتوسط"
    return "نتائج غير مقبولة"


def set_text(element_id: str, text: str):
    el = document.getElementById(element_id)
    if el is not None:
        el.innerText = text


def toggle_exempt(event=None):
    if event is None:
        return
    sid = event.target.getAttribute("data-id")
    is_exempt = event.target.checked
    for suffix in ("eval", "tp", "test", "exam"):
        inp = document.getElementById(f"{sid}_{suffix}")
        if inp is not None:
            inp.disabled = is_exempt
    if is_exempt:
        set_text(f"{sid}_avg", "معفى")
        set_text(f"{sid}_prod", "معفى")
        set_text(f"{sid}_note", "معفى")
    else:
        set_text(f"{sid}_avg", "—")
        set_text(f"{sid}_prod", "—")
        set_text(f"{sid}_note", "—")


def init_exempt_states():
    for sid, _, _ in SUBJECTS:
        cb = document.getElementById(f"{sid}_exempt")
        if cb is not None and cb.checked:
            for suffix in ("eval", "tp", "test", "exam"):
                inp = document.getElementById(f"{sid}_{suffix}")
                if inp is not None:
                    inp.disabled = True


def calculate(event=None):
    total_coeff = Decimal("0")
    total_prod = Decimal("0")
    core_coeff = Decimal("0")
    core_prod = Decimal("0")
    missing = []

    for sid, has_tp, is_core in SUBJECTS:
        cb = document.getElementById(f"{sid}_exempt")
        if cb is not None and cb.checked:
            set_text(f"{sid}_avg", "معفى")
            set_text(f"{sid}_prod", "معفى")
            set_text(f"{sid}_note", "معفى")
            continue

        coeff = read_decimal(f"{sid}_coeff")
        ev = read_decimal(f"{sid}_eval")
        test = read_decimal(f"{sid}_test")
        exam = read_decimal(f"{sid}_exam")
        tp = read_decimal(f"{sid}_tp") if has_tp else Decimal("0")

        if coeff is None or coeff <= 0:
            missing.append(sid)
            continue

        # تخطي الصف إذا كان فارغاً بالكامل
        if ev is None and test is None and exam is None and (not has_tp or tp is None):
            set_text(f"{sid}_avg", "—")
            set_text(f"{sid}_prod", "—")
            set_text(f"{sid}_note", "—")
            continue

        if ev is None or test is None or exam is None or (has_tp and tp is None):
            set_text(f"{sid}_avg", "ناقص")
            set_text(f"{sid}_prod", "—")
            set_text(f"{sid}_note", "أكمل الخانات")
            missing.append(sid)
            continue

        divisor = Decimal("5") if has_tp else Decimal("4")
        # نحسب المعدل بدقته الكاملة دون تقريب قبل الضرب في المعامل
        avg = (ev + tp + test + exam) / divisor
        prod = avg * coeff

        set_text(f"{sid}_avg", fmt(avg))
        set_text(f"{sid}_prod", fmt(prod))
        set_text(f"{sid}_note", get_appreciation(avg))

        total_coeff += coeff
        total_prod += prod

        if is_core:
            core_coeff += coeff
            core_prod += prod

    # تثمين المطالعة والمشاريع: يضاف فقط ما فوق 10 دون زيادة المعاملات
    for bid in ("reading", "projects"):
        score = read_decimal(f"{bid}_score")
        if score is None:
            set_text(f"{bid}_avg", "—")
            set_text(f"{bid}_prod", "—")
            set_text(f"{bid}_note", "—")
        else:
            bonus = max(Decimal("0"), score - Decimal("10"))
            total_prod += bonus
            set_text(f"{bid}_avg", fmt(score))
            set_text(f"{bid}_prod", fmt(bonus))
            set_text(f"{bid}_note", get_appreciation(score))

    set_text("total_coeff", str(int(total_coeff)) if total_coeff == int(total_coeff) else fmt(total_coeff))
    set_text("total_prod", fmt(total_prod))

    if total_coeff > 0:
        set_text("term_avg", f"{fmt(total_prod / total_coeff)}/20")
    else:
        set_text("term_avg", "—")

    if core_coeff > 0:
        set_text("core_avg", f"{fmt(core_prod / core_coeff)}/20")
    else:
        set_text("core_avg", "—")

    if missing:
        set_text("status-msg", "بعض المواد تحتوي على خانات ناقصة؛ تم تخطيها مؤقتاً.")
    else:
        set_text("status-msg", "")


def reset_all(event=None):
    for sid, _, _ in SUBJECTS:
        for suffix in ("eval", "tp", "test", "exam"):
            inp = document.getElementById(f"{sid}_{suffix}")
            if inp is not None:
                inp.value = ""
        cb = document.getElementById(f"{sid}_exempt")
        label = "معفى" if (cb is not None and cb.checked) else "—"
        set_text(f"{sid}_avg", label)
        set_text(f"{sid}_prod", label)
        set_text(f"{sid}_note", label)

    for bid in ("reading", "projects"):
        inp = document.getElementById(f"{bid}_score")
        if inp is not None:
            inp.value = ""
        set_text(f"{bid}_avg", "—")
        set_text(f"{bid}_prod", "—")
        set_text(f"{bid}_note", "—")

    set_text("total_coeff", "0")
    set_text("total_prod", "0.00")
    set_text("term_avg", "—")
    set_text("core_avg", "—")
    set_text("status-msg", "")


init_exempt_states()