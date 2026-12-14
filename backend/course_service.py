import random
import uuid
from datetime import datetime, timezone

from backend import firebase_service


COURSE_ID = "scamsense-cyber-awareness"
COURSE_TITLE = "ScamSense – Cyber Scam Awareness Course"
PASSING_SCORE = 80
QUIZ_SIZE = 10
POINTS_PER_ANSWER = 10


def _lesson(lesson_id, title, objectives, sections):
    return {
        "id": lesson_id,
        "title": title,
        "objectives": objectives,
        "sections": sections,
    }


def _section(heading, paragraphs, example=None, tips=None):
    return {
        "heading": heading,
        "paragraphs": paragraphs,
        "example": example,
        "tips": tips or [],
    }


COURSE_MODULES = [
    {
        "id": "introduction",
        "number": 0,
        "title": "Introduction to Cyber Scam Awareness",
        "description": "Understand how online scams work, why they succeed, and how to respond safely.",
        "estimatedMinutes": 12,
        "quiz": False,
        "lessons": [
            _lesson("intro-basics", "What online scams are", [
                "Describe an online scam and its common goals.",
                "Recognize how trust and urgency can be misused.",
            ], [
                _section("A scam is a deceptive request", [
                    "Online scams use messages, calls, websites, social platforms, or apps to trick someone into sending money, sharing sensitive information, or giving access to an account or device.",
                    "Scams can imitate real organizations or people. A familiar logo, caller name, or profile picture is not proof that a message is genuine.",
                ]),
                _section("Why people are targeted", [
                    "Scammers exploit ordinary human responses: concern for family, hope for a reward, respect for authority, fear of a penalty, or the wish to solve a problem quickly.",
                    "A convincing story is not enough to establish identity. Verify the request using contact details you find independently.",
                ]),
            ]),
            _lesson("intro-tactics", "How manipulation works", [
                "Identify common pressure tactics.",
                "Pause when a request creates urgency or secrecy.",
            ], [
                _section("Common tactics", [
                    "A scammer may create urgency, impersonate authority, offer an unexpected reward, or ask you to keep a conversation secret. Some build trust over time before asking for money.",
                    "A request to bypass normal procedures, install remote-access software, or share an OTP is a strong reason to stop and verify.",
                ], "A caller says your account will be frozen in ten minutes unless you read out a one-time code. End the call and contact the bank using its official app or the number on your card."),
                _section("Warning signs", [
                    "Look for unexpected payment requests, unusual links, mismatched sender details, requests for credentials, and pressure to act before checking.",
                    "Spelling and grammar can be clues, but polished writing does not prove that a message is legitimate.",
                ]),
            ]),
            _lesson("intro-response", "Stay safe and respond", [
                "Use independent verification and protect account credentials.",
                "Know practical first steps after a suspicious contact.",
            ], [
                _section("Safer habits", [
                    "Use unique passwords and multi-factor authentication. Never share an OTP, password, UPI PIN, or card PIN with a caller or message sender.",
                    "Open official apps yourself instead of following unexpected links. Keep your device and apps updated.",
                ]),
                _section("If something has happened", [
                    "Stop communicating with the suspected scammer. Contact your bank or service provider through its official channel and secure affected accounts.",
                    "In India, report cybercrime through the official cybercrime.gov.in portal. For suspected financial cyber fraud, call 1930 promptly. ScamSense does not automatically forward reports to authorities.",
                ]),
            ]),
        ],
    },
    {
        "id": "financial-upi",
        "number": 1,
        "title": "Financial Fraud and UPI Scams",
        "description": "Recognize payment requests, QR-code tricks, fake refunds, and false payment confirmations.",
        "estimatedMinutes": 15,
        "quiz": True,
        "lessons": [
            _lesson("upi-how-it-works", "UPI payments and common tricks", [
                "Distinguish receiving money from authorizing a payment.",
                "Recognize fake collect requests and refund claims.",
            ], [
                _section("A payment request is not a payment received", [
                    "A UPI collect request asks you to authorize money leaving your account. Read the amount and recipient in your payment app before approving anything.",
                    "You do not need to enter a UPI PIN to receive money. A PIN authorizes a debit from your account.",
                ], "A buyer says they are sending you money and asks you to scan a QR code and enter your PIN. Scanning and approving may authorize a payment to them."),
                _section("Fake confirmations and refunds", [
                    "Screenshots and SMS messages can be edited or spoofed. Check the transaction inside your own bank or payment app.",
                    "A refund normally does not require sharing an OTP, installing an app, or approving an unexpected collect request.",
                ]),
            ]),
            _lesson("upi-scenarios", "QR codes and payment scenarios", [
                "Verify the recipient and purpose before scanning or approving.",
                "Spot pressure tactics in marketplace and refund interactions.",
            ], [
                _section("QR-code safety", [
                    "A QR code can encode a payment destination or other link. Scanning it does not establish who receives money.",
                    "Check the payee name and amount displayed by your official payment app. Cancel if the details do not match what you intended.",
                ]),
                _section("Marketplace example", [
                    "A stranger may pose as a buyer, courier, or support agent and claim that a small verification payment is needed. A request to pay to receive funds is a warning sign.",
                ], "You sell a chair online. The buyer sends a collect request and says it is needed to release payment. Do not approve it; use the marketplace's normal payment process."),
            ]),
            _lesson("upi-protect", "Prevention and recovery", [
                "Protect UPI credentials and verify transactions independently.",
                "Take prompt steps after an unauthorized transfer.",
            ], [
                _section("Protect your money", [
                    "Never disclose your UPI PIN, card PIN, password, or OTP. Do not install remote-control apps at a stranger's request.",
                    "Set transaction alerts and review debits in your bank app. Do not rely on a payer's screenshot.",
                ]),
                _section("If money is lost", [
                    "Contact your bank or payment provider immediately through its official app or published number. Ask them to secure the account and record the complaint reference.",
                    "For suspected financial cyber fraud in India, call 1930 promptly and submit the details at cybercrime.gov.in. Preserve messages and transaction references.",
                ]),
            ]),
        ],
    },
    {
        "id": "bank-phishing",
        "number": 2,
        "title": "Bank Phishing and KYC Scams",
        "description": "Identify fake bank alerts, KYC threats, suspicious sites, and credential theft.",
        "estimatedMinutes": 14,
        "quiz": True,
        "lessons": [
            _lesson("phishing-basics", "Phishing and fake bank messages", [
                "Explain how phishing steals credentials.",
                "Verify bank alerts without using their links.",
            ], [
                _section("What phishing does", [
                    "Phishing impersonates a trusted organization to persuade you to visit a lookalike site, disclose credentials, or approve an action.",
                    "A message can display a bank name or logo while coming from an unrelated sender. Treat unexpected links cautiously.",
                ]),
                _section("Verify independently", [
                    "Open the bank app you already use, type the known website address yourself, or call the number printed on your card.",
                    "Do not reply with passwords, full card details, PINs, or OTPs. A bank should not ask you to disclose an OTP over a call or message.",
                ], "A text says your card will be blocked today and links to a site with an unfamiliar address. Do not sign in through the link; check the bank app directly."),
            ]),
            _lesson("kyc-links", "KYC and suspicious websites", [
                "Recognize KYC urgency and fake verification pages.",
                "Inspect a link without entering private information.",
            ], [
                _section("KYC pressure", [
                    "Scammers may claim that KYC is incomplete and threaten immediate suspension to rush you into sharing account details or a code.",
                    "If an update is genuinely needed, navigate to the official bank app or contact the bank through a known channel.",
                ]),
                _section("Lookalike websites", [
                    "A padlock only indicates an encrypted connection; it does not prove that a website belongs to your bank.",
                    "Check the complete domain carefully. Avoid shortened or unexpected links and never use a search ad or caller-provided number as your only verification.",
                ]),
            ]),
            _lesson("bank-recovery", "Protecting accounts", [
                "Use safe account practices and respond quickly to suspected compromise.",
            ], [
                _section("Prevention", [
                    "Use the bank's official application, a unique password, and transaction notifications. Never share an OTP, PIN, or password with anyone.",
                    "Do not allow a caller to control your device or screen while you use banking services.",
                ]),
                _section("If details were shared", [
                    "Call the bank using its official number to block or secure affected access, change exposed credentials through the official app, and review transactions.",
                    "Report suspected cybercrime through the official channels in your country. In India, financial cyber fraud can be reported promptly at 1930 and cybercrime.gov.in.",
                ]),
            ]),
        ],
    },
    {
        "id": "government-impersonation",
        "number": 3,
        "title": "Government Impersonation Scams",
        "description": "Handle fake officials, legal threats, and fraudulent government verification requests.",
        "estimatedMinutes": 12,
        "quiz": True,
        "lessons": [
            _lesson("official-impersonation", "Fake officials and notices", [
                "Identify pressure tactics used by impersonators.",
                "Verify an official notice independently.",
            ], [
                _section("Impersonation tactics", [
                    "A caller or message may claim to be from a police department, court, tax agency, or other public office and threaten arrest, fines, or loss of benefits.",
                    "Caller ID, uniforms on video, seals, and document images can be faked. Urgency does not prove authority.",
                ]),
                _section("Independent verification", [
                    "Do not use the contact details in a threatening message. Find the department's official website or contact office independently.",
                    "A demand to transfer money to avoid immediate arrest or to keep the matter secret is a major warning sign.",
                ], "Someone says a parcel is linked to a crime and demands payment over a video call. Stop the call and verify through the agency's official contact channel."),
            ]),
            _lesson("fraudulent-requests", "Payments and personal data", [
                "Distinguish legitimate procedures from suspicious money demands.",
                "Protect identity documents and verification codes.",
            ], [
                _section("Unusual payment demands", [
                    "Be cautious of demands for gift cards, cryptocurrency, personal-account transfers, or a 'refundable deposit' to resolve a government matter.",
                    "Do not share OTPs, passwords, banking PINs, or identity documents through an unsolicited call or chat.",
                ]),
                _section("Realistic checks", [
                    "Pause and ask for the official reference number, then verify it with the relevant office using a contact source you found independently.",
                    "A professional tone or official-looking letterhead cannot establish that the sender is genuine.",
                ]),
            ]),
            _lesson("government-response", "Prevention and reporting", [
                "Preserve evidence and seek help through official channels.",
            ], [
                _section("If contacted", [
                    "Do not make a payment or install an app while being pressured. End the conversation and consult someone you trust.",
                    "Keep the phone number, message, email headers where available, and payment details. Avoid forwarding sensitive identity data publicly.",
                ]),
                _section("If you paid or shared data", [
                    "Contact your bank if money or financial credentials are involved. Report the incident to the appropriate official authority.",
                    "In India, the cybercrime.gov.in portal accepts cybercrime reports; call 1930 promptly for suspected financial cyber fraud. ScamSense is not an authority and does not submit reports for you.",
                ]),
            ]),
        ],
    },
    {
        "id": "fake-customer-care",
        "number": 4,
        "title": "Fake Customer Care Scams",
        "description": "Find genuine support channels and avoid fake refund and remote-assistance offers.",
        "estimatedMinutes": 12,
        "quiz": True,
        "lessons": [
            _lesson("fake-support", "Finding genuine customer support", [
                "Recognize fake support listings and unsolicited helpers.",
                "Find contact details from an official source.",
            ], [
                _section("How fake support appears", [
                    "Fraudulent support numbers may be posted in search results, comments, forums, or social media profiles. A high search ranking is not proof of legitimacy.",
                    "Scammers may contact you first after you post a complaint and claim they can resolve it quickly.",
                ]),
                _section("Verify the channel", [
                    "Use the provider's official app, the address printed on a bill or card, or the provider's independently located website.",
                    "Do not trust a number supplied by an unsolicited caller or a random comment.",
                ], "A social media account offers an instant refund and sends you to a messaging app. Find the company's support option from its official app instead."),
            ]),
            _lesson("refund-tricks", "Fake refunds and remote access", [
                "Recognize payment reversals that ask you to approve a debit.",
                "Understand the risks of remote-access tools.",
            ], [
                _section("Refund deception", [
                    "A refund does not require you to disclose an OTP or UPI PIN. Check any credit inside your own bank or payment app.",
                    "A request to scan a QR code, approve a collect request, or pay a 'release fee' to receive a refund is suspicious.",
                ]),
                _section("Remote access", [
                    "A support agent asking you to install a screen-sharing or remote-control app can view sensitive activity or operate the device.",
                    "Never open banking apps or reveal codes while a stranger can view or control your screen.",
                ]),
            ]),
            _lesson("support-safety", "Safe support and recovery", [
                "Keep control of your device and escalate suspected fraud.",
            ], [
                _section("Safer support", [
                    "You should be able to describe an issue without sharing your password, OTP, PIN, or allowing a stranger to control your device.",
                    "End the interaction when a representative demands secrecy or bypasses normal support steps.",
                ]),
                _section("After a suspicious session", [
                    "Disconnect remote access, uninstall tools you did not intend to use, and contact your bank from a different trusted device if credentials may be exposed.",
                    "Change affected passwords and report financial loss promptly to your bank and the official cybercrime channel.",
                ]),
            ]),
        ],
    },
    {
        "id": "screen-sharing",
        "number": 5,
        "title": "Screen-Sharing and Remote Access Scams",
        "description": "Learn how remote-control tools can expose OTPs, banking activity, and private information.",
        "estimatedMinutes": 12,
        "quiz": True,
        "lessons": [
            _lesson("remote-access-risks", "What remote access can expose", [
                "Distinguish ordinary support from device-control access.",
                "Identify information visible during screen sharing.",
            ], [
                _section("Screen sharing versus control", [
                    "Some tools show your screen; others can also control the device. Even view-only sharing can expose notifications, account names, and one-time codes.",
                    "A stranger who can watch your screen may guide you into approving a payment without directly knowing your PIN.",
                ]),
                _section("Common pretexts", [
                    "Scammers may pose as technical support, a bank employee, a buyer, or a refund agent and claim an app is needed to help you.",
                    "An unsolicited request to install remote-access software is not a safe way to verify a payment or refund.",
                ], "A caller asks you to install a support app, then open your banking app to confirm a refund. Stop; do not share or display financial credentials."),
            ]),
            _lesson("remote-otp", "OTP and payment theft", [
                "Understand how screen visibility can enable account takeover.",
                "Reject requests to share or enter sensitive codes under guidance.",
            ], [
                _section("Why codes are sensitive", [
                    "An OTP can authorize a login, password reset, or transaction. Treat it as secret even if the caller claims to be helping you.",
                    "A scammer can watch you enter a code or direct you to approve a transfer. Never follow payment instructions from an unverified person.",
                ]),
                _section("Warning signs", [
                    "Pressure to keep a call open, turn off security settings, share a screen, install an APK, or approve an unexpected request should end the interaction.",
                ]),
            ]),
            _lesson("remote-prevention", "Prevention and response", [
                "Remove unwanted access and secure exposed accounts.",
            ], [
                _section("Prevention", [
                    "Install apps only from trusted sources and grant accessibility or screen-sharing permissions only when you understand the purpose.",
                    "Do not use remote-access sessions while logging into financial accounts or handling sensitive information.",
                ]),
                _section("If access was granted", [
                    "End the session, disconnect the device from the network if control continues, uninstall the untrusted app, and use a trusted device to change exposed credentials.",
                    "Contact your bank immediately about suspicious transactions. In India, promptly call 1930 for financial cyber fraud and report through cybercrime.gov.in.",
                ]),
            ]),
        ],
    },
    {
        "id": "romance-parcel-sextortion",
        "number": 6,
        "title": "Romance, Parcel and Sextortion Scams",
        "description": "Spot emotional manipulation, fake delivery charges, and threats involving intimate material.",
        "estimatedMinutes": 14,
        "quiz": True,
        "lessons": [
            _lesson("romance-scams", "Online relationship scams", [
                "Recognize trust-building followed by financial pressure.",
                "Verify identities and avoid rushed transfers.",
            ], [
                _section("Trust followed by a request", [
                    "A scammer may build a relationship over time, avoid meeting or video verification, then describe an emergency or investment opportunity requiring money.",
                    "The emotional connection can feel real. A request for secrecy or repeated urgent payments deserves independent review.",
                ]),
                _section("Pause and verify", [
                    "Do not send money, cryptocurrency, gift cards, or identity documents to someone whose identity and circumstances you cannot independently confirm.",
                    "Talk with a trusted person and use a separate, reliable source to check claims.",
                ], "An online partner says they are stranded and needs a transfer today, but asks you not to tell anyone. Pause and seek trusted advice before acting."),
            ]),
            _lesson("parcel-scams", "Fake parcel and delivery messages", [
                "Identify false delivery fees and address-update links.",
                "Check a parcel through the carrier's real tracking channel.",
            ], [
                _section("Delivery lures", [
                    "A text may claim that a parcel is held due to a small customs, redelivery, or address fee. The link can lead to a credential or card-stealing site.",
                    "Small fees can be used to collect card information or recurring payments.",
                ]),
                _section("Verify tracking", [
                    "If you expect a parcel, enter the tracking number in the carrier's official app or website that you locate independently.",
                    "Do not provide card details or identity information through an unexpected SMS link.",
                ]),
            ]),
            _lesson("sextortion-safety", "Sextortion and blackmail", [
                "Respond safely to threats and preserve evidence.",
                "Avoid payments that encourage repeated extortion.",
            ], [
                _section("Threats and coercion", [
                    "A blackmailer may threaten to publish private images or conversations unless paid. Paying does not guarantee deletion or silence.",
                    "Do not send additional images, codes, money, or personal details under pressure.",
                ]),
                _section("Get support", [
                    "Preserve relevant messages and account details, block and report the account where safe, and reach out to a trusted person or appropriate support service.",
                    "If there is immediate danger, contact local emergency services. Report online abuse through the appropriate official channel; do not share intimate content publicly.",
                ]),
            ]),
        ],
    },
    {
        "id": "online-safety",
        "number": 7,
        "title": "General Online Safety and Scam Prevention",
        "description": "Build everyday habits for passwords, privacy, safer browsing, and reporting.",
        "estimatedMinutes": 13,
        "quiz": True,
        "lessons": [
            _lesson("password-otp-safety", "Passwords, OTPs and account security", [
                "Use unique passwords and multi-factor authentication.",
                "Keep OTPs and financial PINs private.",
            ], [
                _section("Account basics", [
                    "Use a unique, long password for each important account, ideally stored in a reputable password manager. Enable multi-factor authentication where available.",
                    "An OTP, UPI PIN, password, or card PIN is a credential. Never read it to a caller or enter it because an unsolicited message says to do so.",
                ]),
                _section("Recovery safety", [
                    "Use official account recovery pages and keep recovery email and phone details current. Be cautious of anyone offering to recover an account for a fee.",
                ]),
            ]),
            _lesson("safe-browsing", "Safer browsing and social privacy", [
                "Verify websites and app sources.",
                "Limit what public posts reveal about you.",
            ], [
                _section("Web and app checks", [
                    "A padlock does not prove that a site is authentic. Check the domain and navigate through a known bookmark or official app.",
                    "Install apps from trusted stores, review requested permissions, and keep software updated.",
                ]),
                _section("Social media privacy", [
                    "Limit public personal details that could help someone impersonate you or guess account recovery answers.",
                    "Be cautious with unexpected friend requests, investment tips, giveaways, and requests to move a conversation to a private channel.",
                ]),
            ]),
            _lesson("report-and-recover", "Recognize, report and recover", [
                "Take a pause-and-verify approach to suspicious messages.",
                "Know where to report and how to secure accounts after a loss.",
            ], [
                _section("A simple verification routine", [
                    "Stop before clicking, paying, or sharing information. Check the sender and request through a separate official channel.",
                    "Ask someone you trust to review a high-pressure request. Scammers rely on rushed and isolated decisions.",
                ]),
                _section("Reporting and recovery", [
                    "Save relevant messages and transaction references. Contact the affected provider or bank using its official channel.",
                    "In India, report cybercrime at cybercrime.gov.in; call 1930 promptly for suspected financial cyber fraud. ScamSense provides an internal report option but does not automatically forward reports to government authorities.",
                ]),
            ]),
        ],
    },
]


def _q(prompt, correct, wrong, explanation):
    return {
        "prompt": prompt,
        "correct": correct,
        "wrong": wrong,
        "explanation": explanation,
    }


QUESTION_BANKS = {
    "financial-upi": [
        _q("A buyer asks you to approve a UPI collect request to receive their payment. What is safest?", "Decline it and use the marketplace's normal payment process.", ["Approve it because the buyer says it is a credit.", "Share your UPI PIN so the buyer can verify you.", "Scan another QR code sent by the buyer."], "A collect request can authorize money leaving your account; it is not proof of an incoming payment."),
        _q("What does entering a UPI PIN normally authorize?", "A debit or payment from your account.", ["A credit into your account without any other action.", "A refund that cannot be reversed.", "Verification of the caller's identity."], "A UPI PIN authorizes a payment or debit. You do not need it just to receive money."),
        _q("A stranger sends a screenshot showing that they paid you. What should you do?", "Check the transaction in your own bank or payment app.", ["Ship the item because screenshots are official.", "Click the screenshot's payment link.", "Send a small amount back to confirm."], "Screenshots can be edited; verify the credit in your own account."),
        _q("A QR code is sent with instructions to scan it to receive a refund. What is the warning sign?", "Scanning may lead to a payment or unsafe link rather than a refund.", ["QR codes always prove the sender is a business.", "Refunds require a UPI PIN by law.", "A refund can only be received through a QR code."], "Check the payee and amount in your own app; do not approve an unexpected payment."),
        _q("A payment app shows a different recipient name than the one you intended. What should you do?", "Cancel and verify the payee independently.", ["Proceed because the amount is small.", "Enter your PIN and dispute it later.", "Ask the recipient to send an OTP."], "Verify the payee and amount before authorizing a transfer."),
        _q("A caller says you must share an OTP to stop a UPI transaction. What is safest?", "Do not share it; contact your bank through an official channel.", ["Read it out if the caller knows your name.", "Send it by text instead of voice.", "Share only the first half."], "An OTP is a secret credential. An unsolicited caller should not receive it."),
        _q("A seller is told to pay a 'release fee' before a refund can be credited. What should they do?", "Stop and verify with the provider using its official app or website.", ["Pay if the fee is described as refundable.", "Share card details to confirm the refund.", "Install a remote support app."], "Unexpected fees and credential requests are common refund scam tactics."),
        _q("Which is the safest way to verify an incoming payment?", "Open your own bank or payment app and check the transaction.", ["Rely on an SMS forwarded by the payer.", "Trust a caller's screen share.", "Accept a payment screenshot as final proof."], "Use your own trusted account view, not evidence supplied by the other party."),
        _q("A QR code recipient and amount are visible before payment. What should you check?", "That both match the person and amount you intend to pay.", ["Only that the QR image looks professional.", "Whether the sender is pressuring you.", "Whether the QR code has a brand logo."], "The recipient and amount shown in your payment app are the key details to verify."),
        _q("What should you do after an unauthorized UPI debit in India?", "Contact your bank promptly and call 1930; report through cybercrime.gov.in.", ["Wait several days to see whether it reverses.", "Send the scammer another payment for a refund.", "Post your PIN publicly to warn others."], "Prompt bank contact and official cybercrime reporting can help limit harm."),
        _q("A buyer says a collect request is how they will send you money. How should you respond?", "Decline it and ask for a standard payment that you can verify.", ["Approve it and check later.", "Share your OTP to complete the credit.", "Enter your PIN only after the buyer leaves."], "A collect request asks you to authorize a debit, not receive a credit."),
        _q("Which detail should remain private even when a caller claims to be bank support?", "Your UPI PIN and one-time verification codes.", ["The bank's public website address.", "The amount of a transaction already completed.", "The public customer-support number."], "Never share a PIN, password, or OTP with a caller."),
        _q("A friend sends a message from a new number asking for money urgently. What should you do?", "Call your friend on a number you already know before sending anything.", ["Transfer immediately because the name looks familiar.", "Ask the new number to send an OTP.", "Share your banking password to confirm the request."], "Impersonation accounts can copy names and photos; verify through a known channel."),
        _q("A payment app shows a debit but the receiver says they did not get it. What is safest?", "Check the transaction status in your own app and contact the provider officially.", ["Pay again immediately without checking.", "Share your OTP with the receiver.", "Use a link the receiver sends to reverse it."], "Verify the transaction status before taking action or retrying a payment."),
        _q("A caller promises to reverse a UPI payment if you install an app. What is the risk?", "The app may expose or give control of your device to the caller.", ["It guarantees an instant refund.", "It makes your PIN public automatically.", "It proves that the caller is a bank employee."], "Unverified remote-access tools can expose banking information and actions."),
        _q("Which payment action should you take only after checking the recipient and amount?", "Entering your UPI PIN to authorize a payment.", ["Opening a public bank website.", "Reading a public safety notice.", "Checking a transaction receipt in your app."], "The PIN confirms a debit, so verify all details first."),
    ],
    "bank-phishing": [
        _q("A text threatens account closure and links to a KYC page. What should you do?", "Open your bank's official app or contact it using a known number.", ["Sign in through the link before it expires.", "Reply with your OTP to keep the account open.", "Forward the link to coworkers to test it."], "Verify an urgent bank claim through a separate official channel."),
        _q("Does a padlock icon prove that a banking website is genuine?", "No; it only indicates an encrypted connection.", ["Yes; every encrypted site belongs to a bank.", "Yes, if the page has the bank logo.", "Only if the site asks for an OTP."], "Encryption does not establish who operates the website."),
        _q("An unexpected caller asks you to read out an OTP to verify your account. What is safest?", "Do not disclose it; end the call and contact the bank independently.", ["Share it if the caller knows your account name.", "Share it only after asking the caller's employee number.", "Send it through a reply text."], "An OTP is secret and should not be disclosed to unsolicited callers."),
        _q("Which link is safest to use for a bank account check?", "The bank app you already use or a site address you type independently.", ["A shortened link in an unexpected SMS.", "A search advertisement selected under pressure.", "A URL dictated by an unknown caller."], "Navigate independently instead of following unexpected links."),
        _q("A message has perfect spelling and a bank logo. Is it necessarily genuine?", "No; logos and polished writing can be copied.", ["Yes; scammers always make spelling mistakes.", "Yes, if it arrives during business hours.", "Only if the sender name includes 'bank'."], "Appearance and writing quality do not verify a sender."),
        _q("A page asks for your bank password and PIN after an urgent KYC alert. What is the safest response?", "Close it and verify the alert through the official bank channel.", ["Enter the details if the page uses HTTPS.", "Use a password you do not use elsewhere.", "Ask the page's chat agent to confirm."], "Never enter credentials into an unexpected link; verify independently."),
        _q("How should you check whether a KYC update is genuinely needed?", "Open the bank's official app or call a number from your card.", ["Use the link in the warning message.", "Call the number in the SMS footer.", "Ask the message sender for proof."], "Use a contact channel you locate independently."),
        _q("What is a common phishing goal?", "Stealing login credentials or persuading you to authorize an action.", ["Improving your bank's app security.", "Sending a guaranteed refund.", "Updating your phone's operating system."], "Phishing impersonates a trusted service to obtain credentials or action."),
        _q("What does a real bank need you to do with an OTP over a phone call?", "You should not disclose the OTP to a caller.", ["Read it aloud for account verification.", "Send it to an agent's personal phone.", "Post it in a support chat."], "Treat OTPs as private authentication credentials."),
        _q("You entered credentials on a suspected fake bank page. What next?", "Contact the bank through an official channel and secure the account promptly.", ["Wait until a debit appears.", "Use the same link to change your password.", "Delete the message and take no action."], "Promptly notify the bank and change exposed credentials through its official app."),
        _q("A bank message says 'act now or be arrested.' What feature is most suspicious?", "Threatening urgency used to prevent independent verification.", ["A clear account statement.", "A link to a known app store.", "A routine transaction receipt."], "Threats and urgency are pressure tactics, not proof of authority."),
        _q("How can you check a site's real address safely?", "Inspect the full domain and navigate from a known bookmark or official app.", ["Look only for the bank's logo.", "Trust the first search result.", "Check whether the page uses the bank's colors."], "Domain verification and independent navigation are safer than visual branding."),
        _q("A caller says your SIM will be disconnected unless you install a banking verification app. What should you do?", "End the call and contact your mobile provider or bank using official details.", ["Install the app from the link.", "Share an OTP to keep the number active.", "Allow remote access to your phone."], "Urgent threats and app-install requests should be verified independently."),
        _q("An email sender display name says 'Your Bank'. What does that establish?", "Only the displayed name; it does not prove the sender's identity.", ["That the message was sent by the bank.", "That every link is safe.", "That the bank has verified your password."], "Display names can be forged; verify the request through an official channel."),
        _q("A bank page opened from a text asks for your full card PIN. What is safest?", "Close it and contact the bank through its official app or known number.", ["Enter the PIN because the page has a padlock.", "Enter a different PIN to test the page.", "Send the PIN to the message sender."], "Do not enter sensitive credentials through an unexpected link."),
        _q("What should you do before approving a bank login or transaction notification?", "Check that you initiated the action and understand what it authorizes.", ["Approve every prompt to avoid account suspension.", "Ask an unknown caller which button to press.", "Share the approval code with support."], "Unexpected approvals may be account takeover or payment attempts."),
    ],
    "government-impersonation": [
        _q("A caller claiming to be police demands an immediate transfer to avoid arrest. What should you do?", "End the call and verify through the agency's official contact details.", ["Transfer the money to a temporary account.", "Keep the call secret and follow instructions.", "Share an OTP so the caller can verify you."], "Threats and unusual payment demands are strong impersonation warning signs."),
        _q("How should you verify a threatening government notice?", "Find the department's official website or contact office independently.", ["Use only the phone number in the notice.", "Trust the caller ID display.", "Pay a small fee to confirm it."], "Contact details in an unexpected message may be controlled by the scammer."),
        _q("A video caller shows an official-looking badge. Does that prove their identity?", "No; video, caller ID, and images can be faked.", ["Yes, if the video is clear.", "Yes, if they know your address.", "Only if they ask for a document."], "Visual appearance is not independent identity verification."),
        _q("Which request is a strong warning sign?", "Paying a 'fine' with gift cards or cryptocurrency.", ["Checking a public agency's official site.", "Asking for a written reference number.", "Calling a published office number."], "Unusual payment methods and private transfers are suspicious."),
        _q("An official-sounding caller says not to tell family or your bank. What should you do?", "Pause, end the call, and ask a trusted person for help.", ["Keep the secret to protect the investigation.", "Transfer money before the deadline.", "Install an app they provide."], "Secrecy and isolation are common manipulation tactics."),
        _q("A message requests an OTP to verify your government benefits. What is safest?", "Do not share it; verify the request through the official agency.", ["Send it if the message has a seal.", "Share it only by voice.", "Reply with your identity number too."], "Do not disclose OTPs through unsolicited messages or calls."),
        _q("A caller supplies a reference number and a phone number to resolve a case. How should you check it?", "Look up the agency's contact independently and ask about the reference.", ["Call the supplied number immediately.", "Pay a verification fee.", "Send identity documents over chat."], "Use a channel not controlled by the incoming message."),
        _q("What should you preserve after a suspected impersonation scam?", "Messages, numbers, payment details, and reference information.", ["Only the scammer's profile picture.", "Your passwords in a public post.", "Nothing, because the call has ended."], "Evidence can support bank and official reports."),
        _q("A text claims a benefit will disappear unless you click a short link. What is safest?", "Check eligibility using the agency's official site or office.", ["Enter your bank details in the link.", "Forward the message to a contact.", "Pay a small processing fee."], "Verify benefit information through an independently found official channel."),
        _q("If a fake official received your bank details, what is a useful first step?", "Contact your bank through its official channel and secure access.", ["Wait for them to call again.", "Send another document to clarify.", "Use the caller's remote support app."], "Secure potentially affected accounts promptly."),
        _q("Where can cybercrime be reported in India?", "The official cybercrime.gov.in portal; financial cyber fraud can also be reported promptly at 1930.", ["Only to a social-media account.", "Only to ScamSense, which forwards it automatically.", "A number supplied by the suspected caller."], "Use official reporting channels; ScamSense does not automatically forward reports."),
        _q("Does an official-looking letterhead prove a notice is authentic?", "No; document images and seals can be copied.", ["Yes, if it includes a QR code.", "Yes, if the notice uses legal language.", "Only if the caller repeats its contents."], "Verify notices independently rather than trusting their appearance."),
        _q("A caller claims an identity document is involved in a crime and asks for a video call. What is safest?", "End the call and contact the named agency using an independently found number.", ["Show your identity documents on camera.", "Pay a settlement fee during the call.", "Share your bank OTP to prove innocence."], "High-pressure identity and legal threats should be independently verified."),
        _q("A message offers a tax refund if you enter bank details at a supplied link. What should you do?", "Check the refund through the official tax agency website reached independently.", ["Enter details because refunds are common.", "Send a PIN to confirm the account.", "Pay a refundable verification fee."], "Unexpected refund links can be phishing; use an official channel."),
        _q("A supposed official asks you to keep your phone connected while transferring money. What is a warning sign?", "They may be directing and monitoring a fraudulent payment.", ["It confirms their department.", "It prevents an arrest.", "It is required for every government notice."], "Do not let an unverified caller control financial actions."),
        _q("You receive a legal notice by message with a QR code and an immediate payment demand. What is safest?", "Verify the notice with the relevant office through official contact details.", ["Scan and pay before the deadline.", "Share your OTP to request an extension.", "Forward it with your identity number."], "A QR code and official-looking text do not prove authenticity."),
    ],
    "fake-customer-care": [
        _q("Where is the safest place to find a company's support number?", "Its official app, bill, card, or independently located official website.", ["A random social-media comment.", "An unsolicited caller's text.", "The first number in a search ad without checking."], "Use a source you can independently verify."),
        _q("A caller offers a refund but asks for your UPI PIN. What should you do?", "End the interaction; do not share the PIN.", ["Share it to receive the credit.", "Enter it while screen sharing.", "Send only the last digits."], "A UPI PIN authorizes a debit and should never be shared."),
        _q("A stranger offers to resolve your issue if you install a remote-control app. What is safest?", "Decline and contact support through the provider's official channel.", ["Install it and open your bank app.", "Grant accessibility permissions.", "Share an OTP so they can test it."], "Unsolicited remote access can expose or control your device."),
        _q("A social-media support account asks you to move to a private chat and pay a release fee. What is the concern?", "The account and fee may be part of a fake refund or support scam.", ["Private chats verify company identity.", "A fee always confirms a refund.", "The request is safe if it uses a logo."], "Verify through official channels; unexpected fees are suspicious."),
        _q("How do you verify a refund?", "Check the credit in your own bank or payment app.", ["Trust a screenshot from the agent.", "Click a link the agent sent.", "Read an OTP to support."], "Verify the transaction directly in your own account."),
        _q("A support agent asks you to share your screen while logging in. What is safest?", "Do not share the screen during sensitive account activity.", ["Turn off notifications and continue.", "Display the OTP so support can help.", "Share only the banking screen."], "Screen sharing may expose credentials and one-time codes."),
        _q("A fake support number appears near the top of search results. What should you infer?", "Ranking alone does not establish that the number is genuine.", ["Search ranking guarantees official status.", "The number is official if repeated.", "The number is safe if answered quickly."], "Search results and advertisements can contain fraudulent listings."),
        _q("A customer-support agent asks for your password to troubleshoot. What should you do?", "Refuse and use a safe official support procedure.", ["Share it verbally but not in writing.", "Use a temporary OTP instead.", "Send it after the call."], "Passwords and authentication codes should remain private."),
        _q("What should you do if remote access was granted to a stranger?", "End access, remove the untrusted app, and secure accounts from a trusted device.", ["Keep the app in case they call back.", "Open banking to check the session.", "Send the agent a confirmation code."], "Disconnect access and secure accounts promptly."),
        _q("A real support page is reached through the provider's official app. Is that safer than an unsolicited number?", "Yes, because you navigated through a channel you already trust.", ["No, because apps never have support.", "No, unless the agent asks for an OTP.", "Only if the agent requests payment."], "Starting from a known official app reduces reliance on unverified contact details."),
        _q("A refund agent says to scan a QR code and approve a collect request. What should you do?", "Decline; verify the refund using the official provider channel.", ["Approve if the amount is small.", "Enter a PIN to receive the money.", "Send a second QR code."], "A collect request can authorize a debit, not a refund credit."),
        _q("What should a legitimate support interaction not require?", "Disclosing your OTP, PIN, or password to the representative.", ["A description of the issue.", "A public product model number.", "A support ticket reference."], "Secret authentication credentials should not be disclosed to support."),
        _q("A search result for customer care asks you to message a personal account. What should you do?", "Leave it and locate support from the company's official app or website.", ["Send your card number to confirm the account.", "Assume it is verified because it appeared in search.", "Install the app file they send."], "Search results and personal accounts can be impersonators."),
        _q("A support agent asks you to approve a 'test transaction' to fix a payment issue. What is safest?", "Do not approve it; contact the provider using a verified support channel.", ["Approve it if the agent promises a refund.", "Enter your PIN and wait for a reversal.", "Share the code shown on screen."], "A payment approval can move money; support should not ask for unexplained transactions."),
        _q("A caller asks you to disable screen locks so they can troubleshoot. What should you do?", "Decline and end the unverified remote-support interaction.", ["Disable them while opening your bank app.", "Share your unlock code with the caller.", "Leave the device unattended."], "Security controls should not be disabled for an unsolicited caller."),
        _q("A company support number is printed on your bill. Why can it be useful?", "It is a contact source you can verify independently of the incoming message.", ["It guarantees the current caller is genuine.", "It means you should share your OTP.", "It can reverse every transaction automatically."], "A known published contact helps you initiate a separate support interaction."),
    ],
    "screen-sharing": [
        _q("Why is screen sharing risky during online banking?", "It can expose notifications, account details, and one-time codes.", ["It automatically encrypts every payment.", "It prevents the viewer from seeing alerts.", "It proves the caller works for the bank."], "A viewer may see sensitive information even without direct device control."),
        _q("A caller asks you to install a remote-access app to receive a refund. What should you do?", "Decline and verify with the provider through its official channel.", ["Install it and open your payment app.", "Share your screen but hide the PIN.", "Approve any prompts they describe."], "A refund should not require an unsolicited remote-control session."),
        _q("Can a screen viewer steal a code without knowing your password?", "Yes; they may see an OTP or guide you to approve an action.", ["No; screen sharing hides all notifications.", "No, unless they hold your phone.", "Only if your phone is unlocked for a week."], "Visible codes and guided approvals can expose accounts."),
        _q("A support caller asks you to enable accessibility permissions for their app. What is the safe response?", "Do not grant it to an unverified caller; contact official support independently.", ["Grant it because it is a standard refund step.", "Grant it only while sharing your bank app.", "Send your PIN after enabling it."], "Accessibility permissions can enable extensive device interaction."),
        _q("What should you do while a stranger can view your device?", "Do not open financial accounts or display sensitive information.", ["Read OTPs aloud to confirm the session.", "Approve payment requests as instructed.", "Turn off transaction notifications."], "Remote viewing can expose private content and enable manipulation."),
        _q("What is a warning sign during a remote session?", "Pressure to stay on the call, reveal codes, or approve an unexpected payment.", ["A support ticket number.", "A request to describe an error message.", "A link to an independently verified help page."], "Urgent demands for secret codes or payment approvals are suspicious."),
        _q("After a suspicious remote-access session, from where should you change exposed passwords?", "From a trusted device after ending the untrusted session.", ["From the same session while the caller watches.", "By sending the new password to the caller.", "Only after a new OTP is shared."], "End the session and use a trusted device to secure exposed accounts."),
        _q("Does a caller's knowledge of your name prove they are legitimate?", "No; personal details can be obtained or guessed.", ["Yes, if they know your bank.", "Yes, if they know your city.", "Only if they know your phone model."], "Personal details do not independently verify identity."),
        _q("A remote-support app is unfamiliar and came from a link in a text. What should you do?", "Do not install it; use a trusted app store and official support channel.", ["Install it to check the publisher later.", "Grant all requested permissions.", "Open a banking app to test it."], "Unexpected links and unfamiliar remote apps create avoidable risk."),
        _q("What should you do if an unauthorized transfer occurred during a remote session?", "Contact your bank immediately and report through official cybercrime channels.", ["Pay the caller to reverse it.", "Keep the session open for evidence.", "Wait for the app company to call."], "Promptly secure the account and report the loss."),
        _q("Can a view-only screen share still be harmful?", "Yes; it may expose OTPs, notifications, and personal details.", ["No, only full control can expose information.", "No, screenshots cannot show codes.", "Only if the phone is offline."], "Viewing alone can reveal sensitive content."),
        _q("What is the safest response to a request to read an OTP while sharing your screen?", "Refuse, end the session, and verify through a known official channel.", ["Read it quickly before it expires.", "Show it but do not say it aloud.", "Send it in a private message."], "An OTP should remain private, regardless of the support pretext."),
        _q("A screen-sharing app displays your incoming banking notifications to a stranger. What should you do?", "End the session and secure exposed accounts from a trusted device.", ["Keep sharing while you delete notifications.", "Read the codes aloud to clear them.", "Approve prompts to stop the alerts."], "End exposure first, then protect accounts and credentials."),
        _q("Which permission deserves special caution when requested by an unknown support app?", "Accessibility or remote-control permission.", ["Permission to view a public help page.", "Permission to set the display brightness.", "Permission to read the app's public terms."], "Accessibility and control permissions may enable broad device access."),
        _q("A caller can see your screen but says they cannot control it. Should you open your bank app?", "No; visible information and codes can still be misused.", ["Yes, view-only access is always harmless.", "Yes, if notifications are silenced.", "Only if the caller promises not to record."], "Screen visibility alone can expose sensitive information."),
        _q("What is a safer way to get technical help with a device?", "Initiate support through a trusted provider channel and understand each requested permission.", ["Follow instructions from an unexpected caller.", "Install an app from a random text link.", "Share your lock-screen code in chat."], "Start from a known channel and avoid unnecessary control permissions."),
    ],
    "romance-parcel-sextortion": [
        _q("An online partner you have not independently verified asks for emergency money and secrecy. What is safest?", "Pause, do not transfer, and seek trusted advice.", ["Send money to prove you care.", "Borrow money and send it today.", "Share your bank login so they can explain."], "Urgency and secrecy around money are manipulation warning signs."),
        _q("How should you check an unexpected parcel-fee message?", "Enter the tracking number in the carrier's official app or site found independently.", ["Pay through the SMS link.", "Send card details to the sender.", "Call the number in the message only."], "Verify delivery information through a separately located official channel."),
        _q("A blackmailer threatens to publish intimate images unless paid. What is a safer response?", "Do not send more content or money; preserve evidence and seek trusted help.", ["Pay immediately because payment guarantees deletion.", "Send more images to negotiate.", "Post the content publicly first."], "Payment does not guarantee silence and may invite further demands."),
        _q("A new online contact repeatedly avoids verification but asks for investment funds. What should you do?", "Do not send money; verify independently and consult someone you trust.", ["Invest a small amount to test them.", "Share account credentials.", "Borrow money before the offer closes."], "Avoid financial decisions based on an unverified online relationship."),
        _q("A delivery text asks you to update your address through a shortened link. What is safest?", "Check with the carrier using its known official tracking channel.", ["Enter your card details to confirm.", "Install the linked delivery app.", "Reply with an identity document."], "Unexpected links can steal credentials or payment details."),
        _q("Why might a scammer ask for secrecy in a romance scam?", "Isolation can prevent the target from getting independent advice.", ["Secrecy proves a relationship is genuine.", "It reduces transaction fees.", "It verifies the sender's location."], "Secrecy can isolate a person and make pressure more effective."),
        _q("A parcel is held for a small customs fee, but you were not expecting a package. What should you do?", "Do not pay through the message; verify with the carrier independently.", ["Pay because the amount is small.", "Send an OTP to release it.", "Scan the link's QR code."], "Unexpected fees and links should be checked through an official channel."),
        _q("What should you do with messages from a sextortion threat?", "Preserve relevant evidence and use platform and official reporting options.", ["Delete everything before asking for help.", "Forward intimate images publicly.", "Pay a helper who promises guaranteed removal."], "Evidence may help reporting; avoid sharing private material further."),
        _q("A person says they are stranded abroad and need cryptocurrency today. What is the safest approach?", "Verify their identity and situation independently before considering any help.", ["Send crypto because it cannot be reversed.", "Share your wallet recovery phrase.", "Keep the request secret."], "Irreversible payments and urgency increase risk."),
        _q("What should you do if someone threatens immediate harm or there is immediate danger?", "Contact local emergency services and a trusted person.", ["Confront the person alone.", "Pay the threatener without getting help.", "Post your location publicly."], "Immediate safety comes first; contact appropriate local help."),
        _q("Where can a parcel's tracking number be checked safely?", "On the carrier's official app or website reached independently.", ["On the link in an unexpected text.", "In a stranger's screen-share session.", "By sending the number with your card details."], "Independent navigation avoids relying on the suspicious message."),
        _q("Does paying a sextortion demand ensure the blackmailer deletes the material?", "No; payment does not guarantee deletion and may lead to more demands.", ["Yes, if the amount is high.", "Yes, if payment uses cryptocurrency.", "Only if the threatener gives a receipt."], "There is no reliable guarantee that a blackmailer will stop after payment."),
        _q("A new online contact asks for a passport scan to book a surprise trip. What is safest?", "Do not send it until the person's identity and need are independently verified.", ["Send it because the offer sounds generous.", "Post it in the chat only temporarily.", "Share an OTP instead."], "Identity documents are sensitive and should not be sent under relationship pressure."),
        _q("A blackmailer gives you a short deadline to pay. What does the deadline do?", "It pressures you to act before seeking help or checking options.", ["It proves they have deleted the files.", "It guarantees the content is real.", "It makes a payment reversible."], "Urgency is used to impair careful decision-making."),
        _q("A courier fee link asks for full card details and an OTP. What should you do?", "Do not enter them; verify delivery through the carrier independently.", ["Enter the OTP to release the parcel.", "Send details to the sender by text.", "Pay because the amount is small."], "Unexpected links can steal card credentials and codes."),
        _q("What is a helpful response when a friend tells you about a romance scam?", "Listen without blame and help them verify, secure accounts, and report if needed.", ["Shame them for trusting someone.", "Tell them to pay once more to recover funds.", "Share their private messages publicly."], "Supportive help encourages safer next steps and preserves dignity."),
    ],
    "online-safety": [
        _q("What is a strong password practice?", "Use a unique, long password for each important account.", ["Reuse one memorable password everywhere.", "Include your birth date in every password.", "Send your password to a support agent."], "Unique passwords limit the impact of a compromised account."),
        _q("What should you do with an OTP received unexpectedly?", "Keep it private and investigate through the official service if concerned.", ["Read it to the caller who requested it.", "Post it so others can identify the sender.", "Use it on a link in the message."], "Unexpected OTPs should not be disclosed; check your account through official channels."),
        _q("Does HTTPS or a padlock prove that a website is trustworthy?", "No; it encrypts the connection but does not prove the site is genuine.", ["Yes, every HTTPS page is an official business.", "Yes, if there is a logo.", "Only if the page loads quickly."], "Check the domain and navigate independently."),
        _q("What is a safer way to reach an account recovery page?", "Use the official app or type a known address yourself.", ["Click a recovery link in an unsolicited message.", "Call a number supplied by a pop-up.", "Share credentials with an account-recovery helper."], "Use a trusted channel rather than an unexpected link."),
        _q("What can a password manager help you do?", "Create and store unique passwords for different accounts.", ["Verify every caller's identity.", "Make sharing OTPs safe.", "Guarantee that phishing links are harmless."], "A reputable password manager can help with unique credentials but does not eliminate all risks."),
        _q("An unfamiliar app requests accessibility access after a message link. What should you do?", "Do not grant it unless you independently verify the app and need.", ["Grant it to dismiss the warning.", "Open your bank app to test access.", "Share your PIN with the app maker."], "Permissions can expose or control sensitive device functions."),
        _q("What is a good response to an urgent message asking for payment?", "Pause and verify the sender and request through a separate channel.", ["Pay before checking to avoid a penalty.", "Reply with an OTP.", "Click the link while on a call."], "Independent verification disrupts urgency-based manipulation."),
        _q("A post says a prize is yours if you pay a processing fee and enter card details. What is safest?", "Do not provide payment details; verify the promotion from the official source.", ["Pay because the prize is guaranteed.", "Send a one-time code to claim it.", "Share the post with your contacts."], "Unexpected prizes that require fees or credentials are common scam lures."),
        _q("How should personal information be handled on social media?", "Limit public details that could help impersonation or account recovery attacks.", ["Publish recovery answers for convenience.", "Share your OTP with followers.", "Accept every account using a familiar photo."], "Less public information can reduce impersonation and targeting opportunities."),
        _q("Where can cybercrime be reported in India?", "At the official cybercrime.gov.in portal; call 1930 promptly for suspected financial cyber fraud.", ["Only through ScamSense, which automatically forwards it.", "Only by replying to the suspicious message.", "At a phone number provided by the suspected scammer."], "Use official channels; ScamSense does not automatically forward reports to government authorities."),
        _q("What should you do after entering a password on a suspected phishing page?", "Change it through the official service and secure affected accounts promptly.", ["Reuse it on other sites to check access.", "Send the new password to the page's support chat.", "Wait for a warning email."], "Change exposed credentials using a trusted route and review account activity."),
        _q("Why is multi-factor authentication useful?", "It adds a verification step beyond a password, though codes must still stay private.", ["It makes every link safe.", "It means a password can be reused everywhere.", "It allows support to request your OTP."], "MFA can improve account security, but an OTP remains sensitive."),
        _q("What should you do with a login approval notification you did not initiate?", "Deny it and secure the account through its official app or site.", ["Approve it to clear the notification.", "Send the code to a caller.", "Ignore repeated alerts forever."], "Unrequested approvals may indicate someone is attempting to access the account."),
        _q("Why should software and apps be updated?", "Updates can provide security fixes and reduce known risks.", ["Updates guarantee that all messages are genuine.", "Updates make OTP sharing safe.", "Updates verify a caller's identity."], "Updates help address software vulnerabilities but do not replace safe habits."),
        _q("A friend asks for gift cards after their account was apparently taken over. How should you verify?", "Contact them through a different known channel before acting.", ["Buy the cards because the profile is familiar.", "Send the card codes in chat.", "Ask the suspicious account to confirm its password."], "Compromised accounts can impersonate friends."),
        _q("What should you include in an official cybercrime report?", "Relevant message, contact, and transaction evidence, shared through the official portal.", ["Your passwords and PINs.", "A code sent to the suspected scammer.", "Unverified claims posted publicly."], "Preserve useful evidence but never include secret credentials."),
    ],
}


class InvalidCourseRequest(Exception):
    pass


class CourseModuleLocked(Exception):
    pass


class CourseAttemptNotFound(Exception):
    pass


def _module_by_id(module_id):
    return next((module for module in COURSE_MODULES if module["id"] == module_id), None)


def get_course():
    return {
        "courseId": COURSE_ID,
        "title": COURSE_TITLE,
        "introduction": "A practical, self-paced course for recognizing online scams, verifying suspicious requests, and taking safer next steps.",
        "modules": [
            {
                "id": module["id"],
                "number": module["number"],
                "title": module["title"],
                "description": module["description"],
                "estimatedMinutes": module["estimatedMinutes"],
                "lessonCount": len(module["lessons"]),
                "quiz": module["quiz"],
            }
            for module in COURSE_MODULES
        ],
    }


def _progress_ref(user_id):
    client, _ = firebase_service._firestore_client()
    return _progress_reference(client, user_id)


def _progress_reference(client, user_id):
    return (
        client.collection("users")
        .document(user_id)
        .collection("courseProgress")
        .document(COURSE_ID)
    )


def _new_progress():
    return {
        "courseId": COURSE_ID,
        "completedLessons": {},
        "learningCompleted": [],
        "attemptedQuestionIds": {},
        "quizResults": {},
        "knowledgePoints": 0,
        "currentModule": COURSE_MODULES[0]["id"],
        "completionDate": None,
    }


def _load_progress(user_id):
    snapshot = _progress_ref(user_id).get()
    data = snapshot.to_dict() if snapshot.exists else None
    progress = _new_progress()
    if isinstance(data, dict):
        progress.update(data)
    progress["completedLessons"] = progress.get("completedLessons") or {}
    progress["learningCompleted"] = progress.get("learningCompleted") or []
    progress["attemptedQuestionIds"] = progress.get("attemptedQuestionIds") or {}
    progress["quizResults"] = progress.get("quizResults") or {}
    progress["knowledgePoints"] = int(progress.get("knowledgePoints") or 0)
    return progress


def _module_unlocked(module, progress):
    if module["number"] == 0:
        return True
    previous_module = COURSE_MODULES[module["number"] - 1]
    if previous_module["number"] == 0:
        return previous_module["id"] in progress["learningCompleted"]
    previous_result = progress["quizResults"].get(previous_module["id"]) or {}
    return bool(previous_result.get("passed"))


def _current_module_id(progress):
    for module in COURSE_MODULES:
        if _module_state(module, progress)["status"] not in {"completed", "passed"}:
            return module["id"]
    return COURSE_MODULES[-1]["id"]


def _module_state(module, progress):
    result = progress["quizResults"].get(module["id"]) or {}
    unlocked = _module_unlocked(module, progress)
    learning_complete = module["id"] in progress["learningCompleted"]
    lessons = progress["completedLessons"].get(module["id"]) or []
    if not unlocked:
        status = "locked"
    elif not module["quiz"] and learning_complete:
        status = "completed"
    elif result.get("passed"):
        status = "passed"
    elif learning_complete and result.get("attempts", 0):
        status = "needs_improvement"
    elif learning_complete:
        status = "quiz_available"
    else:
        status = "in_progress"
    return {
        **{
            key: module[key]
            for key in ("id", "number", "title", "description", "estimatedMinutes", "quiz")
        },
        "lessonCount": len(module["lessons"]),
        "unlocked": unlocked,
        "completedLessonCount": len(set(lessons)),
        "completedLessonIds": sorted(set(lessons)),
        "learningCompleted": learning_complete,
        "status": status,
        "bestScore": result.get("bestScore"),
        "lastScore": result.get("lastScore"),
        "attempts": int(result.get("attempts") or 0),
        "passed": bool(result.get("passed")),
    }


def get_progress(user_id):
    progress = _load_progress(user_id)
    states = [_module_state(module, progress) for module in COURSE_MODULES]
    completed_modules = [
        state["id"]
        for state in states
        if state["status"] in {"completed", "passed"}
    ]
    passed_quizzes = [
        progress["quizResults"].get(module["id"], {}).get("bestScore")
        for module in COURSE_MODULES
        if module["quiz"]
        and progress["quizResults"].get(module["id"], {}).get("passed")
    ]
    complete = len(completed_modules) == len(COURSE_MODULES)
    current_module = next(
        (state["id"] for state in states if state["status"] not in {"completed", "passed"}),
        COURSE_MODULES[-1]["id"],
    )
    return {
        "courseId": COURSE_ID,
        "modules": states,
        "completedModules": completed_modules,
        "completedModuleCount": len(completed_modules),
        "remainingModules": len(COURSE_MODULES) - len(completed_modules),
        "progressPercent": round(100 * len(completed_modules) / len(COURSE_MODULES)),
        "knowledgePoints": progress["knowledgePoints"],
        "currentModule": current_module,
        "certificateEligible": complete,
        "completionDate": progress.get("completionDate") if complete else None,
        "overallQuizPerformance": (
            round(sum(passed_quizzes) / len(passed_quizzes))
            if passed_quizzes
            else 0
        ),
    }


def get_module(user_id, module_id):
    module = _module_by_id(module_id)
    if module is None:
        raise InvalidCourseRequest("This course module does not exist.")
    progress = _load_progress(user_id)
    if not _module_unlocked(module, progress):
        raise CourseModuleLocked("Complete the previous course module to unlock this one.")
    return {
        "id": module["id"],
        "number": module["number"],
        "title": module["title"],
        "description": module["description"],
        "estimatedMinutes": module["estimatedMinutes"],
        "quiz": module["quiz"],
        "lessons": module["lessons"],
    }


def complete_lesson(user_id, module_id, lesson_id):
    module = _module_by_id(module_id)
    if module is None:
        raise InvalidCourseRequest("This course module does not exist.")
    if not _module_unlocked(module, _load_progress(user_id)):
        raise CourseModuleLocked("Complete the previous course module to unlock this one.")
    if lesson_id not in {lesson["id"] for lesson in module["lessons"]}:
        raise InvalidCourseRequest("This lesson does not belong to the selected module.")
    progress = _load_progress(user_id)
    completed = set(progress["completedLessons"].get(module_id) or [])
    if lesson_id in completed:
        return get_progress(user_id)
    next_lesson = next(
        (lesson for lesson in module["lessons"] if lesson["id"] not in completed),
        None,
    )
    if next_lesson is not None and lesson_id != next_lesson["id"]:
        raise InvalidCourseRequest("Complete lessons in order to unlock the next lesson.")
    completed.add(lesson_id)
    progress["completedLessons"][module_id] = sorted(completed)
    _progress_ref(user_id).set(progress, merge=True)
    return get_progress(user_id)


def complete_learning(user_id, module_id):
    module = _module_by_id(module_id)
    if module is None:
        raise InvalidCourseRequest("This course module does not exist.")
    progress = _load_progress(user_id)
    if not _module_unlocked(module, progress):
        raise CourseModuleLocked("Complete the previous course module to unlock this one.")
    required = {lesson["id"] for lesson in module["lessons"]}
    completed = set(progress["completedLessons"].get(module_id) or [])
    if not required.issubset(completed):
        raise InvalidCourseRequest("Complete every lesson before marking this module complete.")
    progress["learningCompleted"] = sorted(
        set(progress["learningCompleted"]) | {module_id}
    )
    progress["currentModule"] = _current_module_id(progress)
    _progress_ref(user_id).set(progress, merge=True)
    return get_progress(user_id)


def _build_question(question_id, source):
    options = [
        {"id": f"{question_id}-option-{index}", "text": text}
        for index, text in enumerate([source["correct"], *source["wrong"]])
    ]
    correct_option_id = options[0]["id"]
    random.SystemRandom().shuffle(options)
    return {
        "id": question_id,
        "prompt": source["prompt"],
        "options": options,
        "correctOptionId": correct_option_id,
        "explanation": source["explanation"],
    }


def start_quiz(user_id, module_id):
    module = _module_by_id(module_id)
    if module is None or not module["quiz"]:
        raise InvalidCourseRequest("This module does not have a quiz.")
    progress = _load_progress(user_id)
    if not _module_unlocked(module, progress):
        raise CourseModuleLocked("Complete the previous module and pass its quiz to unlock this quiz.")
    if module_id not in progress["learningCompleted"]:
        raise InvalidCourseRequest("Complete all module lessons before starting its quiz.")
    pool = QUESTION_BANKS[module_id]
    if len(pool) < QUIZ_SIZE:
        raise RuntimeError(f"The question bank for {module_id} is too small.")
    seen = set(progress["attemptedQuestionIds"].get(module_id) or [])
    unseen = [index for index in range(len(pool)) if f"{module_id}-{index + 1}" not in seen]
    selected = random.SystemRandom().sample(unseen, min(QUIZ_SIZE, len(unseen)))
    if len(selected) < QUIZ_SIZE:
        remaining = [index for index in range(len(pool)) if index not in selected]
        selected.extend(random.SystemRandom().sample(remaining, QUIZ_SIZE - len(selected)))
    random.SystemRandom().shuffle(selected)
    questions = [
        _build_question(f"{module_id}-{index + 1}", pool[index])
        for index in selected
    ]
    attempt_id = uuid.uuid4().hex
    attempt_ref = _progress_ref(user_id).collection("attempts").document(attempt_id)
    attempt_ref.set(
        {
            "attemptId": attempt_id,
            "userId": user_id,
            "moduleId": module_id,
            "moduleName": module["title"],
            "questions": questions,
            "status": "in_progress",
            "createdAt": datetime.now(timezone.utc).isoformat(),
        }
    )
    progress["attemptedQuestionIds"][module_id] = sorted(seen | {
        question["id"] for question in questions
    })
    _progress_ref(user_id).set(progress, merge=True)
    public_questions = [
        {
            "id": question["id"],
            "prompt": question["prompt"],
            "options": question["options"],
        }
        for question in questions
    ]
    return {
        "attemptId": attempt_id,
        "moduleId": module_id,
        "moduleName": module["title"],
        "questionCount": len(public_questions),
        "questions": public_questions,
    }


def get_quiz_history(user_id):
    client, _ = firebase_service._firestore_client()
    attempts = (
        _progress_reference(client, user_id)
        .collection("attempts")
        .stream()
    )
    history = []
    for document in attempts:
        attempt = document.to_dict() or {}
        if attempt.get("status") != "submitted":
            continue
        if attempt.get("userId") not in (None, user_id):
            continue
        module = _module_by_id(attempt.get("moduleId"))
        result = attempt.get("result") or {}
        review = result.get("review") or attempt.get("review") or []
        questions = attempt.get("questions") or []
        answers = attempt.get("answers") or {}
        questions_by_id = {question.get("id"): question for question in questions}
        for item in review:
            question = questions_by_id.get(item.get("questionId"))
            if question is None or item.get("options"):
                continue
            selected_option_id = answers.get(question["id"])
            item["options"] = [
                {
                    **option,
                    "selected": option["id"] == selected_option_id,
                    "correct": option["id"] == question["correctOptionId"],
                }
                for option in question.get("options", [])
            ]
        history.append(
            {
                **result,
                "attemptId": attempt.get("attemptId") or document.id,
                "moduleId": attempt.get("moduleId"),
                "moduleName": (
                    attempt.get("moduleName")
                    or (module["title"] if module else "Course module")
                ),
                "attemptNumber": attempt.get("attemptNumber"),
                "submittedAt": attempt.get("submittedAt"),
                "questionCount": attempt.get("questionCount")
                or result.get("questionCount"),
                "correctCount": attempt.get("correctCount")
                if attempt.get("correctCount") is not None
                else result.get("correctCount"),
                "incorrectCount": attempt.get("incorrectCount")
                if attempt.get("incorrectCount") is not None
                else result.get("incorrectCount"),
                "score": attempt.get("score")
                if attempt.get("score") is not None
                else result.get("score"),
                "percentage": attempt.get("percentage")
                if attempt.get("percentage") is not None
                else result.get("percentage", result.get("score")),
                "passed": attempt.get("passed")
                if attempt.get("passed") is not None
                else result.get("passed"),
                "timeTakenSeconds": attempt.get("timeTakenSeconds"),
                "review": review,
            }
        )
    history.sort(key=lambda item: item.get("submittedAt") or "")
    attempts_by_module = {}
    for item in history:
        module_id = item.get("moduleId")
        current_attempt = item.get("attemptNumber")
        if not isinstance(current_attempt, int) or current_attempt < 1:
            current_attempt = attempts_by_module.get(module_id, 0) + 1
            item["attemptNumber"] = current_attempt
        attempts_by_module[module_id] = max(
            attempts_by_module.get(module_id, 0),
            current_attempt,
        )
    history.reverse()
    return {"attempts": history}


def submit_quiz(user_id, module_id, attempt_id, answers, diagnostic_callback=None):
    def diagnose(stage):
        if diagnostic_callback is not None:
            diagnostic_callback(stage)

    module = _module_by_id(module_id)
    if module is None or not module["quiz"]:
        raise InvalidCourseRequest("This module does not have a quiz.")
    diagnose("answer_validation")
    if not isinstance(answers, dict):
        raise InvalidCourseRequest("Quiz answers must be supplied as a question-to-option map.")
    diagnose("firestore_client")
    client, firestore = firebase_service._firestore_client()
    progress_ref = _progress_reference(client, user_id)
    attempt_ref = progress_ref.collection("attempts").document(attempt_id)
    diagnose("attempt_read")
    snapshot = attempt_ref.get()
    if not snapshot.exists:
        raise CourseAttemptNotFound
    attempt = snapshot.to_dict() or {}
    if attempt.get("moduleId") != module_id:
        raise CourseAttemptNotFound
    if attempt.get("status") == "submitted":
        return {
            **(attempt.get("result") or {}),
            "progress": get_progress(user_id),
        }
    questions = attempt.get("questions") or []
    if len(questions) != QUIZ_SIZE:
        raise InvalidCourseRequest("This quiz attempt is incomplete and cannot be submitted.")
    expected_ids = {question["id"] for question in questions}
    if set(answers) != expected_ids:
        raise InvalidCourseRequest("Submit exactly one answer for every quiz question.")
    diagnose("score_calculation")
    reviews = []
    correct_count = 0
    for question in questions:
        selected_option_id = answers[question["id"]]
        if not isinstance(selected_option_id, str):
            raise InvalidCourseRequest("A selected answer is not valid for this attempt.")
        option_ids = {option["id"] for option in question["options"]}
        if selected_option_id not in option_ids:
            raise InvalidCourseRequest("A selected answer is not valid for this attempt.")
        is_correct = selected_option_id == question["correctOptionId"]
        correct_count += int(is_correct)
        correct_option = next(
            option for option in question["options"]
            if option["id"] == question["correctOptionId"]
        )
        selected_option = next(
            option for option in question["options"]
            if option["id"] == selected_option_id
        )
        options = [
            {
                **option,
                "selected": option["id"] == selected_option_id,
                "correct": option["id"] == question["correctOptionId"],
            }
            for option in question["options"]
        ]
        reviews.append(
            {
                "questionId": question["id"],
                "prompt": question["prompt"],
                "options": options,
                "selectedOptionId": selected_option_id,
                "selectedAnswer": selected_option["text"],
                "correctOptionId": question["correctOptionId"],
                "correctAnswer": correct_option["text"],
                "correct": is_correct,
                "explanation": question["explanation"],
            }
        )
    score = round(correct_count * 100 / len(questions))
    passed = score > PASSING_SCORE
    diagnose("score_calculation_complete")

    def save_attempt(transaction):
        diagnose("transaction_attempt_read")
        current_attempt = attempt_ref.get(transaction=transaction)
        if not current_attempt.exists:
            raise CourseAttemptNotFound
        current_data = current_attempt.to_dict() or {}
        if current_data.get("moduleId") != module_id:
            raise CourseAttemptNotFound
        if current_data.get("status") == "submitted":
            return current_data.get("result") or {}
        current_questions = current_data.get("questions") or []
        if {question["id"] for question in current_questions} != expected_ids:
            raise InvalidCourseRequest("This quiz attempt changed and cannot be submitted.")

        diagnose("transaction_progress_read")
        progress_snapshot = progress_ref.get(transaction=transaction)
        progress = _new_progress()
        if progress_snapshot.exists:
            stored_progress = progress_snapshot.to_dict()
            if isinstance(stored_progress, dict):
                progress.update(stored_progress)
        progress["completedLessons"] = progress.get("completedLessons") or {}
        progress["learningCompleted"] = progress.get("learningCompleted") or []
        progress["attemptedQuestionIds"] = progress.get("attemptedQuestionIds") or {}
        progress["quizResults"] = progress.get("quizResults") or {}
        progress["knowledgePoints"] = int(progress.get("knowledgePoints") or 0)
        prior = progress["quizResults"].get(module_id) or {}
        attempt_number = int(prior.get("attempts") or 0) + 1
        submitted_at = datetime.now(timezone.utc)
        started_at = current_data.get("createdAt")
        try:
            started_at = datetime.fromisoformat(
                str(started_at).replace("Z", "+00:00")
            )
            time_taken_seconds = max(
                0, int((submitted_at - started_at).total_seconds())
            )
        except (TypeError, ValueError):
            time_taken_seconds = None
        submitted_at_text = submitted_at.isoformat()
        result = {
            "attemptId": attempt_id,
            "moduleId": module_id,
            "moduleName": module["title"],
            "attemptNumber": attempt_number,
            "correctCount": correct_count,
            "incorrectCount": len(current_questions) - correct_count,
            "questionCount": len(current_questions),
            "totalQuestions": len(current_questions),
            "score": score,
            "percentage": score,
            "passed": passed,
            "message": "Knowledge Acquired!" if passed else "Keep Learning – Try Again!",
            "submittedAt": submitted_at_text,
            "timeTakenSeconds": time_taken_seconds,
            "review": reviews,
        }
        transaction.set(
            attempt_ref,
            {
                **current_data,
                "userId": user_id,
                "moduleName": module["title"],
                "attemptNumber": attempt_number,
                "status": "submitted",
                "answers": answers,
                "review": reviews,
                "questionCount": len(current_questions),
                "correctCount": correct_count,
                "incorrectCount": len(current_questions) - correct_count,
                "score": score,
                "percentage": score,
                "passed": passed,
                "timeTakenSeconds": time_taken_seconds,
                "submittedAt": submitted_at_text,
                "result": result,
            }
        )
        progress["quizResults"][module_id] = {
            "attempts": int(prior.get("attempts") or 0) + 1,
            "bestScore": max(score, int(prior.get("bestScore") or 0)),
            "lastScore": score,
            "passed": bool(prior.get("passed")) or passed,
        }
        progress["knowledgePoints"] += correct_count * POINTS_PER_ANSWER
        if passed and module_id == COURSE_MODULES[-1]["id"]:
            progress["completionDate"] = (
                progress.get("completionDate") or submitted_at_text
            )
        progress["currentModule"] = _current_module_id(progress)
        transaction.set(progress_ref, progress, merge=True)
        diagnose("transaction_writes_queued")
        return result

    diagnose("transaction_commit")
    result = firestore.transactional(save_attempt)(client.transaction())
    diagnose("transaction_committed")
    diagnose("post_commit_progress_read")
    result["progress"] = get_progress(user_id)
    return result
