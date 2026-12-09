#!/usr/bin/env python3
"""Classify a support CSV locally. Use --help for usage."""

import argparse
import csv
import re
from collections import Counter
from pathlib import Path


# More specific requests precede broad terms such as certificate and course.
INTENT_RULES = {
    'stop_messages': (
        r"\bstop\b.{0,28}\b(?:emailing|messaging) me\b|"
        r"\bstop\b.{0,28}\bmarketing team\b.{0,32}\bcontacting me\b|"
        r"\bremove me from\b.{0,38}\b(?:lists?|marketing|broadcasts?)\b|"
        r'\b(?:unsubscribe|opt(?: my number)? out|remove my number|mat bhej\w*|message karna band karo)\b'
        r'|\bstop(?: sending)? (?:me )?(?:\w+ ){0,4}(?:messages|updates|notifications|alerts|reminders|links|promos)\b'
        r"|\b(?:don't|do not|no longer)\s+(?:want|send|contact|wish to hear|need)\b.{0,65}"
        r'\b(?:messages|notifications|alerts|updates|whatsapp|promos|batches|notices|reminders)\b'
        r'|\b(?:take|remove|delete|drop)\b.{0,30}\b(?:off|from)\b.{0,35}\b(?:list|campaign|broadcast|announcements|digest)\b'
        r'|\b(?:reminders? nahi bhejna|number list se hata do|bhejna band (?:karo|kijiye)|offers nahi chahiye)\b'
        r'|\b(?:messages?|texts?|reminders?)\b.{0,35}\b(?:band karo|nahi bhej\w*|nahi aane chahiye)\b'
        r'|\b(?:no more|turn off|block|end my subscription to)\b.{0,30}'
        r'\b(?:messages|notifications|updates|alerts|notices|texts)\b'
        r'|\b(?:promo|marketing) bot\b.{0,25}\bleave me alone\b'
        r'|\btake\b.{0,32}\b(?:promotional|marketing) (?:messages|texts) off\b'
        r'|^(?:(?:hi|hello(?: sir)?|sir|bhai|urgent|please help|pls reply)[,!.]*\s+)?'
        r'stop(?:\s+(?:pls|please|thanks|asap))?[\s.!?]*$'
    ),
    'payment_failed': (
        r"\b(?:transfer|charge)\b.{0,65}\b(?:merchant|order)\b.{0,24}\bunpaid\b|"
        r"\bawaiting approval\b.{0,30}\b(?:upi|payment|transaction)\b|"
        r"\b(?:card|wallet|bank)\b.{0,24}\bcharged\b.{0,32}\b(?:gateway|checkout)\b.{0,24}\bclosed\b|"
        r"\b(?:qr transfer|gpay|upi)\b.{0,65}\b(?:no order|never created an order)\b|"
        r"\b(?:502|503|504)\b.{0,20}\b(?:checkout|payment|gateway)\b|"
        r"\border status\b.{0,24}\b(?:unpaid|declined)\b|"
        r"\bupi\b.{0,62}\bawaiting approval\b|"
        r'\b(?:payment|transaction|checkout|gateway|upi collect|upi transfer|card charge)\b.{0,45}\b'
        r"(?:fail(?:ed|ure)?|pending|(?:returned )?decline[ds]?|reject(?:ed)?|unsuccessful|never went through|didn't go through"
        r'|time(?:d out|out)|try again|closed on its own|expired|error(?:ed)?|froze|bounced|unpaid|awaiting approval|never got confirmed'
        r'|awaiting confirmation|did not complete|never finished|not confirmed)\b'
        r'|\b(?:fail(?:ed|ure)?|pending|declined|unsuccessful)\s+(?:payment|transaction|attempts?)\b'
        r'|\b(?:gpay|upi|payment|transaction)\b.{0,30}\bprocessing\b'
        r'|\bno successful (?:transaction|payment)\b'
        r'|\b(?:error|declined)\b.{0,24}\b(?:on (?:the )?)?(?:payment page|card payment)\b'
        r'|\b(?:checkout|gateway)\b.{0,25}\b(?:502|503|504)\b'
        r'|\bdebit entry\b.{0,55}\bno order\b'
        r'|\b(?:checkout|screen|gateway)\b.{0,12}\b(?:froze|crashed|timed out)\b.{0,18}\b(?:payment|card|upi)\b'
        r'|\border\b.{0,15}\bpending\b.{0,45}\b(?:transfer|debit|charged)\b'
    ),
    'refund_request': (
        r'\b(?:refund\w*|reimburse\w*|return my money|money back|paise wapas|cancel my order)\b|\b(?:reclaim my money|enrol+l?ment be undone|credit sent to my account)\b'
        r'|\b(?:amount|payment|fee|fees|paise|paisa|money|jo pay kiya)\b.{0,22}'
        r'\b(?:wapas|back|returned(?! declined)|credited back|lauta\w*|laut sakti)\b'
        r'|\b(?:amount|course fee|money i paid|rs \d+)\b.{0,24}\b(?:back|returned)\b'
        r'|\b(?:reverse|undo|cancel|return)\b.{0,32}\b(?:purchase|charge|transaction|enrolment|enrollment)\b'
        r'|\b(?:purchase|course charge)\b.{0,20}\brevers(?:e|ed)\b'
        r'|\bgive back what i (?:paid|spent)\b|\brecover\b.{0,15}\b(?:fee|charge|amount paid)\b'
        r'|\breturn\b.{0,22}\bamount i paid\b'
    ),
    'job_guarantee_question': (
        r"\b(?:hired|getting hired)\b.{0,55}\b(?:promise|assurance|guarantee)\b|"
        r"\b(?:place|refer) (?:people|students)\b.{0,25}\b(?:compan(?:y|ies)|employers?)\b|"
        r"\bguarantee\b.{0,20}\bfull[- ]time role\b|"
        r"\b(?:candidate|student|graduate)s? sent to employers\b|"
        r"\b(?:hired|hire me)\b.{0,35}\bguarantee\b|"
        r"\b(?:arrange for me to work|students? start paid work)\b|"
        r'\b(?:placements?|jobs?|internships?|naukri|employment guaranteed|guaranteed employment'
        r'|get placed|joining letter|offer letter|find me work|hiring opportunity|hiring partners'
        r'|paid work experience|referred to employers|recruits me|start\w* working after graduating)\b'
        r'|\b(?:recruiters?|employers?|compan(?:y|ies)|hiring managers|hr)\b.{0,45}'
        r'\b(?:reach out|contact|call|hire|interview|shortlist)\b'
        r'|\bcompany call karegi\b|\b(?:place|refer) me\b.{0,25}\b(?:company|employer)\b'
        r'|\b(?:guarantee\w*|assur\w*|promise|arrange)\b.{0,40}'
        r'\b(?:interviews?|position|role in|employment)\b'
        r'|\binterviews?\b.{0,20}\b(?:guarantee\w*|assur\w*|promise)\b'
        r'|\bfind\b.{0,24}\bemployer\b'
        r'|\b(?:full[- ]time role|position|employment)\b.{0,20}\bguaranteed\b'
        r'|\bconnect\b.{0,28}\bhiring managers\b'
        r'|\bemployment\b.{0,15}\b(?:assured|promised)\b'
        r'|\b(?:set up|schedule|organize)\b.{0,18}\binterviews?\b'
    ),
    'login_issue': (
        r"\b(?:code delivery|authentication code|verification code)\b.{0,30}\b(?:old number|number i no longer have)\b|"
        r"\b(?:don't have|lost) the (?:mobile|phone|number)\b.{0,42}\b(?:profile|account|get back in)\b|"
        r"\bnumber verify nahi ho raha\b|"
        r"\b(?:can't|cannot) identify my account\b|"
        r'\b(?:log[ -]?in|logs?[ -]?out|sign[ -]?in|signed out|otp|password|reset (?:email|link)|user not found'
        r'|credentials? (?:are |is )?invalid|invalid credentials|verification (?:code|pin)|account verification'
        r'|passcode|locked out|authentication app|(?:security )?code expir\w*|number verify karne|authentication (?:link|code))\b'
        r"|\b(?:can't|cannot|unable to)\b.{0,20}\b(?:enter|get into|access)\b.{0,15}\b(?:account|profile)\b"
        r'|\b(?:number|mobile|phone|email)\b.{0,18}\bverification\b'
        r'|\b(?:verify my number|account open nahi ho raha|profile mein nahi ja pa raha)\b'
        r"|\bcan't get in\b.{0,35}\b(?:mobile|phone) number\b"
        r'|\b(?:email|number)\b.{0,25}\bmy account\b.{0,20}\bget in\b'
        r'|\bsecurity code\b.{0,25}\b(?:nahi|missing|never arrived)\b'
        r'|\b(?:unverified|not verified)\b.{0,22}\baccount\b'
        r'|\brefuses? my credentials\b'
    ),
    'price_question': (
        r"\bpay separately\b.{0,24}\b(?:units?|courses?|modules?)\b|"
        r"\b(?:what|how much)\b.{0,26}\b(?:actually have to pay|would i have to pay)\b|"
        r"(?:\brs\s*|₹\s*)[\d,]+\s+cover\b|"
        r'\b(?:prices?(?!\s+shows?\s+paid)|pricing|fees?|discount\w*|emi|mehenga|cost|coupons?|instal+l?ments?'
        r'|(?:promotional|promo) voucher|payable amount|cash[- ]?back deal|concession)\b'
        r'|\b(?:kitne ka|charges kitne|kharcha kitna|lagat kitni|pay monthly|pay[- ]later|lower rate|cheaper (?:rate|offer|price)'
        r'|koi (?:promo|offer)|what you charge|how much (?:is it|do you charge)|what do i owe'
        r'|rate per class|current rate|final amount)\b'
        r"|\bwhat(?:'s| is) the (?:charge|rate|total)\b"
        r'|\b(?:can i pay|can i split|spread out)\b.{0,42}\b(?:half|months?|monthly|payments|rest|parts)\b'
        r'|\bwhat do you charge\b|\bis rs [\d,]+ the amount\b'
    ),
    'certificate_not_received': (
        r"\b(?:typo|spelling|name)\b.{0,25}\bdocument\b.{0,40}\b(?:finished|completed) the (?:training|course)\b|"
        r"\bpassed\b.{0,50}\b(?:get|receive) the credential\b|"
        r'\b(?:certificates?|completion (?:pdf|document|proof|credential)|award pdf)\b'
        r'|\b(?:credential|award)\b.{0,25}\b(?:missing|absent|not visible)\b'
        r'|\bproof that i finished\b'
        r"|\b(?:complete|passed)\b.{0,35}\b(?:haven't received the credential|award is not visible)\b"
        r'|\bpassed\b.{0,35}\b(?:exam|test)\b.{0,35}\bpdf\b'
        r'|\bfix the name on the document\b.{0,40}\bcompleted the course\b'
        r'|\bpassed\b.{0,45}\bdownloadable proof\b'
        r'|\bpassed the (?:test|exam)\b.{0,26}\bdownload\b.{0,28}\bmissing\b'
        r'|\bdocument to prove\b.{0,32}\bcompleted the (?:training|course)\b'
    ),
    'course_access': (
        r"\b(?:modules?|chapters?|lessons?)\b.{0,42}\b(?:unavailable|will not play)\b|"
        r"\bredeemed\b.{0,22}\bseat\b.{0,35}\bno classes\b|"
        r"\bpaid for lessons\b.{0,25}\bonly a preview\b|"
        r"\b(?:my )?batch is gone\b|\bno playback button\b.{0,25}\blecture\b|"
        r'\b(?:purchased (?:courses?|classes?)|access nahi mila|course nahi khula|course khul nahi raha'
        r'|locked|padlock|audio missing|no audio|cannot find the classroom)\b'
        r'|\b(?:course|lessons?|module|chapter|materials|class (?:content|materials?)|batch)\b.{0,20}'
        r"\b(?:won't open|not opening|(?:is )?missing|doesn't show up|unavailable|inaccessible|vanished|empty hai)\b"
        r'|\b(?:videos?|player|lectures?|lessons?)\b.{0,35}'
        r'\b(?:black|blank|freez(?:e|es|ing)|buffering|not loading|aren.t loading|download is disabled|without sound)\b'
        r'|\b(?:lessons?|course|training|chapter)\b.{0,42}'
        r'\b(?:disappeared|without sound|redirect to the course catalogue|kicking me out to the catalogue'
        r'|gayab ho gaye|open nahi ho(?:ta| raha))\b'
        r'|\b(?:playback freezes|buy it again|app mein dikh hi nahi raha|nothing purchased|open button does nothing)\b'
        r'|\b(?:sent to the catalogue|classes disappeared|course show nahi ho raha)\b'
        r'|\b(?:bought|paid for|enrolled in) the (?:batch|class|course)\b.{0,44}\btakes me to the store\b'
        r"|\b(?:where|find)\b.{0,35}\b(?:course link|class i enrolled|course i paid for)\b"
        r'|\b(?:payment succeeded|payment confirmed)\b.{0,45}\basks me to subscribe\b'
        r"|\blecture clips aren't playing\b"
    ),
}
COMPILED_RULES = {intent: re.compile(pattern) for intent, pattern in INTENT_RULES.items()}
DEBIT = re.compile(r'\b(?:paisa kat gaya|paise kat gaye|amount deducted|money debited|amount debited)\b')
SUCCESS = re.compile(
    r'\b(?:(?:payment|transaction) (?:was )?(?:successful|succeeded|completed|confirmed)|payment ho gaya|receipt (?:was |is )?confirmed)\b'
)

PAYMENT_CHECK = (
    'First, check the payment status in the payment records. If successful, '
    'confirm course_access and investigate the locked course. If failed or pending, '
    'assign payment_failed and reply based on the verified status. If status cannot '
    'be verified, keep the label provisional and hold any reply that assumes an outcome.'
)

# These ten reviewed drafts belong to specific rows in the hiring-task CSV.
# The expected wording must also match so reused IDs cannot inherit a draft.
DRAFTS = {
    'M001': ('price kya hai spoken english', 'Spoken English course ki fee Rs 249 hai.'),
    'M002': ('do you give placement guarantee', 'We do not guarantee a job, placement, or internship. The course helps you build skills, practise them, and earn a certificate after passing the final test.'),
    'M004': ('mat bhejo message baar baar', 'Aapko unsubscribe kar diya gaya hai.'),
    'M005': ('test pass kiya, certificate kab milega', 'Final test pass karne ke 24 ghante ke andar certificate issue hota hai. Agar 24 ghante ho gaye hain, please course ka naam aur test pass karne ka time share kijiye.'),
    'M006': ('otp nahi aa raha login ke liye', 'Login OTP issue check karne ke liye please apna registered mobile number aur app par dikh raha error share kijiye. OTP share mat kijiye.'),
    'M012': ('refund process kya hai? 3 din pehle', 'Purchase ke 7 din ke andar full refund mil sakta hai agar aapne 30% se kam course dekha hai. Please order ID aur kitna course dekha hai share kijiye. Agar refund eligibility meet nahi hoti, hum course switch offer kar sakte hain.'),
    'M018': ('payment failed but money debited', 'The debited amount will be automatically reversed within 5–7 working days. Please share your UPI transaction ID.'),
    'M024': ('emi option hai kya 1499', 'Data Analytics Pro ki fee Rs 1,499 hai. Is course ke liye EMI available nahi hai.'),
    'M049': ('certificate download link not working', 'Please share the course name and the error shown when you open the certificate link so we can check.'),
    'M061': ('module 3 locked even after payment', 'Please course ka naam aur order ID share kijiye, taaki hum check kar sakein ki module 3 locked kyun dikh raha hai.'),
}


def classify(message):
    normalized = ' '.join(message.casefold().replace('’', "'").split())
    matches = [intent for intent, pattern in COMPILED_RULES.items() if pattern.search(normalized)]
    if not matches:
        return '', '', 'Ask a human support agent to choose the closest allowed intent.'
    primary = matches[0]
    if primary == 'course_access' and DEBIT.search(normalized) and not SUCCESS.search(normalized):
        return primary, 'payment_failed', PAYMENT_CHECK
    if primary == 'payment_failed' and 'refund_request' in matches:
        return primary, 'refund_request', 'Verify checkout status and whether the student is asking to cancel an existing purchase.'
    return primary, '', ''


def write_csv(path, columns, rows):
    with path.open('w', encoding='utf-8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    script_folder = Path(__file__).resolve().parent
    parser.add_argument(
        'input', type=Path, nargs='?', default=script_folder.parent / 'support_messages_200.csv',
        help='CSV with message_id and message columns (default: the original CSV in Downloads)',
    )
    parser.add_argument(
        'output', type=Path, nargs='?', default=script_folder / 'output_200.csv',
        help='Three-column output CSV (default: output_200.csv beside the script)',
    )
    parser.add_argument('--review', type=Path, help='Optional review CSV with original text and candidate labels')
    parser.add_argument('--with-task-drafts', action='store_true', help='Include ten reviewed drafts for the hiring dataset')
    args = parser.parse_args()

    paths = [path.resolve() for path in (args.input, args.output, args.review) if path is not None]
    if len(set(paths)) != len(paths):
        parser.error('Input, output, and review must be different files.')

    with args.input.open(encoding='utf-8-sig', newline='') as file:
        reader = csv.DictReader(file)
        columns = reader.fieldnames or []
        if not {'message_id', 'message'} <= set(columns):
            parser.error('Input CSV must have message_id and message columns.')
        rows = list(reader)
    ids = [row['message_id'] for row in rows]
    if not ids or not all(i and i.strip() for i in ids) or len(set(ids)) != len(ids):
        parser.error('Input must have unique, nonempty message IDs.')

    submission = []
    review = []
    unresolved = []
    drafted_intents = set()
    for row in rows:
        message_id = row['message_id']
        message = row['message'] or ''
        primary, secondary, suggestion = classify(message)
        review.append(dict(row, primary_intent=primary, secondary_intent=secondary,
                           human_support_suggestion=suggestion))
        if not primary:
            unresolved.append(message_id)

        reply = ''
        if args.with_task_drafts and message_id in DRAFTS:
            expected_text, reply = DRAFTS[message_id]
            if expected_text not in message.casefold():
                parser.error(f'Task draft text does not match {message_id}.')
            drafted_intents.add(primary)
        submission.append(dict(message_id=message_id, intent=primary, draft_reply=reply))

    if args.review:
        review_columns = ['primary_intent', 'secondary_intent', 'human_support_suggestion']
        write_csv(args.review, list(dict.fromkeys(columns + review_columns)), review)
    if unresolved:
        parser.error('Human label needed for: ' + ', '.join(unresolved))
    if args.with_task_drafts:
        replies = [row['draft_reply'] for row in submission if row['draft_reply']]
        if len(replies) != 10 or drafted_intents != set(INTENT_RULES) or any(len(reply.split()) >= 60 for reply in replies):
            parser.error('Expected ten replies under 60 words covering all eight intents.')

    write_csv(args.output, ['message_id', 'intent', 'draft_reply'], submission)
    print(f'Classified {len(submission)} messages.')
    print(dict(Counter(row['intent'] for row in submission)))
    print(f"Flagged {sum(bool(row['human_support_suggestion']) for row in review)} for review.")


if __name__ == '__main__':
    main()
