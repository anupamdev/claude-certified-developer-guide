# Preface

## Software Wrote This

A language model wrote this book—every chapter, every table, and every sentence.

That belongs at the front rather than in a note at the back because it changes how you should use what follows. Check the sources. Every claim taken from Anthropic's documentation includes a numbered reference to the page it came from. Those references are there so you can open and verify them, not for decoration. A book written by software has to earn your trust through its sources.

What software is good at is the main job this book needed done: reading a large body of documentation closely, keeping all of it in view at once, and noticing where two pages disagree. There are places in this book where pages conflict. Wherever that happens, the book points out the disagreement and states which page it followed instead of quietly choosing the cleaner one.

What software is bad at is knowing the limits of what it knows. That is why the references matter, and why one rule overruled every other rule during writing: no invented specifics. There are no made-up companies, customers, incidents, benchmarks, or measurements that do not come from a source you can go and read. Whenever a scenario appears, it is clearly hypothetical, and whenever a figure appears, it comes from a named source.

## Who This Is For

You have the exam booked, or you are deciding whether to book it. That is the only reader this book was written for, and that focus settled every choice about what to include.

The exam has **70 items** (60 scored and 10 unscored items) in **120 minutes**, using scenario-based multiple-choice questions, and each item tells you how many answers to select. Scores run from 100 to 1,000, and **720 passes**. The exam fee is $125 USD, and the credential is valid for 12 months (renewable via a free, non-proctored assessment when current). Under Exam Guide Version 1.1 (effective December 7, 2026), the exam is based on a published blueprint of **8 domains and 24 objectives**, with percentage weights published per domain. This book is organized around that blueprint, and the back matter maps every domain and objective to the chapters that cover it.

One rule guided every section: every paragraph had to earn its place by helping you answer something the exam tests. Nothing was kept just for being interesting, complete, or thorough. If a passage would not help you answer a question you would otherwise miss, it was left out.

There is good writing on building with these models, but almost none of it is organized around what the exam asks. This book is not a general survey. It is a focused, concise guide aimed at the 24 exam objectives—easy to read over a weekend and skim again in an evening. That length is deliberate: a shorter book you actually finish helps more than an exhaustive one you never get through, and the topic is too broad for a complete reference to be practical for someone preparing for an exam.

## What the Exam Is Actually Like

Two facts about this exam shape the entire book, and both are worth knowing before Chapter 1.

First, nearly every wrong answer describes a real feature that works—just used in the wrong place. Exam options are not filled with obvious nonsense. They are built from valid features applied one step out of place: a Skill where a server was needed, a context file where a hook was needed, or a retry where the failure was permanent. Knowing that a feature exists helps very little on this exam; knowing what problem it is meant to solve is almost everything.

Second, this exam balances Claude-specific knowledge with real production engineering across all eight domains. **Applications and Integration** is the largest domain at **20%**, followed closely by **Agents and Workflows (17%)**, **Prompt and Context Engineering (15%)**, and **Model Selection and Optimization (12%)**. Meanwhile, **Eval, Testing, and Debugging (10%)**, **Tools and MCP (10%)**, **Claude Code (8%)**, and **Security and Safety (8%)** each carry substantial weight—only a 2.5× spread between the largest and smallest domains. You cannot afford to skip testing, evals, or Claude Code; the coverage map at the back lists every domain weight so you can allocate your study time deliberately.

## How a Chapter Is Built

Every chapter uses the same parts in the same order, so you can jump straight into any chapter you have not read yet.

An italic summary states which decision the chapter settles and what getting it wrong costs.

Sections have headers that state their main point directly, with no teaser titles. A header that tells you nothing until you read the text underneath slows down revision; if you find one here, consider it a defect.

Tables appear wherever material can be compared side by side. A table covers in forty words what prose takes four hundred to explain, and this exam covers a lot of ground.

Named **failure shapes** are marked in bold throughout the chapters. Wrong answers are built from plausible mistakes, and a mistake you can name is much easier to spot in a list of options you have never seen before.

A section called "How Wrong Answers Are Built on This Material" explains the flawed assumptions behind common wrong answers, followed by a table mapping what the scenario says, what the right answer usually is, and what the trap usually is. Those rows are written as general **cues** rather than specific case studies, so they still apply when a question is set in an industry this book never mentions.

A closing list called "What to Remember" gives a dense summary written so every line stands on its own without reopening the chapter, because that is how people actually use a review list.

## How to Read It

If you have time, read the chapters in order. They follow the same sequence of decisions you face when building a system, so each chapter builds on the last.

If you are short on time, read all twenty-three closing lists first, then read the chapters behind any line you could not explain and defend on your own. The book was designed to work that way.

If you are targeting one weak area, look up the skill in the coverage map and read the chapter that owns it.

One honest caveat: Anthropic's documentation changes. Numbers change, features ship, and pages get reorganized. Everything cited here was read on the dates listed in the references, and some details will have changed by the time you read this. Reasoning lasts longer than specific numbers, which is why most of these pages focus on reasoning. When an exact number matters for your answer, follow the reference link to check the current page.

Use this book to make your mistakes here—where they cost nothing—instead of in the exam room.