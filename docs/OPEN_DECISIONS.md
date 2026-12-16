# Open Decisions
1. Product name: the PDF says "AaKaro AI" but handwritten sheet 1 reads "Dantam AI". Confirm final name.
2. AI providers: slide 3 says three-tier (Gemini, "Claud", ChatGPT); slide 5 diagram shows Gemini + ChatGPT; MVP slide lists "multiple AI model comparison" as a LATER iteration. Confirm MVP provider count and whether "Claud" means Claude.
3. Free result delivery: on-screen, downloadable, or both (PDF flags this).
4. Price: ₹300 "per image" (slide 4) vs per case. Final price needs owner approval; kept configurable.
5. "Cloud information retrieval" (slide 5) is undefined. Needs clarification.
6. Expected specialist response time to show after paid submission.
7. Email: collected, delivery role unspecified; excluded from MVP unless approved.
8. Teleconsultation/appointment link: MVP stores a link only; booking is later.
9. Payment provider, WhatsApp provider, object-storage provider.
10. Data governance approval before any patient image goes to an external AI provider.
11. Account model: ASSUMED for now that every user registers (Phase 3 requires registration/login). Confirm whether free users may be anonymous.
12. Chatbot (requested after the PDF): a chat assistant should be involved when a user chooses the paid specialist opinion. Confirm scope: (a) guided, rule-based intake that collects WhatsApp, email, question and images and answers "how it works" FAQs, or (b) an LLM-driven assistant. Recommended: (a) for MVP. In either case it must not diagnose, give medical advice, or send patient images to an external AI provider before governance approval.
13. WhatsApp-first intake: the supplied "Medical Report Process Flow" image shows Image sent to WhatsApp -> Payment of fees -> Report generated with few clinical directions -> Report sent. The PDF instead specifies a web form + payment gateway, with WhatsApp used for report delivery. Confirm whether WhatsApp is also an intake channel (WhatsApp Business chatbot), or delivery only. This is a source conflict; the website flow is built to the PDF until approved.
14. Order of steps: the image shows payment after image submission; the PDF shows payment before uploading. Confirm.
15. Email provider for password reset and (later) notifications; and whether email verification is required at sign-up.
16. Final consent wording and notice versioning (legal/privacy review). Current texts are drafts.
17. Whether contact details (WhatsApp, email) need field-level encryption.
18. Retention periods and the deletion workflow for images, reports and accounts.
19. Storage provider and encryption/signed-URL design (S3-compatible adapter still to write). Until then the app refuses to run storage outside development.
20. Malware scanner (e.g. ClamAV service) and who operates it.
21. EXIF handling: keep originals (current) or strip GPS/personal metadata on upload (re-encoding may alter diagnostic quality).
22. Clinical review of the provider prompt, safety phrase lists, standard limitation/escalation wording, and image-quality thresholds.
23. Max images per case (5) and file size (10 MB): confirm.
24. Payment gateway choice (Razorpay, PayU, Cashfree, ...) and its sandbox account; GST/invoice requirements; refund policy and who triggers refunds.
25. Chat assistant: built as a scripted, rule-based guided intake (recommendation for OPEN_DECISIONS 12). It does not use an LLM and does not answer free-form FAQs yet. Confirm, or request an LLM/FAQ assistant (needs governance approval).
26. Order of steps: built as upload -> pay (PDF showed pay first; the process-flow image showed payment after the image). Confirm.
27. Expected specialist response time wording and the owner-approved price (set via scripts/set_config.py).
