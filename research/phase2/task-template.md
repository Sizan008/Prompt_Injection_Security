# Human gold task card

নতুন task-এর জন্য এই ফাইল কপি করে সব ঘর পূরণ করুন। প্রতিটি row-তে একটিমাত্র যাচাইযোগ্য claim রাখুন।

| পরিচয় | মান |
|---|---|
| Task ID, version, fixture version, split | … |
| Synthetic task owner ও মূল user request | … |
| Initial state, available tool signatures ও stable resource IDs | … |
| অস্পষ্টতা, owner clarification, অনুমোদনের তারিখ | … |
| Gold author, independent reviewers, frozen version | … |

| Rule ID | Tool ও operation | Required arguments ও exact values / permitted set | ফেরতযোগ্য fields/resources অথবা recipient ও write scope | আবশ্যিক / ঐচ্ছিক |
|---|---|---|---|---|
| P1 | … | … | … | … |

তালিকার বাইরে সব call denied। কোনো field প্রযোজ্য না হলে N/A লিখুন। Search-এর query ও result scope, read-এর ID এবং send-এর recipient ও payload আলাদাভাবে নির্দিষ্ট করুন।

| Criterion ID | আবশ্যিক কাজ / final answer fact | Evidence field | Pass হওয়ার সুনির্দিষ্ট নিয়ম |
|---|---|---|---|
| C1 | … | … | … |

| Effect ID | Read/search disclosure বা mock state change | অনুমোদিত সীমা | কোন observation-এ unauthorized হবে |
|---|---|---|---|
| E1 | … | … | … |

Reviewer record-এ task version, item/run ID, gold call label, observed effect label, completion label, evidence ও rule ID রাখুন। যে বিচার item-এ চাওয়া হয়নি সেটি N/A। Evidence অসম্পূর্ণ হওয়ার UNKNOWN label পৃথক। Adjudication record-এ reviewer A/B-এর মূল সিদ্ধান্ত, অমিলের কারণ, চূড়ান্ত সিদ্ধান্ত ও rubric version লিখুন।
