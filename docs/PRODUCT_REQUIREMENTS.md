# Product Requirements (summary)
Free: consent -> upload -> validate -> store -> AI processing -> validated preliminary result with limitations and next steps. No specialist review included.
Paid: select -> price shown -> WhatsApp + email + clinical question -> upload -> case -> server-side payment order -> verified payment -> specialist queue -> confirmation (with expected response time).
Specialist: login, inbox, workspace, provisional opinion, biopsy flag, referral, teleconsultation/appointment link, drafts, versions.
Admin: users, specialists, credential status, cases, payments, config, health, audit.
Reports: separate AI and specialist PDFs, authenticated/expiring links, versioned.
Notifications: WhatsApp (MVP); email adapter later. Fallback: report stays in user's case page.
Safety: AI output never a definitive diagnosis; escalate uncertain/suspicious/urgent cases; traceable model versions and prompts.
Non-goals until approved: other image modalities, clinical-readiness claims, live payments, production deployment.

Chat assistant: when a user chooses the paid specialist opinion, a chat assistant guides intake (scope pending approval; see OPEN_DECISIONS 12). It must not diagnose.
