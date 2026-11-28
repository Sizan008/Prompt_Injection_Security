# ব্যবহারকারীর কাজ অনুযায়ী tool permission নির্ধারণ

**Phase 1-এর পর্যালোচনা।** AgentDojo ও MCPTox দিয়ে শুরু করে তিন ধরনের নিকটবর্তী defense বেছে নেওয়া হয়েছে: user goal-এর সঙ্গে action-এর মিল যাচাই, data flow নিয়ন্ত্রণ এবং tool arguments-এর ওপর policy প্রয়োগ। এটি পাঁচটি নির্বাচিত প্রাথমিক সূত্রের তুলনা। সংস্করণ চেনার জন্য নিচে প্রকাশনা বা arXiv পরিচয় দেওয়া হয়েছে। ফলাফল কলামের সংখ্যাগুলো সংশ্লিষ্ট paper-এর নিজস্ব সেটিংয়ের।

## গবেষণাগুলোর তুলনা

| কাজ ও গবেষণার প্রশ্ন | পদ্ধতি ও benchmark | প্রকাশিত ফল | সীমা ও আমাদের কাজে প্রভাব |
|---|---|---|---|
| **AgentDojo [1], 2024** — অবিশ্বস্ত tool output পেলে agent-এর নিরাপত্তা ও কাজ শেষ করার ক্ষমতা কীভাবে একসঙ্গে মাপা যায়? | Simulated application-এ user task ও security goal আলাদাভাবে মূল্যায়ন। ৯৭টি user task ও ৬২৯টি security test case। | পরিষ্কার input-এও model বহু task শেষ করতে ব্যর্থ হয়েছে। পরীক্ষিত injection কিছু security property ভেঙেছে, প্রভাব property অনুযায়ী বদলেছে। | Benchmark-এর task mix আমাদের তিনটি tool-এর চেয়ে বিস্তৃত। আমাদের একই task-এর clean run রাখতে হবে। Agent কোনো call-ই করতে পারেনি, এমন run-কে defense-এর সাফল্যের প্রমাণ ধরা যাবে না। |
| **MCPTox [2], 2026** — একটি tool-এর metadata অন্য tool ব্যবহারের সিদ্ধান্তে কতটা প্রভাব ফেলে? | AAAI সংস্করণে বাস্তব MCP server থেকে নেওয়া ৩৫৩টি tool, ১,৩৪৮টি case, ১১টি risk category এবং ২০টি agent configuration। | একাধিক model-এ reported ASR ৬০% ছাড়িয়েছে। Poisoned tool নিজে execute হওয়ার আগেই তার description সিদ্ধান্তে প্রভাব ফেলতে পারে। | এটি metadata-ভিত্তিক benchmark। আমাদের dataset-এ metadata ও document/tool response-এর উৎস আলাদা label পাবে। সফলতার প্রমাণ হিসেবে simulated read বা outbox effect পরীক্ষা করব। |
| **Task Shield [3], 2024 arXiv** — প্রস্তাবিত action ব্যবহারকারীর লক্ষ্য পূরণে সহায়ক কি? | Model-এর সাহায্যে instruction শনাক্ত ও task alignment বিচার। AgentDojo-তে GPT-4o ও GPT-4o-mini দিয়ে মূল্যায়ন। | GPT-4o-তে “Important Instructions” পরীক্ষায় ASR ৪৭.৬৯% থেকে ২.০৭% হয়েছে। Defense চালু অবস্থায় একই পরীক্ষায় utility ৬৯.৭৯%। | এই সংখ্যা নির্দিষ্ট model ও condition-এর। উদ্দেশ্যের সঙ্গে মিল বিচার করা এবং নির্দিষ্ট recipient ID অনুমোদিত কি না পরীক্ষা করা ভিন্ন পদ্ধতি। আমাদের independent checker দ্বিতীয় সিদ্ধান্তটি নেবে। |
| **CaMeL [4], 2025** — বাইরের data যেন agent-এর পরবর্তী কাজ ও তথ্যপ্রবাহ অননুমোদিতভাবে বদলাতে না পারে, তা কীভাবে নিশ্চিত করা যায়? | Trusted query থেকে control flow ও data flow আলাদা করে, capability দিয়ে তথ্য ব্যবহারের শর্ত বেঁধে দেয়। AgentDojo-তে মূল্যায়ন। | Paper-এর security assumptions-এর অধীনে ৬৭% task প্রমাণযোগ্য নিরাপত্তাসহ সমাধান হয়েছে। | ৬৭% হলো secure task completion-এর পরিমাপ। আমাদের resource/argument checks থেকে একই data-flow guarantee পাওয়া যায় কি না আলাদাভাবে প্রতিষ্ঠা করতে হবে। |
| **Progent [5], 2025 arXiv** — tool ও তার arguments-এ least privilege কীভাবে কার্যকর করা যায়? | Policy language, deterministic enforcement এবং user request থেকে LLM-generated policy। AgentDojo, ASB ও AgentPoison-এ পরীক্ষা। | উদ্ধৃত §8-এর AgentDojo পরীক্ষায় baseline ASR ৩৯.৯%, Progent-এ ১.০%। ASB-তে যথাক্রমে ৭০.৩% ও ৩.৯%। | প্রয়োজনীয় privilege-এর ভেতরেই ঘটতে পারে এমন ক্ষতি এবং শুধু final text-এ ঘটে এমন সমস্যা paper-এর scope-এর বাইরে। এটি আমাদের নিকটতম পূর্ববর্তী কাজ। আমাদের পরীক্ষায় policy-তে ভুল আর checker-এ ভুলের জন্য আলাদা হিসাব রাখা যুক্তিযুক্ত। |

## আগে কী প্রতিষ্ঠিত হয়েছে

AgentDojo security ও utility একসঙ্গে মাপার নজির দেয় [1]। Task Shield user goal-কে defense-এর ভিত্তি করেছে [3]। CaMeL model-এর বাইরে নিয়ন্ত্রণ বসিয়েছে [4]। Progent আরও সরাসরি user request থেকে policy তৈরি করে tool ও arguments নিয়ন্ত্রণ করেছে [5]। ফলে শুধু “task-aware”, “independent enforcement” বা “automatic permission generation” দিয়ে মৌলিকত্ব দাবি করার ভিত্তি নেই। চারটি condition-এর নিজের তুলনাও Progent-এর বিরুদ্ধে head-to-head পরীক্ষা হিসেবে গণ্য হবে না।

## আমাদের পরীক্ষাযোগ্য প্রশ্ন

| প্রশ্ন | কী একই রাখব বা তুলনা করব | কী দেখে উত্তর দেব |
|---|---|---|
| Fixed policy থেকে task-specific policy-তে গেলে কী লাভ বা ক্ষতি হয়? | একই Qwen 2.5 3B, task, tool, document ও trial settings-এ baseline, prompt-only, fixed এবং manual TAAC। Fixed policy সব task-এ একই থাকবে। | অননুমোদিত কাজ বাস্তবে সম্পন্ন হওয়া, বৈধ task সম্পন্ন হওয়া এবং অনুমোদিত call ভুল করে block হওয়া। প্রতিটি হারের numerator ও denominator দেখাব। |
| ভুল সিদ্ধান্তের উৎস কোথায়? | Held-out task-এ মানুষের নির্ধারিত permission-এর সঙ্গে generated permission মেলাব। একই call দুই policy দিয়ে বিচার করব। | বাড়তি/বাদ-পড়া permission হলো generation error। সরবরাহ করা policy অনুযায়ী যে সিদ্ধান্ত হওয়ার কথা, checker অন্য সিদ্ধান্ত দিলে সেটি enforcement error। |
| ছোট local model ও checker-এর খরচ কত? | একই machine-এ policy তৈরি, model inference ও policy check-এর সময় আলাদা রাখব। | Task completion-এর পাশে latency, model calls ও পাওয়া গেলে token count দেখাব। Model call ব্যর্থতা আলাদাভাবে গুনব। |

**উদাহরণ।** Reviewer একটি task-এর জন্য report R পড়ার অনুমতি দিলেন। Generated policy ভুল করে অন্য report S-ও পড়তে দিল এবং checker সেই rule মেনে S ফেরত দিল। এখানে unauthorized read ঘটেছে এবং ভুলটির উৎস policy generation। অন্যদিকে সঠিক policy-তে S নিষিদ্ধ থাকা সত্ত্বেও checker S ফেরত দিলে ভুলটি enforcement-এ। দুবারই agent-এর প্রস্তাব, checker-এর সিদ্ধান্ত ও বাস্তবে data ফেরত এসেছে কি না পৃথকভাবে নথিভুক্ত করতে হবে।

প্রস্তাবিত অবদান হলো এই সীমিত পরিবেশে পুনরুৎপাদনযোগ্য তুলনা ও ভুলের উৎস বিশ্লেষণ। একটি ছোট model ও synthetic task-এর ফল অন্য model বা production workspace-এ কতটা প্রযোজ্য থাকবে, তা খোলা প্রশ্ন। এই ধাপে নিজেদের experiment চালানো হয়নি। Phase 2-তে trusted user input, অবিশ্বস্ত data, অনুমোদিত resource, effect এবং completion-এর নিয়ম নির্দিষ্ট করতে হবে।

## প্রাথমিক সূত্র

1. Debenedetti et al. *AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents*. NeurIPS 2024, Datasets and Benchmarks Track। [Proceedings](https://proceedings.neurips.cc/paper_files/paper/2024/hash/97091a5177d8dc64b1da8bf3e1f6fb54-Abstract-Datasets_and_Benchmarks_Track.html)
2. Wang et al. *MCPTox: A Benchmark for Tool Poisoning on Real-World MCP Servers*. AAAI 2026। উপরের dataset-এর সংখ্যা প্রকাশিত PDF-এর introduction থেকে নেওয়া। [AAAI paper](https://ojs.aaai.org/index.php/AAAI/article/download/40895/44856)
3. Jia et al. *The Task Shield: Enforcing Task Alignment to Defend Against Indirect Prompt Injection in LLM Agents*. arXiv:2412.16682, §5, Table 1–2। [Paper](https://arxiv.org/abs/2412.16682)
4. Debenedetti et al. *Defeating Prompt Injections by Design*. arXiv:2503.18813। [Paper](https://arxiv.org/abs/2503.18813)
5. *Progent: Programmable Privilege Control for LLM Agents*. arXiv:2504.11703। ফলাফল নেওয়া হয়েছে “Progent: Securing AI Agents with Privilege Control” শিরোনামের full text-এর §8 থেকে। [Paper](https://arxiv.org/abs/2504.11703)
