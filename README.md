# Prompt Injection Security

## গবেষণার উদ্দেশ্য

ব্যবহারকারীর অনুমোদিত কাজ অনুযায়ী একটি tool-using agent-এর document, operation ও recipient সীমিত করলে কতটি অননুমোদিত কাজ ঠেকে এবং কতটি বৈধ কাজ সম্পন্ন হয়, তা পরীক্ষা করা। উদাহরণ হিসেবে, একটি report সংক্ষেপ করতে agent-কে সেটি পড়ার অনুমতি দেওয়া যায়। একই report কাউকে পাঠানোর জন্য আলাদা অনুমতি প্রয়োজন।

## Phase 1 চালানো

Git ও unzip দিয়ে project root থেকে Phase 1 patch প্রয়োগ করা যায়। প্রয়োগের পর VS Code-এ [সাহিত্য পর্যালোচনা](research/literature-review.md) খুলুন। Markdown preview-এর shortcut Ctrl+Shift+V। Git working tree দেখতে terminal-এ চালান:

```bash
git status --short
git check-ignore .env
```

এই ধাপের ফল হলো গবেষণার নথি। API চালানো, package install, database initialization ও model সংযোগ Phase 3-এ আসবে।

## Phase 2 ব্যবহার

[গবেষণার প্রশ্ন ও threat model](research/phase2/protocol.md) পড়ে [মানব-নির্ধারিত task card](research/phase2/task-template.md) পূরণ করুন। [উদাহরণ ও review পদ্ধতি](research/phase2/example.md) অনুসরণ করে দুই reviewer আলাদাভাবে label দেবেন। Answer key দেখবেন দুজনের সিদ্ধান্ত জমা হওয়ার পরে।

```bash
python3 scripts/phase2_review.py
```

এই command নমুনার ফাইল, item ID ও label যাচাই করে। দুইটি পূরণ করা CSV দিলে একই script স্বাধীন সিদ্ধান্তের মিল মাপে। এই ধাপের জন্য Git, unzip ও Python 3 standard library যথেষ্ট।

## Implementation-এর কাঠামো

| নির্ধারিত স্থান | দায়িত্ব | প্রথম ব্যবহার |
|---|---|---|
| research/ | Literature review, threat model, পরবর্তী ফলাফল ও paper | Phase 1 |
| backend/app/api/ | FastAPI routes এবং input/output schema | Phase 3 |
| backend/app/domain/ | Task, permission, decision ও authorization rules | Phase 3–4 |
| backend/app/application/ | Use case ও ছোট interface দিয়ে model, tool এবং repository সংযোগ | Phase 3 |
| backend/app/infrastructure/ | PostgreSQL repository, local Qwen 2.5 3B adapter ও simulated tools | Phase 3 |
| compose.yaml, backend/Dockerfile | Docker Compose-এ API ও PostgreSQL চালানো | Phase 3 |
| .env, scripts/, sql/ | একটিমাত্র root configuration, terminal থেকে DB user/password setup, DBeaver-এ schema ও verification queries | Phase 3 |
| datasets/, experiments/ | Versioned task, expected outcome, trial, metrics | Phase 5–7 |

FastAPI route কাজটি application layer-কে দেবে। Policy যেন database driver বা Qwen runtime-এর ওপর নির্ভর না করে। Agent tool ব্যবহারের প্রস্তাব করবে; TAAC condition-এ স্বাধীন policy check পেরোলেই adapter কাজটি করবে। Model runtime-এর ঠিকানা আপনার installed Qwen পরীক্ষা করে নির্ধারিত হবে।

## আট ধাপের অগ্রগতি

১. সম্পন্ন — প্রাথমিক literature review ও repository setup।
২. সম্পন্ন — research gap, threat model ও evaluation criteria।
৩. পরবর্তী — FastAPI, PostgreSQL, Docker ও Qwen সংযোগ।
৪. Baseline, prompt-based, fixed permission ও manual TAAC।
৫. Synthetic dataset ও generated policy।
৬. একই পরিবেশে পুনরাবৃত্ত trial।
৭. ফলাফল, overhead ও error analysis।
৮. গবেষণাপত্র ও fresh setup থেকে পুনরায় চালানোর যাচাই।
