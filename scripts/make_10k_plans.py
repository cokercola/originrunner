"""Build the 10K training plan PDFs in assets/.

    python scripts/make_10k_plans.py

Writes assets/beginner-10k-training-plan.pdf and
assets/intermediate-10k-training-plan.pdf, styled to match the 5K plans.
Edit the PLANS data below and re-run to change a schedule.
"""
from reportlab.lib.pagesizes import letter
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle, KeepTogether)

NAVY = HexColor("#0E1A33")
BLUE = HexColor("#5A9BFF")
ORANGE = HexColor("#F26A1F")
ORANGE_TEXT = HexColor("#C2410C")
CREAM = HexColor("#F5F3EE")
TEXT = HexColor("#1A1F29")
MUTED = HexColor("#6B7280")
BORDER = HexColor("#E5E7EB")
ROW_ALT = HexColor("#F7F8FA")
SUBHEAD = HexColor("#EEF0F4")

PAGE_W, PAGE_H = letter
MARGIN = 0.6 * inch
CONTENT_W = PAGE_W - 2 * MARGIN

S = {
    "eyebrow": ParagraphStyle("eyebrow", fontName="Helvetica-Bold", fontSize=8.5,
                              textColor=ORANGE_TEXT, leading=11, spaceAfter=4),
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=24,
                            textColor=NAVY, leading=28, spaceAfter=8),
    "dek": ParagraphStyle("dek", fontName="Helvetica", fontSize=10.5, textColor=MUTED,
                          leading=15, spaceAfter=18),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=15, textColor=NAVY,
                         leading=19, spaceBefore=6, spaceAfter=10),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=9.5, textColor=TEXT,
                           leading=14, spaceAfter=8),
    "callout": ParagraphStyle("callout", fontName="Helvetica", fontSize=9.5,
                              textColor=TEXT, leading=14),
    "note": ParagraphStyle("note", fontName="Helvetica-Oblique", fontSize=8.5,
                           textColor=MUTED, leading=12.5, spaceBefore=8, spaceAfter=6),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=8.5, textColor=TEXT,
                           leading=12),
    "cellb": ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=8.5,
                            textColor=NAVY, leading=12),
    "weekhead": ParagraphStyle("weekhead", fontName="Helvetica-Bold", fontSize=9.5,
                               textColor=white, leading=12),
    "small": ParagraphStyle("small", fontName="Helvetica", fontSize=8, textColor=MUTED,
                            leading=11.5, spaceBefore=10),
}

CALC_URL = "originrunner.com/tools/training-pace-calculator.html"


def header_footer(label):
    def draw(canvas, doc):
        canvas.saveState()
        bar_h = 0.62 * inch
        canvas.setFillColor(NAVY)
        canvas.rect(0, PAGE_H - bar_h, PAGE_W, bar_h, stroke=0, fill=1)
        y = PAGE_H - 0.33 * inch
        canvas.setFont("Helvetica-Bold", 13)
        canvas.setFillColor(white)
        canvas.drawString(MARGIN, y, "ORIGIN")
        w = canvas.stringWidth("ORIGIN", "Helvetica-Bold", 13)
        canvas.setFillColor(BLUE)
        canvas.drawString(MARGIN + w, y, "RUNNER")
        canvas.setFont("Helvetica", 6.5)
        canvas.setFillColor(HexColor("#A9B4C8"))
        canvas.drawString(MARGIN, y - 10, "EVERY MILE HAS A START")
        canvas.setFont("Helvetica-Bold", 8.5)
        canvas.setFillColor(white)
        canvas.drawRightString(PAGE_W - MARGIN, y - 3, label)
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.6)
        canvas.line(MARGIN, 0.55 * inch, PAGE_W - MARGIN, 0.55 * inch)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(MARGIN, 0.38 * inch, "originrunner.com")
        canvas.drawRightString(PAGE_W - MARGIN, 0.38 * inch, f"Page {doc.page}")
        canvas.restoreState()
    return draw


def callout(text):
    t = Table([[Paragraph(text, S["callout"])]], colWidths=[CONTENT_W])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CREAM),
        ("LINEBEFORE", (0, 0), (0, -1), 3, ORANGE),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))
    return [t, Spacer(1, 10)]


def pace_table(rows):
    data = [[Paragraph(k, S["cellb"]), Paragraph(v, S["cell"])] for k, v in rows]
    t = Table(data, colWidths=[1.35 * inch, CONTENT_W - 1.35 * inch])
    t.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    return t


def week_table(num, name, days):
    head = Paragraph(f'WEEK {num} &nbsp;·&nbsp; <font color="#F9B98F">{name}</font>',
                     S["weekhead"])
    data = [[head, ""], [Paragraph("Day", S["cellb"]), Paragraph("Workout", S["cellb"])]]
    for d, w in days:
        data.append([Paragraph(d, S["cellb"]), Paragraph(w, S["cell"])])
    t = Table(data, colWidths=[1.25 * inch, CONTENT_W - 1.25 * inch])
    style = [
        ("SPAN", (0, 0), (-1, 0)),
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("BACKGROUND", (0, 1), (-1, 1), SUBHEAD),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
        ("LINEBELOW", (0, 1), (-1, -1), 0.6, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]
    for r in range(2, len(data)):
        if r % 2 == 1:
            style.append(("BACKGROUND", (0, r), (-1, r), ROW_ALT))
    t.setStyle(TableStyle(style))
    return KeepTogether([t, Spacer(1, 12)])


WU = "10 min easy warm-up"
CD = "10 min easy cool-down"
WU15 = "15 min easy warm-up"

PLANS = [
    {
        "file": "assets/beginner-10k-training-plan.pdf",
        "label": "BEGINNER 10K",
        "eyebrow": "BEGINNER · 10 WEEKS · 4 DAYS/WEEK",
        "title": "Beginner 10K Training Plan",
        "dek": ("For runners who can already run about 30 minutes without stopping, like anyone "
                "who just finished our Couch to 5K plan. It doubles your race distance by building "
                "easy running first, then adds a small amount of faster running, using the pace "
                "system developed by exercise physiologist and coach Jack Daniels."),
        "pace_intro": ("Easy running is the heart of this plan. It should feel relaxed enough to "
                       "hold a full conversation. Most new runners run their easy days too fast. "
                       "If you're not sure, slow down. The faster paces show up in small doses, on "
                       "one day a week, starting in week 4."),
        "paces": [
            ("Easy (E)", "Conversational, roughly 5-6 out of 10. Used for most of your running, "
                         "every warm-up and cool-down, and the jogs between faster bits. Walking "
                         "breaks are fine."),
            ("Threshold (T)", "\"Comfortably hard,\" roughly 7-8 out of 10. You could say a few "
                              "words, not full sentences. Used in short blocks called cruise "
                              "intervals."),
            ("Interval (I)", "Hard, roughly 9 out of 10, close to your current 5K race effort. "
                             "Used in a few 3-minute repeats near the end of the plan."),
            ("Repetition (R)", "Quick and relaxed, about the pace you could hold for a hard mile. "
                               "Not a sprint. Used for strides and short repeats to work on form "
                               "and leg speed."),
        ],
        "how_intro": ("The days below (Monday / Wednesday / Friday / Sunday) are a suggested "
                      "spacing, not a rule. Move them to fit your week. Just keep at least one "
                      "rest or cross-training day between Wednesday's workout and your Sunday "
                      "long run."),
        "how": [
            "<b>4 runs per week:</b> two easy runs, one workout day (Wednesday), and one longer "
            "easy run on Sunday. Rest or cross-train the other 3 days.",
            "<b>Warm-up and cool-down:</b> easy running. On workout days, the warm-up and "
            "cool-down are part of the session, so don't skip them.",
            "<b>Strides:</b> 15-20 second relaxed accelerations at R effort, with a full "
            "walk or jog recovery between each. Smooth and tall, not a sprint.",
            "<b>Progression:</b> Weeks 1-3 build your easy base. Weeks 4-5 add short, quick "
            "repetitions for form. Weeks 6-7 add threshold work. Weeks 8-9 add a few intervals "
            "and longer threshold blocks. Week 10 tapers into race day.",
            "<b>Lighter weeks:</b> weeks 4 and 7 are a little easier on purpose, so your body "
            "can absorb the work.",
            "<b>Missed a workout?</b> Skip it and move on. Don't stack two hard days back to "
            "back to make up for it. Missed a whole week? Repeat the last week you finished.",
        ],
        "weeks_title": "The 10-week schedule",
        "weeks": [
            ("Base", [("Monday", "25 min easy (E)"),
                      ("Wednesday", "25 min easy (E), then 4 x 20 sec strides (R), full recovery between"),
                      ("Friday", "25 min easy (E)"),
                      ("Sunday", "35 min continuous easy (E)")]),
            ("Base", [("Monday", "28 min easy (E)"),
                      ("Wednesday", "25 min easy (E), then 6 x 20 sec strides (R)"),
                      ("Friday", "28 min easy (E)"),
                      ("Sunday", "40 min continuous easy (E)")]),
            ("Base", [("Monday", "30 min easy (E)"),
                      ("Wednesday", "28 min easy (E), then 6 x 20 sec strides (R)"),
                      ("Friday", "30 min easy (E)"),
                      ("Sunday", "45 min continuous easy (E)")]),
            ("Form (lighter week)", [("Monday", "25 min easy (E)"),
                      ("Wednesday", f"{WU}, 6 x 30 sec at repetition (R) pace with 90 sec easy jog or walk recovery, {CD}"),
                      ("Friday", "25 min easy (E), then 4 x 20 sec strides (R)"),
                      ("Sunday", "40 min continuous easy (E)")]),
            ("Form", [("Monday", "30 min easy (E)"),
                      ("Wednesday", f"{WU}, 8 x 30 sec at repetition (R) pace with 90 sec easy jog or walk recovery, {CD}"),
                      ("Friday", "30 min easy (E)"),
                      ("Sunday", "48 min continuous easy (E)")]),
            ("Threshold intro", [("Monday", "30 min easy (E)"),
                      ("Wednesday", f"{WU}, 3 x 5 min at threshold (T) pace with 1 min easy jog, {CD}"),
                      ("Friday", "30 min easy (E), then 6 x 20 sec strides (R)"),
                      ("Sunday", "50 min continuous easy (E)")]),
            ("Threshold (lighter week)", [("Monday", "28 min easy (E)"),
                      ("Wednesday", f"{WU}, 4 x 5 min at threshold (T) pace with 1 min easy jog, {CD}"),
                      ("Friday", "28 min easy (E)"),
                      ("Sunday", "45 min continuous easy (E)")]),
            ("Intervals intro", [("Monday", "32 min easy (E)"),
                      ("Wednesday", f"{WU}, 4 x 3 min at interval (I) pace with 2 min easy jog, {CD}"),
                      ("Friday", "30 min easy (E), then 6 x 20 sec strides (R)"),
                      ("Sunday", "55 min continuous easy (E)")]),
            ("Race-specific", [("Monday", "30 min easy (E)"),
                      ("Wednesday", f"{WU}, 2 x 10 min at threshold (T) pace with 2 min easy jog, {CD}"),
                      ("Friday", "30 min easy (E)"),
                      ("Sunday", "50 min continuous easy (E)")]),
            ("Taper &amp; race", [("Monday", "25 min easy (E)"),
                      ("Wednesday", f"{WU}, 4 x 2 min at goal 10K effort with 2 min easy jog, {CD}"),
                      ("Friday", "20 min easy (E), then 4 x 20 sec strides (R). Rest Saturday."),
                      ("Sunday", "Race day: 10K. Enjoy it.")]),
        ],
        "closing_title": "Race-day pacing",
        "closing": ("Start slower than feels right. Run the first two miles at an effort that "
                    "feels almost too easy, settle in through the middle, and save your push for "
                    "the last mile. A 10K is long enough that a fast start costs you more than "
                    "it gains."),
    },
    {
        "file": "assets/intermediate-10k-training-plan.pdf",
        "label": "INTERMEDIATE 10K",
        "eyebrow": "INTERMEDIATE · 12 WEEKS · 5 DAYS/WEEK",
        "title": "Intermediate 10K Training Plan",
        "dek": ("For runners who have finished a 10K and want to race it faster. You should be "
                "running 4-5 days a week, about 3 hours in total, with a long run close to an "
                "hour. The plan follows the four-phase approach used by coach Jack Daniels: "
                "build a base, add speed, take on the hardest aerobic work, then sharpen."),
        "pace_intro": ("Easy running is still most of your week. The two workout days only work "
                       "if you arrive at them fresh, and that depends on keeping everything else "
                       "genuinely easy. Each faster pace has one job, so run it at the pace "
                       "given, not faster."),
        "paces": [
            ("Easy (E)", "Conversational, roughly 5-6 out of 10. Used for easy days, the long "
                         "run, warm-ups, cool-downs and recovery jogs."),
            ("Threshold (T)", "\"Comfortably hard,\" roughly 7-8 out of 10. About the pace you "
                              "could race for an hour. Used for steady tempo runs and cruise "
                              "intervals."),
            ("10K pace", "Your goal 10K race pace, a little faster than threshold. Used in the "
                         "last few weeks so race pace feels familiar."),
            ("Interval (I)", "Hard, roughly 9 out of 10, close to current 5K race pace. Used in "
                             "repeats of about 3-5 minutes to build aerobic power."),
            ("Repetition (R)", "About current mile race pace. Fast but relaxed, with full "
                               "recovery. Used for short repeats and strides to build speed "
                               "and economy."),
        ],
        "how_intro": ("The days below are a suggested spacing. The key is two quality days "
                      "(Tuesday and Friday) with easy running or rest between them, a rest day "
                      "before the Sunday long run, and no two hard days in a row."),
        "how": [
            "<b>5 runs per week:</b> easy runs on Monday and Wednesday, workouts on Tuesday and "
            "Friday, and a long easy run on Sunday. Rest or cross-train Thursday and Saturday.",
            "<b>Track distances:</b> workouts in meters assume a 400m track (1000m is 2.5 laps, "
            "1 mile is about 4 laps). A GPS watch on a flat route works too.",
            "<b>Recoveries:</b> \"jog\" means slow, easy jogging, not standing still, unless it "
            "says full recovery.",
            "<b>Strides:</b> 15-20 second relaxed accelerations at R pace with full recovery.",
            "<b>Phases:</b> Weeks 1-3 build your base. Weeks 4-6 add repetition speed and "
            "threshold work. Weeks 7-9 are the hardest, with intervals and threshold. Weeks "
            "10-12 shift to threshold and race pace, then taper.",
            "<b>Lighter weeks:</b> weeks 6 and 9 back off a little on purpose.",
            "<b>Missed a workout?</b> Skip it and keep going. Never squeeze two quality days "
            "together to catch up.",
        ],
        "weeks_title": "The 12-week schedule",
        "weeks": [
            ("Base", [("Monday", "35 min easy (E)"),
                      ("Tuesday", "40 min easy (E), then 6 x 20 sec strides (R)"),
                      ("Wednesday", "35 min easy (E)"),
                      ("Friday", "40 min easy (E), then 6 x 20 sec strides (R)"),
                      ("Sunday", "60 min long run, easy (E)")]),
            ("Base", [("Monday", "40 min easy (E)"),
                      ("Tuesday", "40 min easy (E), then 8 x 20 sec strides (R)"),
                      ("Wednesday", "35 min easy (E)"),
                      ("Friday", "45 min easy (E), then 8 x 20 sec strides (R)"),
                      ("Sunday", "65 min long run, easy (E)")]),
            ("Base", [("Monday", "40 min easy (E)"),
                      ("Tuesday", "45 min easy (E), then 8 x 20 sec strides (R)"),
                      ("Wednesday", "40 min easy (E)"),
                      ("Friday", "45 min easy (E), then 8 x 20 sec strides (R)"),
                      ("Sunday", "70 min long run, easy (E)")]),
            ("Speed &amp; threshold", [("Monday", "40 min easy (E)"),
                      ("Tuesday", f"{WU15}, 8 x 200m at repetition (R) pace with 200m easy jog, {CD}"),
                      ("Wednesday", "40 min easy (E)"),
                      ("Friday", f"{WU15}, 3 x 6 min at threshold (T) pace with 1 min easy jog, {CD}"),
                      ("Sunday", "70 min long run, easy (E)")]),
            ("Speed &amp; threshold", [("Monday", "40 min easy (E)"),
                      ("Tuesday", f"{WU15}, 2 sets of 6 x 200m at R pace with 200m jog, 400m easy jog between sets, {CD}"),
                      ("Wednesday", "40 min easy (E)"),
                      ("Friday", f"{WU15}, 4 x 6 min at threshold (T) pace with 1 min easy jog, {CD}"),
                      ("Sunday", "75 min long run, easy (E)")]),
            ("Speed (lighter week)", [("Monday", "35 min easy (E)"),
                      ("Tuesday", f"{WU15}, 6 x 400m at repetition (R) pace with 400m easy jog, {CD}"),
                      ("Wednesday", "35 min easy (E)"),
                      ("Friday", f"{WU15}, 20 min steady at threshold (T) pace, {CD}"),
                      ("Sunday", "65 min long run, easy (E)")]),
            ("Intervals", [("Monday", "40 min easy (E)"),
                      ("Tuesday", f"{WU15}, 5 x 800m at interval (I) pace with 2 min easy jog, {CD}"),
                      ("Wednesday", "40 min easy (E)"),
                      ("Friday", f"{WU15}, 3 x 1 mile at threshold (T) pace with 1 min easy jog, {CD}"),
                      ("Sunday", "75 min long run, easy (E)")]),
            ("Intervals", [("Monday", "40 min easy (E)"),
                      ("Tuesday", f"{WU15}, 4 x 1000m at interval (I) pace with 3 min easy jog, {CD}"),
                      ("Wednesday", "40 min easy (E)"),
                      ("Friday", f"{WU15}, 4 x 1 mile at threshold (T) pace with 1 min easy jog, {CD}"),
                      ("Sunday", "80 min long run, easy (E)")]),
            ("Intervals (lighter week)", [("Monday", "35 min easy (E)"),
                      ("Tuesday", f"{WU15}, 3 x 1200m at interval (I) pace with 3 min easy jog, {CD}"),
                      ("Wednesday", "35 min easy (E)"),
                      ("Friday", f"{WU15}, 20 min steady at threshold (T) pace, {CD}"),
                      ("Sunday", "70 min long run, easy (E)")]),
            ("Race-specific", [("Monday", "40 min easy (E)"),
                      ("Tuesday", f"{WU15}, 3 x 1 mile at threshold (T) pace with 1 min jog, then 4 x 200m at R pace with 200m jog, {CD}"),
                      ("Wednesday", "40 min easy (E)"),
                      ("Friday", f"{WU15}, 3 x 2000m at goal 10K pace with 2 min easy jog, {CD}"),
                      ("Sunday", "75 min long run, easy (E)")]),
            ("Race-specific", [("Monday", "40 min easy (E)"),
                      ("Tuesday", f"{WU15}, 2 x 2 miles at threshold (T) pace with 2 min easy jog, {CD}"),
                      ("Wednesday", "35 min easy (E)"),
                      ("Friday", f"{WU15}, 4 x 1000m at goal 10K pace with 90 sec jog, then 4 x 200m at R pace with 200m jog, {CD}"),
                      ("Sunday", "65 min long run, easy (E)")]),
            ("Taper &amp; race", [("Monday", "30 min easy (E)"),
                      ("Tuesday", f"{WU15}, 2 x 1 mile at threshold (T) pace with 2 min jog, then 4 x 200m at R pace with 200m jog, {CD}"),
                      ("Wednesday", "30 min easy (E)"),
                      ("Friday", "20 min easy (E), then 4 x 20 sec strides (R). Rest Saturday."),
                      ("Sunday", "Race day: 10K. Trust the work.")]),
        ],
        "closing_title": "Race-day pacing",
        "closing": ("Aim for even splits. Run the first mile a few seconds slower than goal pace, "
                    "lock into goal pace through the middle, and only push once you reach the "
                    "last mile or so. The threshold and 10K-pace sessions in weeks 10-11 are your "
                    "best guide to what goal pace should feel like."),
    },
]


def build(p):
    doc = SimpleDocTemplate(p["file"], pagesize=letter, leftMargin=MARGIN,
                            rightMargin=MARGIN, topMargin=0.95 * inch,
                            bottomMargin=0.8 * inch, title=p["title"],
                            author="OriginRunner")
    f = [Paragraph(p["eyebrow"], S["eyebrow"]),
         Paragraph(p["title"], S["title"]),
         Paragraph(p["dek"], S["dek"]),
         Paragraph("Your training paces", S["h2"])]
    f += callout(p["pace_intro"])
    f.append(pace_table(p["paces"]))
    f.append(Paragraph(
        "Want exact numbers? Enter a recent race time in our free training pace calculator at "
        f"<b>{CALC_URL}</b> to get your personal paces. No recent race? Run by effort for now. "
        "The descriptions above work fine.", S["note"]))
    f.append(Spacer(1, 10))
    f.append(Paragraph("How this plan works", S["h2"]))
    f += callout(p["how_intro"])
    for line in p["how"]:
        f.append(Paragraph(line, S["body"]))
    f.append(Paragraph(
        "<b>Before you start:</b> if you have a health condition, an injury, or haven't been "
        "active lately, check with your doctor first. Sharp or worsening pain is a reason to "
        "stop and rest, not to push through.", S["body"]))
    f.append(Spacer(1, 6))
    f.append(Paragraph(p["weeks_title"], S["h2"]))
    for i, (name, days) in enumerate(p["weeks"], 1):
        f.append(week_table(i, name, days))
    f.append(KeepTogether([
        Paragraph(p["closing_title"], S["h2"]),
        Paragraph(p["closing"], S["body"]),
        Paragraph("This is OriginRunner's own plan, built on the published training principles "
                  "of coach Jack Daniels (the VDOT pace system). It is not affiliated with or "
                  "endorsed by him.", S["small"]),
    ]))
    hf = header_footer(p["label"])
    doc.build(f, onFirstPage=hf, onLaterPages=hf)
    print("wrote", p["file"])


if __name__ == "__main__":
    for plan in PLANS:
        build(plan)
