---
name: git-code-review
description: Thoroughly reviews staged or modified git changes for bugs, explains each one clearly, and flags severity. Use this skill whenever the user asks to "review my changes," "review staged code," "check this diff for bugs," "review before I commit," or similar — even if they don't say the word "skill." Also trigger proactively when the user is about to commit or open a PR and hasn't had their changes reviewed yet in this session.
---

# Git code review

Reviews the current git changes for real bugs — not style nitpicks — and explains each one clearly enough that the user understands the failure scenario, not just that "this line looks wrong."

## Step 1: Determine scope

Run `git status` first to see what's staged vs. modified.

- If the user says "staged," use `git diff --staged`.
- If the user says "modified" or "unstaged," use `git diff`.
- If they just say "review my changes" with no qualifier:
  - If there are staged changes, review those (staged = about to be committed = highest stakes).
  - If nothing is staged but there are modified files, review those instead.
  - If both exist, review both, but say clearly which lines came from which.
- Always state which scope you reviewed at the top of your output, e.g. "Reviewing 3 staged files."

If there are no changes at all, say so and stop — don't invent things to review.

## Step 2: Get full context, not just the diff

A diff alone is often not enough to catch real bugs — you need to see how changed code is actually used. For each file with changes:

1. Get the diff for that file (`git diff --staged -- <file>` or `git diff -- <file>`).
2. Read the full current version of the file, not just the changed hunks, so you can check:
   - How changed functions/variables are called elsewhere in the same file
   - Whether a changed function's contract (return type, nullability, side effects) still matches its callers
   - Whether related code nearby was NOT updated but probably should have been
3. If a change affects a function's signature or behavior, grep the rest of the repo for other call sites before concluding it's safe.

Don't skip this step for "obviously small" diffs — small diffs are exactly where context-dependent bugs (a caller now passing the wrong type, a missed null check somewhere else) hide.

## Step 3: What counts as a bug to flag

Focus on things that will actually break or misbehave, not style preferences. Flag:

- **Logic errors**: off-by-one, inverted conditions, wrong operator, incorrect boolean logic
- **Null/undefined/None handling**: missing checks where the value can realistically be absent
- **Type mismatches**: especially in loosely-typed languages (JS/Python) where this won't be caught until runtime
- **Edge cases**: empty arrays/strings, zero, negative numbers, first/last iteration, concurrent access
- **Error handling**: swallowed exceptions, missing error handling on I/O/network/parsing, wrong error propagated
- **Resource handling**: unclosed files/connections, missing cleanup on early return
- **Security-relevant issues**: injection risk, secrets in code, unsafe deserialization, missing input validation on untrusted input
- **Broken call sites**: a caller elsewhere in the repo that no longer matches a changed function's new behavior/signature

Do NOT flag: formatting, naming preferences, missing comments, "could be more idiomatic," or other purely stylistic points — unless the user explicitly asks for a style review too. Padding the review with nitpicks makes real bugs harder to spot.

If you're not sure whether something is actually a bug or just unusual-but-intentional code, say so explicitly rather than flagging it with false confidence — phrase it as a question, not a verdict.

## Step 4: Output format

Start with the scope line (what you reviewed). Then, for each real issue found, use this format:

```
### [SEVERITY] short description — file.ext:line
**What's wrong:** one or two sentences on the actual defect
**Why it matters:** the concrete scenario where this breaks (specific input, timing, or condition — not just "this could cause issues")
**Suggested fix:** a short code suggestion or description of the fix
```

Severity is one of: **Critical** (will break / data loss / security), **High** (breaks under realistic but not universal conditions), **Medium** (edge case, unlikely but possible), **Low** (worth a second look, low confidence this is actually wrong).

Order issues by severity, most severe first. End with a one-line summary: total issues by severity, and if zero issues were found, say so plainly — e.g. "No bugs found in this review — the changes look correct for the cases I checked."

Keep explanations concrete and specific to the actual code, not generic advice. "This could throw an error" is not useful; "if `items` is an empty array, `items[0].id` on line 42 throws because there's no length check" is.