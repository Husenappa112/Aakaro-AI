# Source Requirements Mapping (AaKaro_AI_Technical.pdf)
| PDF section | Requirement | Planned phase | Status |
|---|---|---|---|
| 1 Vision | Two-tier service; distinguish AI vs specialist | 2, 4, 6 | Planned |
| 2 Free journey | Upload photo/X-ray (JPG/PNG), AI preliminary opinion, safety wording | 4 | Planned |
| 2 Decision | Show result on-screen, downloadable, or both | 4 | Open decision |
| 3 Paid journey | Pay, WhatsApp + email, question, upload, case ID, confirmation + expected response time | 5 | Planned |
| 4 AI orchestration | Gemini / ChatGPT (+ Claud?) behind server-side layer; reconcile, not concatenate | 4 | Planned |
| 5 Result/PDF/WhatsApp | PDF with case ref, images, AI opinion, limitations, timestamp; expiring links; in-app fallback | 8, 9 | Planned |
| 6 Specialist portal | Login, inbox, workspace, opinion, biopsy?, referral?, teleconsult link | 6 | Planned |
| 7 Architecture | User/Specialist/Admin UIs, API, storage, DB+audit, AI gateway, PDF, payment+WhatsApp | 1-9 | Phase 1 scaffolded |
| 8 Data & NFR | Roles, encryption, consent, audit, retention, validation, malware scan, retries, duplicate prevention, monitoring | 3-9 | Planned |
| 9 MVP | Upload+consent, free AI, paid+payment, specialist inbox/fields, PDF+WhatsApp | 3-9 | Planned |
| 9 Later | Multi-model comparison, teleconsult booking, referral directory, email, analytics | After MVP | Conflict, see OPEN_DECISIONS #2 |
| Image: Medical Report Process Flow | WhatsApp intake -> payment -> report with clinical directions -> report sent | 5, 9 | Conflict with PDF, see OPEN_DECISIONS 13-14 |
| User request | Chatbot on paid specialist path | 5 | Scope pending, OPEN_DECISIONS 12 |
| Phase 2 | Public pages | 2 | Built, unverified |
| Phase 3 | Roles, consent before upload, audit, DB entities | 3 | Written, unverified |
